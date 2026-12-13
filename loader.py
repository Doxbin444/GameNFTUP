import asyncio
import os
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiohttp import web
from aiogram.client.default import DefaultBotProperties

from config import *
from database import DataBase

logging.basicConfig(level=logging.INFO)

bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
db = DataBase('database.db')

async def start_web_app():
    from web_api import setup_web_routes
    app = web.Application()
    setup_web_routes(app)
    app.router.add_static('/', 'webapp', show_index=True)
    
    runner = web.AppRunner(app)
    await runner.setup()
    
    # ИСПРАВЛЕНИЕ: Берем порт из переменных Bothost (по умолчанию 3000)
    port = int(os.getenv("PORT", 3000))
    
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"WebApp API started on port {port}")
