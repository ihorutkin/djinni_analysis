from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import get_tg_token

BOT_TOKEN = get_tg_token()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
