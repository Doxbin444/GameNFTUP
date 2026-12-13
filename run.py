# ============================================================
# run.py — бот + API + игры + админка
# ============================================================
import subprocess, sys
try:
    import greenlet
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "greenlet", "SQLAlchemy[asyncio]"])

import asyncio, logging, os, random, json
from datetime import datetime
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

# ==================== НАСТРОЙКИ ====================
BOT_TOKEN = "9146579038:AAGRsevbyzecTUqNO6Isgyw0M4NRNi1kkw8"
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://bot-1797114699-7133-nftup.bothost.tech")
START_BALANCE = 1000
ADMIN_IDS = {216926690} # <-- ВАШ ID

# ==================== БАЗА ДАННЫХ ====================
class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    photo_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    balance: Mapped[int] = mapped_column(Integer, default=1000)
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

class GameState(Base):
    __tablename__ = "game_states"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    payload: Mapped[str] = mapped_column(String(2048))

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

# ==================== БОТ ====================
bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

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
            
    kb = InlineKeyboardBuilder()
    kb.button(text="🎮 Открыть казино", web_app=WebAppInfo(url=WEBAPP_URL))
    
    # Если админ, добавляем кнопку
    if m.from_user.id in ADMIN_IDS:
        kb.button(text="⚙️ Админ-панель", callback_data="admin_panel")
        
    kb.adjust(1)
    await m.answer(f"Добро пожаловать!\n💰 Ваш баланс: <b>{u.balance}</b>", reply_markup=kb.as_markup())

# ==================== WEB API ====================
async def get_uid(request: web.Request):
    try:
        data = safe_parse_webapp_init_data(BOT_TOKEN, request.headers.get("X-Telegram-Init-Data", ""))
        return data.user.id, data.user.first_name, data.user.username, data.user.photo_url
    except Exception:
        return None, None, None, None

async def api_me(request):
    uid, _, _, photo = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    async with Session() as s:
        u = await get_user(s, uid, photo=photo)
        return web.json_response({"id": uid, "balance": u.balance, "is_admin": uid in ADMIN_IDS})

async def api_give(request):
    uid, _, _, _ = await get_uid(request)
    if uid not in ADMIN_IDS: return web.json_response({"error":"forbidden"}, status=403)
    
    body = await request.json()
    target = int(body.get("target_id"))
    amount = int(body.get("amount"))
    
    async with Session() as s:
        u = await get_user(s, target)
        u.balance += amount
        await s.commit()
        return web.json_response({"ok": True, "new_balance": u.balance})

async def api_profile(request):
    uid, _, _, _ = await get_uid(request)
    body = await request.json()
    target_id = int(body.get("target_id", uid))
    
    async with Session() as s:
        u = await get_user(s, target_id)
        friends_cnt = (await s.execute(select(func.count()).select_from(User).where(User.referrer_id == target_id))).scalar()
        
        return web.json_response({
            "id": u.id, "name": u.username or f"Игрок {u.id}", "photo": u.photo_url, "balance": u.balance,
            "stats": {"total_bet": u.total_bet, "games": u.games_played, "wins": u.wins_count, "favorite": u.favorite_game or "Нет"},
            "friends_count": friends_cnt
        })

async def api_friends(request):
    uid, _, _, _ = await get_uid(request)
    async with Session() as s:
        friends = (await s.execute(select(User).where(User.referrer_id == uid))).scalars().all()
        return web.json_response({"friends": [{"id": f.id, "name": f.username or f"Игрок {f.id}", "photo": f.photo_url, "username": f.username} for f in friends]})

async def api_balance(request):
    uid, _, _, _ = await get_uid(request)
    async with Session() as s:
        u = await get_user(s, uid)
        return web.json_response({"balance": u.balance})

async def api_play(request):
    uid, _, _, _ = await get_uid(request)
    body = await request.json()
    game, bet = body.get("game"), int(body.get("bet", 0))
    
    async with Session() as s:
        u = await get_user(s, uid)
        if u.balance < bet: return web.json_response({"error":"no_funds"}, status=400)
            
        win, payout, detail = False, 0, {}
        if game == "slots":
            r = [random.choice(["🍒","🍋","🍊","🍇","⭐","💎","7️⃣"]) for _ in range(3)]
            if r[0]==r[1]==r[2]: win, payout = True, bet*5
            elif r[0]==r[1] or r[1]==r[2] or r[0]==r[2]: win, payout = True, bet*2
            detail = {"reels": r}
        elif game == "dice":
            roll = random.randint(1,6); win = roll > 3; payout = bet*2 if win else 0
            detail = {"roll": roll}
        elif game == "coin":
            side = random.choice(["heads","tails"]); win = side == "heads"; payout = bet*2 if win else 0
            detail = {"side": side}

        u.balance = max(0, u.balance - bet + payout)
        u.total_bet += bet; u.games_played += 1
        if payout > bet: u.total_win_sum += (payout - bet); u.wins_count += 1
        u.favorite_game = game

        await s.commit()
        return web.json_response({"win": win, "payout": payout, "detail": detail, "balance": u.balance})

async def api_mines(request):
    uid, _, _, _ = await get_uid(request)
    body = await request.json()
    action = body.get("action")
    
    async with Session() as s:
        u = await get_user(s, uid)
        if action == "start":
            bet, mines = int(body["bet"]), int(body["mines"])
            if u.balance < bet: return web.json_response({"error":"no_funds"}, status=400)
            u.balance -= bet; await s.commit()
            
            cells = list(range(25)); random.shuffle(cells)
            mine_positions = sorted(cells[:mines])
            st = GameState(user_id=uid, payload=json.dumps({"bet":bet, "mines":mines, "field":mine_positions, "opened":[]}))
            s.add(st); await s.commit()
            return web.json_response({"id": st.id, "balance": u.balance})

        elif action == "open":
            game_id, cell = int(body["id"]), int(body["cell"])
            st = await s.get(GameState, game_id)
            p = json.loads(st.payload)
            if cell in p["field"]:
                await s.delete(st); await s.commit()
                return web.json_response({"boom": True, "field": p["field"]})
            if cell not in p["opened"]: p["opened"].append(cell)
            st.payload = json.dumps(p); await s.commit()
            return web.json_response({"opened": p["opened"]})

        elif action == "cashout":
            game_id = int(body["id"])
            st = await s.get(GameState, game_id)
            p = json.loads(st.payload)
            opened, mines, bet = len(p["opened"]), p["mines"], p["bet"]
            if opened == 0: return web.json_response({"error":"no_opened"}, status=400)
            
            safe = 25 - mines; mult = 1.0
            for i in range(opened): mult *= (25 - i) / (safe - i)
            mult = round(mult * 0.97, 2); payout = int(bet * mult)
            
            u.balance += payout; await s.delete(st); await s.commit()
            return web.json_response({"win": True, "payout": payout, "mult": mult, "balance": u.balance})

async def start_api():
    app = web.Application()
    app.router.add_post("/api/me", api_me)
    app.router.add_post("/api/give", api_give)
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
