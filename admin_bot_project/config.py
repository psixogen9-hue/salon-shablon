"""
Config for standalone admin bot project.
"""

import os
from pathlib import Path

# Admin bot token
ADMIN_BOT_TOKEN = os.getenv("ADMIN_BOT_TOKEN", "8257935196:AAGTzhgwm9WkM3GHgwPg2dG8KO4GDPfKyeA")

# Telegram user id allowed to moderate requests
ADMIN_BOT_OWNER_ID = int(os.getenv("ADMIN_BOT_OWNER_ID", "6915077397"))

# Main bot token (used to notify client after approve/reject)
MAIN_BOT_TOKEN = os.getenv("BOT_TOKEN", "8517156245:AAHRzCCA6C1JwWXh7xiWgAYZiLQFyz-U2EM")

# Shared database from main project
DB_PATH = str(Path(__file__).resolve().parents[1] / "manicure_bot.db")
