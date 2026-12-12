# ============================================================
# run.py — бот + API + игровая логика + админка
# ============================================================
import subprocess
import sys

try:
    import greenlet
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "greenlet", "SQLAlchemy[asyncio]"])

import asyncio, logging, os, random, json
from datetime import datetime, timedelta
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.utils.web_app import safe_parse_webapp_init_data
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import BigInteger, Integer, String, DateTime, select, func

# ==================== CONFIG ====================
BOT_TOKEN = "9146579038:AAGRsevbyzecTUqNO6Isgyw0M4NRNi1kkw8"
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://CHANGE-ME.trycloudflare.com")
START_BALANCE = 1000
ADMIN_IDS = {216926690}

# ==================== DB ====================
class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    photo_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    balance: Mapped[int] = mapped_column(Integer, default=1000)
    last_bonus: Mapped[object] = mapped_column(DateTime, nullable=True)
    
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

class GameState(Base):
    __tablename__ = "game_states"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    game: Mapped[str] = mapped_column(String(32))
    payload: Mapped[str] = mapped_column(String(2048))
    created_at: Mapped[object] = mapped_column(DateTime, server_default=func.now())

engine = create_async_engine("sqlite+aiosqlite:///casino.db")
Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_user(s: AsyncSession, uid: int, uname: str | None = None, photo: str | None = None) -> User:
    u = await s.get(User, uid)
    if u is None:
        u = User(id=uid, username=uname, photo_url=photo, balance=START_BALANCE)
        s.add(u); await s.commit(); await s.refresh(u)
    elif photo and u.photo_url != photo:
        u.photo_url = photo
        await s.commit()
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
    return win, int(bet*round(6/(6-target), 2)) if win else 0, {"roll": roll}

def game_coin(bet, choice):
    side = random.choice(["heads","tails"])
    return side == choice, bet*2 if side == choice else 0, {"side": side}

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
    args = m.text.split()
    ref_id = None
    if len(args) > 1 and args[1].startswith("ref_"):
        ref_id = int(args[1].replace("ref_", ""))
        
    async with Session() as s:
        u = await get_user(s, m.from_user.id, m.from_user.username)
        if ref_id and u.referrer_id is None and ref_id != m.from_user.id:
            u.referrer_id = ref_id
            await s.commit()
            
    await m.answer(f"<b>Добро пожаловать!</b>\n💰 Баланс: <b>{u.balance}</b>", reply_markup=main_menu())

# ==================== WEB API ====================
async def get_uid(request: web.Request):
    try:
        data = safe_parse_webapp_init_data(BOT_TOKEN, request.headers.get("X-Telegram-Init-Data", ""))
        return data.user.id
    except Exception:
        return None

async def api_me(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    return web.json_response({"id": uid, "is_admin": is_admin(uid)})

async def api_profile(request):
    uid = await get_uid(request)
    body = await request.json()
    target_id = int(body.get("target_id", uid))
    
    async with Session() as s:
        u = await get_user(s, target_id)
        inv = (await s.execute(select(Inventory).where(Inventory.user_id == target_id))).scalars().all()
        friends_cnt = (await s.execute(select(func.count()).select_from(User).where(User.referrer_id == target_id))).scalar()
        
        return web.json_response({
            "id": u.id, "name": u.username or f"Игрок {u.id}", "photo": u.photo_url, "balance": u.balance,
            "stats": {"total_bet": u.total_bet, "games": u.games_played, "wins": u.wins_count, "favorite": u.favorite_game or "Нет"},
            "friends_count": friends_cnt,
            "inventory": [{"name": i.item_name, "price": i.item_price} for i in inv]
        })

async def api_friends(request):
    uid = await get_uid(request)
    async with Session() as s:
        friends = (await s.execute(select(User).where(User.referrer_id == uid))).scalars().all()
        return web.json_response({"friends": [{"id": f.id, "name": f.username or f"Игрок {f.id}", "photo": f.photo_url, "username": f.username} for f in friends]})

async def api_balance(request):
    uid = await get_uid(request)
    async with Session() as s:
        u = await get_user(s, uid)
        return web.json_response({"balance": u.balance})

async def api_play(request):
    uid = await get_uid(request)
    body = await request.json()
    game, bet = body.get("game"), int(body.get("bet", 0))
    
    async with Session() as s:
        u = await get_user(s, uid)
        if u.balance < bet: return web.json_response({"error":"no_funds"}, status=400)
            
        if game == "slots": win, payout, detail = game_slots(bet)
        elif game == "dice": win, payout, detail = game_dice(bet)
        else: win, payout, detail = game_coin(bet, "heads")
        
        u.balance = max(0, u.balance - bet + payout)
        u.total_bet += bet
        u.games_played += 1
        if payout > bet:
            u.total_win_sum += (payout - bet)
            u.wins_count += 1
        u.favorite_game = game

        gift = None
        if win and payout >= 500 and random.random() < 0.1:
            gifts = [("Плюшевый мишка", 100), ("Синяя звезда", 250), ("Красная роза", 50), ("Бриллиант", 500)]
            g_name, g_price = random.choice(gifts)
            s.add(Inventory(user_id=uid, item_name=g_name, item_price=g_price))
            gift = {"name": g_name, "price": g_price}

        await s.commit()
        return web.json_response({"win": win, "payout": payout, "detail": detail, "balance": u.balance, "gift": gift})

async def api_mines(request):
    uid = await get_uid(request)
    body = await request.json()
    action = body.get("action")
    
    async with Session() as s:
        u = await get_user(s, uid)
        
        if action == "start":
            bet, mines = int(body["bet"]), int(body["mines"])
            if u.balance < bet: return web.json_response({"error":"no_funds"}, status=400)
            
            u.balance -= bet
            await s.commit()
            
            cells = list(range(25))
            random.shuffle(cells)
            mine_positions = sorted(cells[:mines])
            
            st = GameState(user_id=uid, game="mines", payload=json.dumps({"bet":bet, "mines":mines, "field":mine_positions, "opened":[]}))
            s.add(st)
            await s.commit()
            return web.json_response({"id": st.id, "balance": u.balance})

        elif action == "open":
            game_id, cell = int(body["id"]), int(body["cell"])
            st = await s.get(GameState, game_id)
            if not st: return web.json_response({"error":"game_not_found"}, status=404)
            
            p = json.loads(st.payload)
            if cell in p["field"]:
                await s.delete(st)
                await s.commit()
                return web.json_response({"boom": True, "field": p["field"], "balance": u.balance})
            
            if cell not in p["opened"]: p["opened"].append(cell)
            st.payload = json.dumps(p)
            await s.commit()
            return web.json_response({"opened": p["opened"], "mines": p["mines"]})

        elif action == "cashout":
            game_id = int(body["id"])
            st = await s.get(GameState, game_id)
            p = json.loads(st.payload)
            
            opened, mines, bet = len(p["opened"]), p["mines"], p["bet"]
            if opened == 0: return web.json_response({"error":"no_opened"}, status=400)
            
            safe = 25 - mines
            mult = 1.0
            for i in range(opened): mult *= (25 - i) / (safe - i)
            mult = round(mult * 0.97, 2)
            payout = int(bet * mult)
            
            u.balance += payout
            s.add(Bet(user_id=uid, game="mines", amount=bet, payout=payout, win=1))
            await s.delete(st)
            await s.commit()
            return web.json_response({"win": True, "payout": payout, "mult": mult, "balance": u.balance})

async def start_api():
    app = web.Application()
    app.router.add_post("/api/me", api_me)
    app.router.add_post("/api/profile", api_profile)
    app.router.add_post("/api/friends", api_friends)
    app.router.add_post("/api/balance", api_balance)
    app.router.add_post("/api/play", api_play)
    app.router.add_post("/api/mines", api_mines)

    async def index_handler(request): return web.FileResponse("webapp/index.html")
    app.router.add_get("/", index_handler)
    app.router.add_static("/", "webapp")

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", 8080)))
    await site.start()

async def main():
    await init_db()
    await start_api()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
