"""Денне голосування в груповому чаті."""
from aiogram import Bot, Router
from aiogram.types import CallbackQuery

from game import engine, manager
from game.models import Phase
from keyboards.inline import VoteCB

router = Router(name="day")


@router.callback_query(VoteCB.filter())
async def on_vote(call: CallbackQuery, callback_data: VoteCB, bot: Bot) -> None:
    game = manager.get_game(callback_data.chat_id)
    if not game or game.phase != Phase.DAY:
        await call.answer("Голосування вже закрито.", show_alert=True)
        return

    voter = game.players.get(call.from_user.id)
    if not voter or not voter.alive:
        await call.answer("Голосувати можуть лише живі гравці.", show_alert=True)
        return

    if callback_data.target == 0:
        game.day_votes[voter.user_id] = 0
        await call.answer("Ти пропустив голосування.")
    else:
        target = game.players.get(callback_data.target)
        if not target or not target.alive:
            await call.answer("Ціль недоступна.", show_alert=True)
            return
        game.day_votes[voter.user_id] = target.user_id
        await call.answer(f"Твій голос: {target.name}")

    if game.day_complete():
        await engine.finish_day(bot, game)
