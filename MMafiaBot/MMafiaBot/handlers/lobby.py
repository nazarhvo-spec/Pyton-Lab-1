"""Створення гри та лобі (тільки в групових чатах)."""
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from game import engine, manager
from game.models import Game, Phase
from keyboards.inline import LobbyCB, lobby_kb

MIN_PLAYERS = 4
MAX_PLAYERS = 12

router = Router(name="lobby")
router.message.filter(F.chat.type.in_({"group", "supergroup"}))


def lobby_text(game: Game) -> str:
    names = "\n".join(f"{i}. {engine.esc(p.name)}" for i, p in enumerate(game.players.values(), 1))
    return (
        f"🎭 <b>Набір у гру «Мафія»</b>\n"
        f"Потрібно від {MIN_PLAYERS} до {MAX_PLAYERS} гравців.\n\n"
        f"Гравці ({len(game.players)}):\n{names}\n\n"
        "Ведучий запускає гру командою /begin"
    )


async def refresh_lobby(bot: Bot, game: Game) -> None:
    if game.lobby_message_id is None:
        return
    try:
        await bot.edit_message_text(
            lobby_text(game), chat_id=game.chat_id,
            message_id=game.lobby_message_id, reply_markup=lobby_kb(),
        )
    except TelegramBadRequest:
        pass


@router.message(Command("newgame"))
async def cmd_newgame(message: Message) -> None:
    if manager.get_game(message.chat.id):
        await message.answer("У цьому чаті вже є гра. Зупинити: /stopgame")
        return
    game = manager.create_game(message.chat.id, message.from_user.id)
    game.add_player(message.from_user.id, message.from_user.full_name)
    sent = await message.answer(lobby_text(game), reply_markup=lobby_kb())
    game.lobby_message_id = sent.message_id


@router.callback_query(LobbyCB.filter())
async def on_lobby_button(call: CallbackQuery, callback_data: LobbyCB, bot: Bot) -> None:
    game = manager.get_game(call.message.chat.id)
    if not game or game.phase != Phase.LOBBY:
        await call.answer("Набір уже закрито.", show_alert=True)
        return

    user = call.from_user
    if callback_data.action == "join":
        if user.id in game.players:
            await call.answer("Ти вже в грі.")
            return
        if len(game.players) >= MAX_PLAYERS:
            await call.answer("Лобі заповнене.", show_alert=True)
            return
        # перевіряємо, що бот може написати гравцю в приват (потрібно для ролей)
        try:
            await bot.send_message(user.id, "✅ Ти в грі! Роль прийде сюди, коли ведучий почне гру.")
        except TelegramForbiddenError:
            await call.answer("Спочатку відкрий чат з ботом і натисни /start, потім приєднайся.", show_alert=True)
            return
        game.add_player(user.id, user.full_name)
        await call.answer("Ти приєднався!")
    else:
        if user.id not in game.players:
            await call.answer("Тебе немає в лобі.")
            return
        if user.id == game.host_id:
            await call.answer("Ведучий не може вийти. Використай /stopgame.", show_alert=True)
            return
        del game.players[user.id]
        await call.answer("Ти вийшов.")

    await refresh_lobby(bot, game)


@router.message(Command("players"))
async def cmd_players(message: Message) -> None:
    game = manager.get_game(message.chat.id)
    if not game:
        await message.answer("Гри немає. /newgame")
        return
    lines = "\n".join(
        f"{'🟢' if p.alive else '💀'} {engine.esc(p.name)}" for p in game.players.values()
    )
    await message.answer(f"<b>Гравці:</b>\n{lines}")


@router.message(Command("begin"))
async def cmd_begin(message: Message, bot: Bot) -> None:
    game = manager.get_game(message.chat.id)
    if not game or game.phase != Phase.LOBBY:
        await message.answer("Немає гри в стадії набору. /newgame")
        return
    if message.from_user.id != game.host_id:
        await message.answer("Розпочати може лише ведучий.")
        return
    if len(game.players) < MIN_PLAYERS:
        await message.answer(f"Потрібно щонайменше {MIN_PLAYERS} гравців, зараз {len(game.players)}.")
        return
    game.phase = Phase.RESOLVING  # захист від подвійного /begin
    await engine.start_game(bot, game)


@router.message(Command("stopgame"))
async def cmd_stopgame(message: Message, bot: Bot) -> None:
    game = manager.get_game(message.chat.id)
    if not game:
        await message.answer("Гри немає.")
        return
    member = await bot.get_chat_member(message.chat.id, message.from_user.id)
    is_admin = member.status in {"creator", "administrator"}
    if message.from_user.id != game.host_id and not is_admin:
        await message.answer("Зупинити може лише ведучий або адміністратор.")
        return
    await engine.end_game(bot, game)
