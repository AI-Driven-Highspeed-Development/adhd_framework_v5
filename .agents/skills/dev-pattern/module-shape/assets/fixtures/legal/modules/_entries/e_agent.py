import importlib
import os

from modules.b_assistant.assistant import build

build(os.environ.get('NAME', ''))
