from aiogram.fsm.state import StatesGroup, State


class SubscribeStates(StatesGroup):
    waiting_for_keywords = State()
