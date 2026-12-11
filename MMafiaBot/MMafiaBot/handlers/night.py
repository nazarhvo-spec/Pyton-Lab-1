"""Нічні дії (мафія / лікар / комісар) — натискання кнопок у приваті."""
from aiogram import Bot, Router
from aiogram.types import CallbackQuery

from game import engine, manager
from game.models import Phase, Role
from keyboards.inline import NightCB

router = Router(name="night")

ACTION_ROLE = {"kill": Role.MAFIA, "heal": Role.DOCTOR, "check": Role.DETECTIVE}


@router.callback_query(NightCB.filter())
async def on_night_action(call: CallbackQuery, callback_data: NightCB, bot: Bot) -> None:
    game = manager.get_game(callback_data.chat_id)
    if not game or game.phase != Phase.NIGHT:
        await call.answer("Ця дія вже неактуальна.", show_alert=True)
        return

    player = game.players.get(call.from_user.id)
    target = game.players.get(callback_data.target)
    action = callback_data.action

    if not player or not player.alive or ACTION_ROLE.get(action) != player.role:
        await call.answer("Ти не можеш це зробити.", show_alert=True)
        return
    if not target or not target.alive:
        await call.answer("Ціль недоступна.", show_alert=True)
        return

    name = engine.esc(target.name)
    if action == "kill":
        game.mafia_votes[player.user_id] = target.user_id
        text = f"🔪 Ти обрав жертву: <b>{name}</b>."
    elif action == "heal":
        game.doctor_target = target.user_id
        text = f"💉 Ти рятуєш: <b>{name}</b>."
    else:
        if target.user_id == player.user_id:
            await call.answer("Себе перевіряти не можна.", show_alert=True)
            return
        game.detective_target = target.user_id
        verdict = "МАФІЯ 🔪" if target.role == Role.MAFIA else "не мафія 👍"
        text = f"🕵️ Результат перевірки: <b>{name}</b> — {verdict}."

    await call.message.edit_text(text)
    await call.answer()

    if game.night_complete():
        await engine.finish_night(bot, game)
