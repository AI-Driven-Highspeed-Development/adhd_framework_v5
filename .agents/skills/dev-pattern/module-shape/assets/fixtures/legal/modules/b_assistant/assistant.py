from modules._libraries.l_text.text import clean
from modules.b_reports.reports import monthly
from modules.m_agent.agent import Agent
from modules.m_agent.x_log.log import on_answer


def build(name):
    return monthly(Agent(hooks=[on_answer], name=clean(name)))
