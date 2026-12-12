# ============================================================
# run.py — бот + API + игровая логика + админка
# ============================================================
import subprocess
import sys

# Принудительная установка библиотек при старте (для Bothost)
try:
    import greenlet
except ImportError:
    print("Установка greenlet и SQLAlchemy...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "greenlet", "SQLAlchemy[asyncio]"])
    print("Установка завершена!")

import asyncio, logging, os, random, json
from datetime import datetime, timedelta
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.utils.web_app import safe_parse_webapp_init_data
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import BigInteger, Integer, String, DateTime, select, func

# ==================== CONFIG ====================
BOT_TOKEN = "9146579038:AAGRsevbyzecTUqNO6Isgyw0M4NRNi1kkw8"
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://CHANGE-ME.trycloudflare.com")
START_BALANCE = 1000
DAILY_BONUS = 500
ADMIN_IDS = {216926690}

# ==================== DB ====================
class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    balance: Mapped[int] = mapped_column(Integer, default=1000)
    last_bonus: Mapped[object] = mapped_column(DateTime, nullable=True)
    
    # Статистика и Рефералы
    referrer_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    total_bet: Mapped[int] = mapped_column(Integer, default=0)
    total_win_sum: Mapped[int] = mapped_column(Integer, default=0)
    games_played: Mapped[int] = mapped_column(Integer, default=0)
    wins_count: Mapped[int] = mapped_column(Integer, default=0)
    favorite_game: Mapped[str | None] = mapped_column(String(32), nullable=True)

class Bet(Base):
    __tablename__ = "bets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    game: Mapped[str] = mapped_column(String(32))
    amount: Mapped[int] = mapped_column(Integer)
    payout: Mapped[int] = mapped_column(Integer, default=0)
    win: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[object] = mapped_column(DateTime, server_default=func.now())

class Inventory(Base):
    __tablename__ = "inventory"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    item_name: Mapped[str] = mapped_column(String(64))
    item_price: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[object] = mapped_column(DateTime, server_default=func.now())

class AdminLog(Base):
    __tablename__ = "admin_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(BigInteger, index=True)
    target_id: Mapped[int] = mapped_column(BigInteger, index=True)
    delta: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[object] = mapped_column(DateTime, server_default=func.now())

engine = create_async_engine("sqlite+aiosqlite:///casino.db")
Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_user(s: AsyncSession, uid: int, uname: str | None = None) -> User:
    u = await s.get(User, uid)
    if u is None:
        u = User(id=uid, username=uname, balance=START_BALANCE)
        s.add(u); await s.commit(); await s.refresh(u)
    return u

def is_admin(uid: int) -> bool:
    return uid in ADMIN_IDS

# ==================== GAME LOGIC ====================
SLOT_SYMS = ["🍒","🍋","🍊","🍇","⭐","💎","7️⃣"]

def game_slots(bet):
    r = [random.choice(SLOT_SYMS) for _ in range(3)]
    if r[0]==r[1]==r[2]:
        mult = 20 if r[0]=="7️⃣" else (10 if r[0]=="💎" else 5)
        return True, bet*mult, {"reels": r, "mult": mult}
    if r[0]==r[1] or r[1]==r[2] or r[0]==r[2]:
        return True, bet*2, {"reels": r, "mult": 2}
    return False, 0, {"reels": r, "mult": 0}

def game_dice(bet, target=3):
    roll = random.randint(1,6)
    win = roll > target
    mult = round(6/(6-target), 2) if target < 6 else 0
    return win, int(bet*mult) if win else 0, {"roll": roll, "target": target, "mult": mult}

def game_coin(bet, choice):
    side = random.choice(["heads","tails"])
    win = side == choice
    return win, bet*2 if win else 0, {"side": side}

def game_mines(bet, mines, picks):
    if mines < 1 or mines > 24 or picks < 1 or picks > 25-mines:
        return False, 0, {"error": "params"}
    safe = 25 - mines
    prob = 1.0
    for i in range(picks):
        prob *= (safe - i) / (25 - i)
    mult = round(0.97 / prob, 2)
    win = random.random() < prob
    return win, int(bet*mult) if win else 0, {"mult": mult, "prob": round(prob,4), "picks": picks}

GAMES = {
    "slots": game_slots, "dice": game_dice, "coin": game_coin, "mines": game_mines,
}

# ==================== BOT ====================
bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

def main_menu():
    kb = InlineKeyboardBuilder()
    kb.button(text="🎮 Открыть казино", web_app=WebAppInfo(url=WEBAPP_URL))
    kb.adjust(1)
    return kb.as_markup()

@dp.message(CommandStart())
async def cmd_start(m: Message):
    # Обработка реферальной ссылки
    args = m.text.split()
    if len(args) > 1 and args[1].startswith("ref_"):
        ref_id = int(args[1].replace("ref_", ""))
        if ref_id != m.from_user.id:
            async with Session() as s:
                u = await get_user(s, m.from_user.id, m.from_user.username)
                if u.referrer_id is None:
                    u.referrer_id = ref_id
                    await s.commit()

    async with Session() as s:
        u = await get_user(s, m.from_user.id, m.from_user.username)
    txt = f"<b>Добро пожаловать в Casino!</b>\n\n💰 Баланс: <b>{u.balance}</b> 💵"
    await m.answer(txt, reply_markup=main_menu())

# ---------- ADMIN COMMANDS ----------
@dp.message(Command("admin"))
async def cmd_admin(m: Message):
    if not is_admin(m.from_user.id): return
    await m.answer(
        "<b>Админ-панель</b>\n\n"
        "<code>/give USER_ID СУММА</code>\n"
        "<code>/find USER_ID_или_username</code>",
    )

@dp.message(Command("give"))
async def cmd_give(m: Message):
    if not is_admin(m.from_user.id): return
    parts = m.text.split(maxsplit=2)
    if len(parts) < 3:
        await m.answer("Формат: <code>/give USER_ID СУММА</code>"); return
    try:
        target_id = int(parts[1]); amount = int(parts[2])
    except ValueError:
        await m.answer("Неверные параметры"); return
    
    async with Session() as s:
        u = await s.get(User, target_id)
        if u is None:
            u = User(id=target_id, username=None, balance=amount)
            s.add(u)
        else:
            u.balance += amount
        s.add(AdminLog(admin_id=m.from_user.id, target_id=target_id, delta=amount))
        await s.commit()
        await s.refresh(u)
        nb = u.balance
    await m.answer(f"✅ +{amount} 💵 → <code>{target_id}</code>\nБаланс: <b>{nb}</b>")

# ==================== WEB API ====================
async def get_uid(request: web.Request):
    init_data = request.headers.get("X-Telegram-Init-Data", "")
    try:
        data = safe_parse_webapp_init_data(BOT_TOKEN, init_data)
        return data.user.id
    except Exception:
        return None

async def api_balance(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    async with Session() as s:
        u = await get_user(s, uid)
        return web.json_response({"balance": u.balance})

async def api_play(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    body = await request.json()
    game = body.get("game"); bet = int(body.get("bet", 0))
    
    if game not in GAMES: return web.json_response({"error":"game"}, status=400)
    
    async with Session() as s:
        u = await get_user(s, uid)
        if u.balance < bet:
            return web.json_response({"error":"no_funds","balance":u.balance}, status=400)
            
        fn = GAMES[game]
        win, payout, detail = fn(bet)
        
        u.balance = max(0, u.balance - bet + payout)
        u.total_bet += bet
        u.games_played += 1
        
        if payout > bet:
            u.total_win_sum += (payout - bet)
            u.wins_count += 1
            
        u.favorite_game = game

        # Шанс выпадения НФТ (10% при выигрыше от 500)
        gift_dropped = None
        if win and payout >= 500 and random.random() < 0.1:
            gifts = [("Плюшевый мишка", 100), ("Синяя звезда", 250), ("Красная роза", 50), ("Бриллиант", 500)]
            gift_name, gift_price = random.choice(gifts)
            s.add(Inventory(user_id=uid, item_name=gift_name, item_price=gift_price))
            gift_dropped = {"name": gift_name, "price": gift_price}

        await s.commit()
        return web.json_response({
            "win": win, "payout": payout, "detail": detail, "balance": u.balance, "gift": gift_dropped
        })

async def api_stats(request):
    uid = await get_uid(request)
    async with Session() as s:
        u = await get_user(s, uid)
        friends = (await s.execute(select(User).where(User.referrer_id == uid))).scalars().all()
        inv = (await s.execute(select(Inventory).where(Inventory.user_id == uid).order_by(Inventory.id.desc()))).scalars().all()
        
        return web.json_response({
            "stats": {
                "total_bet": u.total_bet, "games": u.games_played, 
                "wins": u.wins_count, "favorite": u.favorite_game or "Нет"
            },
            "friends": [{"id": f.id, "name": f.username or f"Игрок {f.id}"} for f in friends],
            "inventory": [{"name": i.item_name, "price": i.item_price} for i in inv]
        })

async def api_ref_join(request):
    body = await request.json()
    new_uid = int(body["user_id"])
    ref_id = int(body["referrer_id"])
    async with Session() as s:
        u = await get_user(s, new_uid)
        if u.referrer_id is None and new_uid != ref_id:
            u.referrer_id = ref_id
            await s.commit()
    return web.json_response({"ok": True})

async def api_me(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    return web.json_response({"id": uid, "is_admin": is_admin(uid)})

async def start_api():
    app = web.Application()
    app.router.add_post("/api/balance", api_balance)
    app.router.add_post("/api/play", api_play)
    app.router.add_post("/api/stats", api_stats)
    app.router.add_post("/api/ref_join", api_ref_join)
    app.router.add_post("/api/me", api_me)

    async def index_handler(request):
        return web.FileResponse("webapp/index.html")

    app.router.add_get("/", index_handler)
    app.router.add_static("/", "webapp")

    runner = web.AppRunner(app)
    await runner.setup()
    
    port = int(os.getenv("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"API on :{port}")

async def main():
    logging.basicConfig(level=logging.INFO)
    await init_db()
    await start_api()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
