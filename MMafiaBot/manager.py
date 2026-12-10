"""Сховище активних ігор у пам'яті (одна гра на чат)."""
from game.models import Game

_games: dict[int, Game] = {}


def get_game(chat_id: int) -> Game | None:
    return _games.get(chat_id)


def create_game(chat_id: int, host_id: int) -> Game:
    game = Game(chat_id=chat_id, host_id=host_id)
    _games[chat_id] = game
    return game


def remove_game(chat_id: int) -> None:
    _games.pop(chat_id, None)
