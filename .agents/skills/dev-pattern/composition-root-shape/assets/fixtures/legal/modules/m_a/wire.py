# adhd:composition-root
import os

from dotenv import load_dotenv


def settings() -> dict:
    load_dotenv()
    return {"model_name": os.environ.get("MODEL_NAME", "")}
