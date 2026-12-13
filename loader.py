import asyncio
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
    site = web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", 8080)))
    await site.start()
    print("WebApp API started")
