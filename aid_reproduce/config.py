"""AID 论文复现 — 配置文件"""
import os

# LLM 配置
LLM_API_KEY = "sk-yl51F6cfknPE-2jOloe3aw"
LLM_BASE_URL = "https://xplt.sdu.edu.cn:4000"
LLM_MODEL = "SDU-AI/DeepSeek-V4-Flash"
TEMPERATURE = 0.7
MAX_RETRIES = 3

# AID 参数
MAX_VARIANTS = 10          # k：生成的程序变体数
MAX_INPUTS = 100           # 每个生成器产生的输入数
INPUT_TIMEOUT = 30         # 生成器子进程超时（秒）
COMPILE_TIMEOUT = 30       # javac 编译 + MethodRunner 超时（秒）
RUN_TIMEOUT = 10           # 测试执行超时（秒，_run_one 默认）
JACOCO_SUITE_TIMEOUT = 90  # JaCoCo 批量套件超时（秒）
JACOCO_REPORT_TIMEOUT = 30 # JaCoCo 报告生成超时（秒）
DOWNLOAD_TIMEOUT = 60      # URL 下载超时（秒）
JAVA_VERSION_TIMEOUT = 5   # java -version 检查超时（秒）

# 路径（相对于工作区根目录）
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUIXBUGS_DIR = os.path.join(BASE_DIR, "QuixBugs")
DESC_JSON = os.path.join(BASE_DIR, "QuixBugs-Desc.json")
PROMPT_DIR = os.path.join(BASE_DIR, "PromptTemplates")
JAVA_PROGRAMS_DIR = os.path.join(QUIXBUGS_DIR, "java_programs")
CORRECT_JAVA_DIR = os.path.join(QUIXBUGS_DIR, "correct_java_programs")
JSON_TEST_DIR = os.path.join(QUIXBUGS_DIR, "json_testcases")
TEMP_DIR = os.path.join(BASE_DIR, "aid_reproduce", ".temp")

# 确保临时目录存在
os.makedirs(TEMP_DIR, exist_ok=True)
