from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from game.models import Player


class LobbyCB(CallbackData, prefix="lobby"):
    action: str  # join | leave


class NightCB(CallbackData, prefix="night"):
    chat_id: int
    action: str  # kill | heal | check
    target: int


class VoteCB(CallbackData, prefix="vote"):
    chat_id: int
    target: int  # 0 = пропустити


def lobby_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✋ Приєднатись", callback_data=LobbyCB(action="join"))
    b.button(text="🚪 Вийти", callback_data=LobbyCB(action="leave"))
    b.adjust(2)
    return b.as_markup()


def targets_kb(chat_id: int, action: str, players: list[Player]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in players:
        b.button(text=p.name, callback_data=NightCB(chat_id=chat_id, action=action, target=p.user_id))
    b.adjust(2)
    return b.as_markup()


def vote_kb(chat_id: int, players: list[Player]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in players:
        b.button(text=f"👉 {p.name}", callback_data=VoteCB(chat_id=chat_id, target=p.user_id))
    b.button(text="⏭ Пропустити", callback_data=VoteCB(chat_id=chat_id, target=0))
    b.adjust(2)
    return b.as_markup()
