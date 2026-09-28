import os

from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("MODEL_NAME", "gpt-4o-mini")
