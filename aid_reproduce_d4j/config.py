"""AID-D4J 配置文件"""
import os

LLM_API_KEY = "sk-yl51F6cfknPE-2jOloe3aw"
LLM_BASE_URL = "https://xplt.sdu.edu.cn:4000"
LLM_MODEL = "SDU-AI/DeepSeek-V4-Flash"
TEMPERATURE = 0.7
MAX_RETRIES = 3

MAX_VARIANTS = 4
MAX_INPUTS = 20
INPUT_TIMEOUT = 30
COMPILE_TIMEOUT = 30
RUN_TIMEOUT = 10

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D4J_DESC_JSON = os.path.join(BASE_DIR, "Defects4J-Desc.json")
TEMP_DIR = os.path.join(BASE_DIR, "aid_reproduce_d4j", ".temp")
PROMPT_DIR = os.path.join(BASE_DIR, "PromptTemplates")
QUIXBUGS_DIR = os.path.join(BASE_DIR, "QuixBugs")

os.makedirs(TEMP_DIR, exist_ok=True)
