# ============================================================
# run.py — бот + API + игровая логика + админка
import subprocess
import sys

# Принудительная установка библиотек при старте (для Bothost)
try:
    import greenlet
except ImportError:
    print("Установка greenlet и SQLAlchemy...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "greenlet", "SQLAlchemy[asyncio]"])
    print("Установка завершена!")# ============================================================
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
    balance: Mapped[int] = mapped_column(Integer, default=0)
    last_bonus: Mapped[object] = mapped_column(DateTime, nullable=True)

class Bet(Base):
    __tablename__ = "bets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    game: Mapped[str] = mapped_column(String(32))
    amount: Mapped[int] = mapped_column(Integer)
    payout: Mapped[int] = mapped_column(Integer, default=0)
    win: Mapped[int] = mapped_column(Integer, default=0)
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

def game_roulette(bet, bet_type, value=None):
    n = random.randint(0,36)
    red = {1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}
    if bet_type == "number":
        win = n == value; mult = 36
    elif bet_type == "red":
        win = n in red; mult = 2
    elif bet_type == "black":
        win = n != 0 and n not in red; mult = 2
    elif bet_type == "even":
        win = n != 0 and n % 2 == 0; mult = 2
    elif bet_type == "odd":
        win = n % 2 == 1; mult = 2
    else:
        return False, 0, {"error":"type"}
    return win, bet*mult if win else 0, {"number": n, "mult": mult if win else 0}

def game_crash(bet, cashout_at):
    u = random.random()
    crash = round(1 / (1 - u), 2) if u < 0.99 else 100.0
    crash = min(crash, 100.0)
    win = cashout_at <= crash
    payout = int(bet * cashout_at) if win else 0
    return win, payout, {"crash": crash, "cashout": cashout_at}

def game_wheel(bet, sector):
    seg = random.randint(0,24)
    if seg == 0: mult = 10
    elif seg <= 4: mult = 5
    elif seg <= 12: mult = 2
    else: mult = 0
    if sector == "low": win = seg <= 4
    elif sector == "mid": win = 5 <= seg <= 12
    elif sector == "high": win = seg >= 13
    else: return False, 0, {"error":"sector"}
    return win, int(bet*mult) if win else 0, {"segment": seg, "mult": mult if win else 0}

GAMES = {
    "slots": game_slots, "dice": game_dice, "coin": game_coin,
    "mines": game_mines, "roulette": game_roulette,
    "crash": game_crash, "wheel": game_wheel,
}

# ==================== BOT ====================
bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

def main_menu():
    kb = InlineKeyboardBuilder()
    kb.button(text="🎮 Открыть казино", web_app=WebAppInfo(url=WEBAPP_URL))
    kb.button(text="💰 Баланс", callback_data="balance")
    kb.button(text="🎁 Бонус", callback_data="bonus")
    kb.adjust(1,1,1)
    return kb.as_markup()

@dp.message(CommandStart())
async def cmd_start(m: Message):
    async with Session() as s:
        u = await get_user(s, m.from_user.id, m.from_user.username)
    txt = f"<b>Добро пожаловать в Casino!</b>\n\n💰 Баланс: <b>{u.balance}</b> 💵"
    if is_admin(m.from_user.id):
        txt += "\n\n⚙️ Вы администратор. Команда: /admin"
    await m.answer(txt, reply_markup=main_menu())

@dp.callback_query(lambda c: c.data == "balance")
async def cb_balance(c: CallbackQuery):
    async with Session() as s:
        u = await get_user(s, c.from_user.id)
    await c.answer(f"Баланс: {u.balance} 💵", show_alert=True)

@dp.callback_query(lambda c: c.data == "bonus")
async def cb_bonus(c: CallbackQuery):
    async with Session() as s:
        u = await get_user(s, c.from_user.id)
        now = datetime.utcnow()
        if u.last_bonus is None or now - u.last_bonus >= timedelta(hours=24):
            u.balance += DAILY_BONUS
            u.last_bonus = now
            await s.commit()
            await c.answer(f"+{DAILY_BONUS} 💵", show_alert=True)
        else:
            await c.answer("Бонус уже получен сегодня", show_alert=True)

# ---------- ADMIN COMMANDS ----------
@dp.message(Command("admin"))
async def cmd_admin(m: Message):
    if not is_admin(m.from_user.id): return
    kb = InlineKeyboardBuilder()
    kb.button(text="💰 Выдать", callback_data="adm_hint")
    kb.button(text="📊 Журнал", callback_data="adm_hint")
    kb.adjust(1,1)
    await m.answer(
        "<b>Админ-панель</b>\n\n"
        "<code>/give USER_ID СУММА [причина]</code>\n"
        "<code>/take USER_ID СУММА [причина]</code>\n"
        "<code>/setbal USER_ID СУММА</code>\n"
        "<code>/find ID_или_username</code>",
        reply_markup=kb.as_markup())

@dp.callback_query(lambda c: c.data == "adm_hint")
async def cb_adm_hint(c: CallbackQuery):
    await c.answer("Используйте команды из сообщения выше", show_alert=True)

@dp.message(Command("give"))
async def cmd_give(m: Message):
    if not is_admin(m.from_user.id): return
    parts = m.text.split(maxsplit=3)
    if len(parts) < 3:
        await m.answer("Формат: <code>/give USER_ID СУММА [причина]</code>"); return
    try:
        target_id = int(parts[1]); amount = int(parts[2])
    except ValueError:
        await m.answer("USER_ID и СУММА — числа"); return
    reason = parts[3] if len(parts) > 3 else None
    async with Session() as s:
        u = await s.get(User, target_id)
        if u is None:
            u = User(id=target_id, username=None, balance=amount)
            s.add(u)
        else:
            u.balance += amount
        s.add(AdminLog(admin_id=m.from_user.id, target_id=target_id,
                       delta=amount, reason=reason))
        await s.commit(); await s.refresh(u)
        nb = u.balance
    await m.answer(f"✅ +{amount} 💵 → <code>{target_id}</code>\nБаланс: <b>{nb}</b>")
    try:
        await bot.send_message(target_id,
            f"💰 Начислено <b>{amount}</b> 💵\n"
            + (f"Причина: {reason}\n" if reason else "")
            + f"Баланс: <b>{nb}</b> 💵")
    except Exception:
        pass

@dp.message(Command("take"))
async def cmd_take(m: Message):
    if not is_admin(m.from_user.id): return
    parts = m.text.split(maxsplit=3)
    if len(parts) < 3:
        await m.answer("Формат: <code>/take USER_ID СУММА [причина]</code>"); return
    try:
        target_id = int(parts[1]); amount = int(parts[2])
    except ValueError:
        await m.answer("USER_ID и СУММА — числа"); return
    reason = parts[3] if len(parts) > 3 else None
    async with Session() as s:
        u = await s.get(User, target_id)
        if u is None:
            await m.answer("Пользователь не найден"); return
        u.balance = max(0, u.balance - amount)
        s.add(AdminLog(admin_id=m.from_user.id, target_id=target_id,
                       delta=-amount, reason=reason))
        await s.commit()
        nb = u.balance
    await m.answer(f"✅ -{amount} 💵 у <code>{target_id}</code>\nБаланс: <b>{nb}</b>")

@dp.message(Command("setbal"))
async def cmd_setbal(m: Message):
    if not is_admin(m.from_user.id): return
    parts = m.text.split(maxsplit=2)
    if len(parts) < 3:
        await m.answer("Формат: <code>/setbal USER_ID СУММА</code>"); return
    try:
        target_id = int(parts[1]); amount = int(parts[2])
    except ValueError:
        await m.answer("Неверные параметры"); return
    async with Session() as s:
        u = await s.get(User, target_id)
        old = u.balance if u else 0
        if u is None:
            u = User(id=target_id, username=None, balance=amount)
            s.add(u)
        else:
            u.balance = amount
        s.add(AdminLog(admin_id=m.from_user.id, target_id=target_id,
                       delta=amount - old, reason="setbal"))
        await s.commit()
    await m.answer(f"✅ Баланс <code>{target_id}</code> = <b>{amount}</b> 💵")

@dp.message(Command("find"))
async def cmd_find(m: Message):
    if not is_admin(m.from_user.id): return
    parts = m.text.split(maxsplit=1)
    if len(parts) < 2:
        await m.answer("Формат: <code>/find ID_или_username</code>"); return
    q = parts[1].lstrip("@")
    async with Session() as s:
        if q.isdigit():
            u = await s.get(User, int(q))
            found = [u] if u else []
        else:
            rows = await s.execute(select(User).where(User.username == q))
            found = list(rows.scalars().all())
    if not found:
        await m.answer("Не найдено"); return
    lines = [f"<code>{x.id}</code> @{x.username or '-'} — <b>{x.balance}</b> 💵" for x in found]
    await m.answer("\n".join(lines))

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

async def api_bonus(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    async with Session() as s:
        u = await get_user(s, uid)
        now = datetime.utcnow()
        if u.last_bonus is None or now - u.last_bonus >= timedelta(hours=24):
            u.balance += DAILY_BONUS
            u.last_bonus = now
            await s.commit()
            return web.json_response({"bonus": DAILY_BONUS, "balance": u.balance})
        return web.json_response({"bonus": 0, "balance": u.balance})

async def api_play(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    body = await request.json()
    game = body.get("game"); bet = int(body.get("bet", 0))
    if game not in GAMES: return web.json_response({"error":"game"}, status=400)
    if bet < 10: return web.json_response({"error":"min_bet"}, status=400)
    async with Session() as s:
        u = await get_user(s, uid)
        if u.balance < bet:
            return web.json_response({"error":"no_funds","balance":u.balance}, status=400)
        fn = GAMES[game]; p = body.get("params", {})
        if game == "coin": win, payout, detail = fn(bet, p.get("choice","heads"))
        elif game == "dice": win, payout, detail = fn(bet, int(p.get("target",3)))
        elif game == "mines": win, payout, detail = fn(bet, int(p.get("mines",3)), int(p.get("picks",1)))
        elif game == "roulette": win, payout, detail = fn(bet, p.get("bet_type","red"), p.get("value"))
        elif game == "crash": win, payout, detail = fn(bet, float(p.get("cashout",2.0)))
        elif game == "wheel": win, payout, detail = fn(bet, p.get("sector","low"))
        else: win, payout, detail = fn(bet)
        u.balance = max(0, u.balance - bet + payout)
        s.add(Bet(user_id=uid, game=game, amount=bet, payout=payout, win=int(win)))
        await s.commit()
        return web.json_response({"win": win, "payout": payout,
                                  "detail": detail, "balance": u.balance})

async def api_history(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    async with Session() as s:
        rows = (await s.execute(
            select(Bet).where(Bet.user_id==uid).order_by(Bet.id.desc()).limit(20)
        )).scalars().all()
        return web.json_response({"items":[{
            "game":r.game,"amount":r.amount,"payout":r.payout,
            "win":bool(r.win),"at":r.created_at.isoformat()
        } for r in rows]})

async def api_me(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error":"auth"}, status=401)
    return web.json_response({"id": uid, "is_admin": is_admin(uid)})

async def api_admin_give(request):
    uid = await get_uid(request)
    if not uid or not is_admin(uid):
        return web.json_response({"error":"forbidden"}, status=403)
    b = await request.json()
    target_id = int(b["user_id"]); amount = int(b["amount"])
    reason = b.get("reason")
    async with Session() as s:
        u = await s.get(User, target_id)
        if u is None:
            u = User(id=target_id, username=None, balance=amount)
            s.add(u)
        else:
            u.balance += amount
        s.add(AdminLog(admin_id=uid, target_id=target_id, delta=amount, reason=reason))
        await s.commit(); await s.refresh(u)
        return web.json_response({"ok": True, "balance": u.balance})

async def api_admin_log(request):
    uid = await get_uid(request)
    if not uid or not is_admin(uid):
        return web.json_response({"error":"forbidden"}, status=403)
    async with Session() as s:
        rows = (await s.execute(
            select(AdminLog).order_by(AdminLog.id.desc()).limit(50)
        )).scalars().all()
        return web.json_response({"items":[{
            "admin": r.admin_id, "target": r.target_id,
            "delta": r.delta, "reason": r.reason,
            "at": r.created_at.isoformat()
        } for r in rows]})

async def api_admin_find(request):
    uid = await get_uid(request)
    if not uid or not is_admin(uid):
        return web.json_response({"error":"forbidden"}, status=403)
    b = await request.json()
    q = str(b.get("query","")).lstrip("@")
    async with Session() as s:
        if q.isdigit():
            u = await s.get(User, int(q))
            found = [u] if u else []
        else:
            rows = await s.execute(select(User).where(User.username == q))
            found = list(rows.scalars().all())
        return web.json_response({"items":[{
            "id": x.id, "username": x.username, "balance": x.balance
        } for x in found]})

async def start_api():
    app = web.Application()
    app.router.add_post("/api/balance", api_balance)
    app.router.add_post("/api/bonus", api_bonus)
    app.router.add_post("/api/play", api_play)
    app.router.add_post("/api/history", api_history)
    app.router.add_post("/api/me", api_me)
    app.router.add_post("/api/admin/give", api_admin_give)
    app.router.add_post("/api/admin/log", api_admin_log)
    app.router.add_post("/api/admin/find", api_admin_find)

    # Принудительная отдача index.html при заходе на корень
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
