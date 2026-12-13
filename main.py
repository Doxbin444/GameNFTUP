import asyncio
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, WebAppInfo
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

from loader import dp, db, bot, start_web_app
from config import WEBAPP_URL

@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    db.db_start()
    
    kb = InlineKeyboardBuilder()
    kb.button(text="🎮 Открыть казино", web_app=WebAppInfo(url=WEBAPP_URL))
    kb.adjust(1)
    await message.answer("Добро пожаловать в NFTUP Casino!", reply_markup=kb.as_markup())

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    asyncio.create_task(start_web_app())
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
