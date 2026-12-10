"""Ігровий цикл: ніч -> день -> ніч ... Відправляє повідомлення та керує таймерами."""
import asyncio
import html
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from game import manager
from game.models import ROLE_DESCRIPTIONS, ROLE_TITLES, Game, Phase, Role
from keyboards.inline import targets_kb, vote_kb

NIGHT_SECONDS = 60
DAY_SECONDS = 90

log = logging.getLogger(__name__)


def esc(text: str) -> str:
    return html.escape(text)


async def safe_send(bot: Bot, chat_id: int, text: str, **kwargs):
    try:
        return await bot.send_message(chat_id, text, **kwargs)
    except TelegramAPIError as e:
        log.warning("Не вдалося надіслати повідомлення в %s: %s", chat_id, e)
        return None


def _cancel_timer(game: Game) -> None:
    if game.timer and game.timer is not asyncio.current_task():
        game.timer.cancel()
    game.timer = None


def _schedule(bot: Bot, game: Game, seconds: int, phase: Phase, finisher) -> None:
    _cancel_timer(game)
    round_no = game.round

    async def _run() -> None:
        await asyncio.sleep(seconds)
        if game.phase == phase and game.round == round_no:
            await finisher(bot, game)

    game.timer = asyncio.create_task(_run())


# ------------------------------------------------------------ старт
async def start_game(bot: Bot, game: Game) -> None:
    game.assign_roles()
    mafia_names = ", ".join(esc(p.name) for p in game.players.values() if p.role == Role.MAFIA)

    for p in game.players.values():
        text = f"Твоя роль: <b>{ROLE_TITLES[p.role]}</b>\n{ROLE_DESCRIPTIONS[p.role]}"
        if p.role == Role.MAFIA:
            text += f"\n\nКоманда мафії: {mafia_names}"
        await safe_send(bot, p.user_id, text)

    mafia_n = sum(1 for p in game.players.values() if p.role == Role.MAFIA)
    await safe_send(
        bot,
        game.chat_id,
        f"🎭 <b>Гру розпочато!</b>\nГравців: {len(game.players)}, мафіозі: {mafia_n}.\n"
        "Ролі розіслано в приватні повідомлення.",
    )
    await start_night(bot, game)


# ------------------------------------------------------------ ніч
async def start_night(bot: Bot, game: Game) -> None:
    game.round += 1
    game.begin_night()
    await safe_send(
        bot,
        game.chat_id,
        f"🌙 <b>Ніч {game.round}.</b> Місто засинає...\n"
        f"Мафія, лікар і комісар роблять вибір у приваті ({NIGHT_SECONDS} с).",
    )

    alive = game.alive_players()
    for p in alive:
        if p.role == Role.MAFIA:
            victims = [x for x in alive if x.role != Role.MAFIA]
            await safe_send(
                bot, p.user_id, "🔪 Кого прибрати цієї ночі?",
                reply_markup=targets_kb(game.chat_id, "kill", victims),
            )
        elif p.role == Role.DOCTOR:
            await safe_send(
                bot, p.user_id, "💉 Кого врятувати цієї ночі?",
                reply_markup=targets_kb(game.chat_id, "heal", alive),
            )
        elif p.role == Role.DETECTIVE:
            others = [x for x in alive if x.user_id != p.user_id]
            await safe_send(
                bot, p.user_id, "🕵️ Кого перевірити цієї ночі?",
                reply_markup=targets_kb(game.chat_id, "check", others),
            )

    _schedule(bot, game, NIGHT_SECONDS, Phase.NIGHT, finish_night)


async def finish_night(bot: Bot, game: Game) -> None:
    if game.phase != Phase.NIGHT:
        return
    game.phase = Phase.RESOLVING
    victim, saved = game.resolve_night()

    if victim:
        text = f"☀️ Місто прокидається. Цієї ночі вбито <b>{esc(victim.name)}</b>."
        await safe_send(bot, victim.user_id, "💀 Тебе вбила мафія.")
    elif saved:
        text = "☀️ Місто прокидається. Мафія атакувала, але лікар встиг врятувати жертву!"
    else:
        text = "☀️ Місто прокидається. Цієї ночі ніхто не загинув."
    await safe_send(bot, game.chat_id, text)

    if await _check_end(bot, game):
        return
    await start_day(bot, game)


# ------------------------------------------------------------ день
async def start_day(bot: Bot, game: Game) -> None:
    game.begin_day()
    alive = game.alive_players()
    names = "\n".join(f"• {esc(p.name)}" for p in alive)
    await safe_send(
        bot,
        game.chat_id,
        f"🗳 <b>День {game.round}.</b> Обговоріть і проголосуйте ({DAY_SECONDS} с).\n\n"
        f"Живі гравці:\n{names}",
        reply_markup=vote_kb(game.chat_id, alive),
    )
    _schedule(bot, game, DAY_SECONDS, Phase.DAY, finish_day)


async def finish_day(bot: Bot, game: Game) -> None:
    if game.phase != Phase.DAY:
        return
    game.phase = Phase.RESOLVING
    victim, counts = game.resolve_vote()

    if victim:
        votes = counts[victim.user_id]
        await safe_send(
            bot, game.chat_id,
            f"⚖️ Місто стратило <b>{esc(victim.name)}</b> ({votes} голос(ів)).\n"
            f"Його роль: <b>{ROLE_TITLES[victim.role]}</b>.",
        )
    else:
        await safe_send(bot, game.chat_id, "⚖️ Голоси розділились (або всі пропустили) — нікого не страчено.")

    if await _check_end(bot, game):
        return
    await start_night(bot, game)


# ------------------------------------------------------------ кінець
async def _check_end(bot: Bot, game: Game) -> bool:
    winner = game.check_winner()
    if not winner:
        return False
    await end_game(bot, game, winner)
    return True


async def end_game(bot: Bot, game: Game, winner: str | None = None) -> None:
    game.phase = Phase.ENDED
    _cancel_timer(game)
    roles = "\n".join(
        f"{'✅' if p.alive else '💀'} {esc(p.name)} — {ROLE_TITLES[p.role]}"
        for p in game.players.values()
    )
    if winner == "mafia":
        head = "🔪 <b>Перемогла мафія!</b>"
    elif winner == "town":
        head = "🎉 <b>Перемогли мирні жителі!</b>"
    else:
        head = "🛑 <b>Гру зупинено.</b>"
    await safe_send(bot, game.chat_id, f"{head}\n\nРолі:\n{roles}\n\nНова гра: /newgame")
    manager.remove_game(game.chat_id)
