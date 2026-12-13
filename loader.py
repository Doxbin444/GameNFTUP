import asyncio
import logging
import os
import colorama
import aiohttp
from aiogram import Bot, Dispatcher, Router
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram.client.default import DefaultBotProperties

from config import *
from database import DataBase

logging.basicConfig(
    format=u'%(filename)s [LINE:%(lineno)d] #%(levelname)-8s [%(asctime)s]  %(message)s',
    level=logging.INFO
)
colorama.init()

bot = Bot(token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
# Сохраняем в /tmp (локально для контейнера), так как /app/data вызывает ошибки ввода-вывода
db = DataBase('/tmp/database.db')
scheduler = AsyncIOScheduler()
admin = Router()
lock = asyncio.Lock()


class TonClient:
    def __init__(self, wallet: str, api_url: str, api_key: str = ''):
        self.wallet = wallet
        self.api_url = api_url
        self.api_key = api_key
        self._headers = {'Authorization': f'Bearer {api_key}'} if api_key else {}

    async def get_exchange_rates(self):
        url = f'{self.api_url}/rates?tokens=ton&currencies=usd'
        async with aiohttp.ClientSession(headers=self._headers) as s:
            async with s.get(url) as r:
                data = await r.json()
        rate = data.get('rates', {}).get('TON', {}).get('prices', {}).get('USD', 0)

        class _Rate:
            def __init__(self, rate):
                self.rate = rate

        return [_Rate(rate)]

    async def get_transactions(self, limit: int = 20):
        url = f'{self.api_url}/accounts/{self.wallet}/events?limit={limit}'
        async with aiohttp.ClientSession(headers=self._headers) as s:
            async with s.get(url) as r:
                return await r.json()

    def build_pay_url(self, amount_ton: float, comment: str) -> str:
        return f'ton://transfer/{self.wallet}?amount={amount_ton}&text={comment}'

    def build_pay_url_http(self, amount_ton: float, comment: str) -> str:
        return f'https://tonhub.com/transfer/{self.wallet}?amount={amount_ton}&text={comment}'

    async def create_check(self, asset: str, amount: float, pin_to_user_id: int = None):
        class _Check:
            def __init__(self, url):
                self.bot_check_url = url

        return _Check(self.build_pay_url_http(amount_ton=0.0, comment=''))

    async def transfer(self, user_id: int, asset: str, amount: float, spend_id: str):
        raise NotImplementedError('Автоматическая выплата TON требует приватного ключа.')

    async def get_balance(self):
        class _Bal:
            available = 0.0

        return [_Bal()]

    async def create_invoice(self, asset: str, amount: float, description: str = ''):
        class _Inv:
            bot_invoice_url = ''

        return _Inv()

    async def get_checks(self, asset: str = 'USDT', status: str = 'active'):
        return []

    async def delete_check(self, check_id):
        return None


crypto = TonClient(TON_WALLET, TON_API_URL, TON_API_KEY)
