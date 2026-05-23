import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.states import SubscribeStates
from crud import get_subscription_by_chat_id, upsert_subscription
from database import SessionLocal

router = Router()


logger = logging.getLogger(__name__)


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    chat_id = message.chat.id
    async with SessionLocal() as session:
        subscription = await get_subscription_by_chat_id(
            session=session, chat_id=chat_id
        )

        logger.info("User %s started bot", chat_id)

        if subscription:
            await message.answer(
                f"Ти вже підписаний на: {subscription.keywords}, щоб змінити введи /resubscribe"
            )
        else:
            await message.answer(
                "Привіт! Введи через кому ключові слова, на які підписатись:"
            )
            await state.set_state(SubscribeStates.waiting_for_keywords)


@router.message(Command("resubscribe"))
async def resubscribe(message: Message, state: FSMContext):
    await state.set_state(SubscribeStates.waiting_for_keywords)
    await message.answer("Введи нові ключові слова через кому:")


@router.message(SubscribeStates.waiting_for_keywords)
async def receive_keywords(message: Message, state: FSMContext):
    raw = message.text or ""
    keywords = [
        keyword.strip().lower() for keyword in raw.split(",") if keyword.strip()
    ]

    if not keywords:
        await message.answer(
            "Не вийшло. Введи слова через кому, наприклад: python, backend, junior"
        )
        return

    async with SessionLocal() as session:
        try:
            subscription, created = await upsert_subscription(
                session=session, chat_id=message.chat.id, keywords=keywords
            )
        except Exception:
            logger.exception(
                "Failed to upsert subscription for chat_id=%s", message.chat.id
            )
            await message.answer("Something went wrong, please try /start again")
            await state.clear()
            return

    await state.clear()
    if created:
        await message.answer(f"Готово, підписав на: {', '.join(keywords)}")
    else:
        await message.answer(f"Готово, оновив підписку на: {', '.join(keywords)}")
