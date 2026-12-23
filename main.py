# main.py
import os
import sys
import asyncio
import logging
from pathlib import Path

from dotenv import load_dotenv
import disnake
from disnake.ext import commands

from utils.db import Database

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
log = logging.getLogger("bot")

TOKEN = os.getenv("DISCORD_TOKEN")
TEST_GUILD_ID = int(os.getenv("TEST_GUILD_ID", "1279173659998683311"))
PREFIX = os.getenv("PREFIX", "!")

BASE_DIR = Path(__file__).resolve().parent
COGS_DIR = BASE_DIR / "cogs"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


class MyBot(commands.Bot):
    def __init__(self):
        intents = disnake.Intents.default()
        intents.members = True
        intents.message_content = True
        intents.voice_states = True
        intents.moderation = True

        super().__init__(
            command_prefix=PREFIX,
            intents=intents,
            test_guilds=[TEST_GUILD_ID],
            max_messages=10000,
        )
        self.db = Database()
        self._setup_done = False

    async def setup_hook(self):
        if self._setup_done:
            return
        self._setup_done = True

        log.info("🔧 setup_hook: инициализация БД...")
        await self.db.create_all_tables()

        log.info("🔧 setup_hook: загрузка когов...")
        self.load_all_cogs()

    def load_all_cogs(self):
        log.info(f"🔍 Поиск когов в: {COGS_DIR}")
        if not COGS_DIR.exists():
            log.error(f"❌ Папка cogs не найдена: {COGS_DIR}")
            return

        loaded, errors = 0, 0
        for path in sorted(COGS_DIR.rglob("*.py")):
            if path.name == "__init__.py":
                continue
            if "__pycache__" in path.parts:
                continue
            if path.name.startswith("_"):
                continue

            rel = path.relative_to(BASE_DIR).with_suffix("")
            module = ".".join(rel.parts)
            try:
                self.load_extension(module)
                log.info(f"✅ Загружен: {module}")
                loaded += 1
            except Exception as e:
                log.error(f"❌ Ошибка загрузки {module}: {e}")
                errors += 1

        log.info(f"📊 Итог: загружено {loaded}, ошибок {errors}")

    async def on_ready(self):
        await self.change_presence(
            status=disnake.Status.online,
            activity=disnake.Activity(
                type=disnake.ActivityType.watching,
                name="🎮 могает.."
            )
        )
        log.info(f"Бот {self.user} готов. Слэш-команд: {len(self.slash_commands)}")
        log.info(f"Persistent views: {len(self.persistent_views)}")
        for view in self.persistent_views:
            log.info(f"   • {view.__class__.__name__}")


async def main():
    log.info(f"📁 Рабочая директория: {Path.cwd()}")
    log.info(f"📁 Файл main.py: {BASE_DIR}")
    log.info(f"📁 Папка cogs: {COGS_DIR} (существует: {COGS_DIR.exists()})")

    bot = MyBot()
    await bot.setup_hook()
    await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())