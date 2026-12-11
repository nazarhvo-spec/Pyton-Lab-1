from aiogram import Router

from . import common, day, lobby, night


def setup_routers() -> Router:
    """Збирає всі роутери в один кореневий."""
    root = Router(name="root")
    root.include_routers(common.router, lobby.router, night.router, day.router)
    return root
