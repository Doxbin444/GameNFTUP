# keybords.py
import random
from collections import OrderedDict

from aiogram.types import InlineKeyboardButton, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from captcha_element import captcha_dict
from config import *
from loader import db


def shuffle_dict(d):
    keys = list(d.keys())
    random.shuffle(keys)
    return OrderedDict([(k, d[k]) for k in keys])


async def captcha_keybord(word):
    keybord = InlineKeyboardBuilder()
    button = []
    res = shuffle_dict(captcha_dict)
    for k, v in res.items():
        if len(button) == 6:
            break
        button.append(InlineKeyboardButton(text=f'{v}', callback_data=f'Captcha|{k}|{word}'))
    keybord.add(*button)
    keybord.adjust(3)
    return keybord.as_markup()


def send_stavka():
    keybord = InlineKeyboardBuilder([
        [InlineKeyboardButton(
            text='💸 Сделать ставку',
            url=f'https://tonhub.com/transfer/{TON_WALLET}'
        )]
    ])
    return keybord.as_markup()


def kb_url_Channel():
    keybord = InlineKeyboardBuilder([
        [InlineKeyboardButton(
            text='💸 Сделать ставку',
            url=f'https://tonhub.com/transfer/{TON_WALLET}'
        )]
    ])
    return keybord.as_markup()


def send_okey():
    keybord = InlineKeyboardBuilder([
        [InlineKeyboardButton(text='✅ completed', callback_data=f'null')]
    ])
    return keybord.as_markup()


def get_cashback(user, amount):
    keybord = InlineKeyboardBuilder([
        [InlineKeyboardButton(
            text=f'💸 Получить {round(float(amount), 2)}$',
            callback_data=f'GET_CASH|{user}|{amount}'
        )]
    ])
    return keybord.as_markup()


def get_fake_cashback(amount, status):
    text = f'✅ Кэшбэк получен [{amount}$]' if status else f'💸 Получить {round
