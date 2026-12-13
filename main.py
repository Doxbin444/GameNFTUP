import asyncio
import logging
import os
import random
import sqlite3
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.utils.web_app import safe_parse_webapp_init_data

# ================= НАСТРОЙКИ =================
BOT_TOKEN = '9146579038:AAGRsevbyzecTUqNO6Isgyw0M4NRNi1kkw8'
WEBAPP_URL = "https://bot-1797114699-7133-nftup.bothost.tech"
ADMIN_IDS = {216926690}

# ================= БАЗА =================
os.makedirs('/app/data', exist_ok=True)
db = sqlite3.connect('/app/data/database.db', check_same_thread=False)
cursor = db.cursor()
cursor.execute('CREATE TABLE IF NOT EXISTS web_users(user_id INTEGER PRIMARY KEY, stars INTEGER DEFAULT 1000, is_banned INTEGER DEFAULT 0)')
db.commit()

def get_user(uid):
    cursor.execute('SELECT stars, is_banned FROM web_users WHERE user_id = ?', (uid,))
    res = cursor.fetchone()
    if not res:
        cursor.execute('INSERT INTO web_users (user_id, stars) VALUES (?, 1000)', (uid,))
        db.commit()
        return 1000, 0
    return res[0], res[1]

# ================= БОТ =================
bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: Message):
    get_user(message.from_user.id)
    kb = InlineKeyboardBuilder()
    kb.button(text="🎮 Открыть казино", web_app=WebAppInfo(url=WEBAPP_URL))
    kb.adjust(1)
    await message.answer("Добро пожаловать в NFTUP Casino!", reply_markup=kb.as_markup())

# ================= API ДЛЯ WEBAPP =================
async def get_uid(request):
    try:
        data = safe_parse_webapp_init_data(BOT_TOKEN, request.headers.get("X-Telegram-Init-Data", ""))
        return data.user.id
    except:
        return None

async def api_me(request):
    uid = await get_uid(request)
    if not uid: return web.json_response({"error": "auth"}, status=401)
    stars, is_banned = get_user(uid)
    return web.json_response({"id": uid, "balance": stars, "is_admin": uid in ADMIN_IDS, "is_banned": bool(is_banned)})

async def api_balance(request):
    uid = await get_uid(request)
    stars, _ = get_user(uid)
    return web.json_response({"balance": stars})

async def api_give(request):
    uid = await get_uid(request)
    if uid not in ADMIN_IDS: return web.json_response({"error": "forbidden"}, status=403)
    body = await request.json()
    target_id = int(body.get("target_id"))
    amount = int(body.get("amount"))
    cursor.execute('UPDATE web_users SET stars = stars + ? WHERE user_id = ?', (amount, target_id))
    db.commit()
    return web.json_response({"ok": True})

async def api_play(request):
    uid = await get_uid(request)
    stars, is_banned = get_user(uid)
    if is_banned: return web.json_response({"error": "banned"}, status=403)
    
    body = await request.json()
    bet = int(body.get("bet", 0))
    if stars < bet: return web.json_response({"error": "no_funds"}, status=400)
    
    win = random.choice([True, False])
    payout = bet * 2 if win else 0
    
    cursor.execute('UPDATE web_users SET stars = stars - ? + ? WHERE user_id = ?', (bet, payout, uid))
    db.commit()
    new_stars, _ = get_user(uid)
    return web.json_response({"win": win, "payout": payout, "balance": new_stars})

# ================= ЗАПУСК WEB =================
async def start_web():
    app = web.Application()
    app.router.add_post("/api/me", api_me)
    app.router.add_post("/api/give", api_give)
    app.router.add_post("/api/balance", api_balance)
    app.router.add_post("/api/play", api_play)
    
    # Принудительная отдача index.html при заходе на главную
    async def index_handler(request):
        return web.FileResponse('webapp/index.html')
    
    app.router.add_get('/', index_handler)
    app.router.add_static('/', 'webapp')
    
    runner = web.AppRunner(app)
    await runner.setup()
    
    # Берем порт из Bothost
    port = int(os.getenv("PORT", 8080)) 
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"✅ WebApp started on port {port}")

# ================= ОБЩИЙ ЗАПУСК =================
async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    
    # Запускаем веб-сервер в фоне
    asyncio.create_task(start_web())
    
    print("✅ Bot is starting...")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
