"""Загальні команди: /start, /help, /rules."""
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

router = Router(name="common")

RULES = (
    "<b>📜 Правила мафії</b>\n\n"
    "• Гравці діляться на <b>мафію</b> та <b>мирних</b> (є комісар і лікар).\n"
    "• <b>Ніч:</b> мафія обирає жертву, лікар рятує, комісар перевіряє гравця.\n"
    "• <b>День:</b> усі голосують, кого стратити.\n"
    "• Мирні перемагають, коли вбито всю мафію. Мафія — коли її стає не менше, ніж мирних.\n\n"
    "Мінімум 4 гравці."
)

HELP = (
    "<b>Команди (у групі):</b>\n"
    "/newgame — створити гру\n"
    "/begin — розпочати (лише ведучий)\n"
    "/players — список гравців\n"
    "/stopgame — зупинити гру\n\n"
    "<b>Усюди:</b> /rules — правила, /help — допомога."
)


@router.message(CommandStart(), F.chat.type == "private")
async def start_private(message: Message) -> None:
    await message.answer(
        "🎭 Привіт! Я бот для гри в <b>Мафію</b>.\n\n"
        "1. Додай мене в груповий чат.\n"
        "2. Напиши там /newgame.\n"
        "3. Усі гравці натискають «Приєднатись» (ти вже відкрив чат зі мною — це потрібно, "
        "щоб я міг надсилати ролі).\n\n" + HELP
    )


@router.message(CommandStart())
async def start_group(message: Message) -> None:
    await message.answer("Щоб почати гру, напишіть /newgame. Правила: /rules")


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP)


@router.message(Command("rules"))
async def cmd_rules(message: Message) -> None:
    await message.answer(RULES)
