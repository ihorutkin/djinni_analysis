from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import get_tg_token

BOT_TOKEN = get_tg_token()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

from bot.handlers import router as handlers_router

dp.include_router(handlers_router)
