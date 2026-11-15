from modules._libraries.l_text.text import clean
from modules.m_agent.agent import Agent


def on_answer(view):
    return clean(str(view)), Agent
