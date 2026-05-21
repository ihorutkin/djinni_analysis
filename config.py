import os

import dotenv

dotenv.load_dotenv()


def get_tg_token():
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not et in environment")

    return token
