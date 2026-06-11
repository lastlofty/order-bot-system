import os
from dotenv import load_dotenv

load_dotenv()

CLIENT_BOT_TOKEN = os.getenv("CLIENT_BOT_TOKEN")
ADMIN_BOT_TOKEN = os.getenv("ADMIN_BOT_TOKEN")
MANAGER_CHAT_ID = int(os.getenv("MANAGER_CHAT_ID"))
DATABASE_NAME = os.getenv("DATABASE_NAME", "orders.db")