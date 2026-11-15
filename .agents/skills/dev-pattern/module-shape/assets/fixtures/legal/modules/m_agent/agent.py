from modules._contracts.c_memory.memory import MemoryPort
from modules._libraries.l_text.text import clean

from .internal.util import helper
from .m_memory.store import Store


class Agent:
    def __init__(self, hooks=(), name='', memory: MemoryPort | None = None):
        self.store = memory or Store()
        self.name = clean(name) + str(helper())
