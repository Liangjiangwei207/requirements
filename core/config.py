"""
配置文件 - 所有 Agent 共享的配置项
"""

# ===== API 配置 =====
# 支持的 LLM 提供商: openai, zhipu, deepseek
LLM_PROVIDER = "openai"  # 默认使用 OpenAI 兼容接口

# OpenAI 兼容配置（DeepSeek / 智谱 / 本地 Ollama 等均可使用）
OPENAI_API_KEY = ""        # 填入你的 API Key
OPENAI_BASE_URL = ""       # 如 https://api.deepseek.com/v1
OPENAI_MODEL = "gpt-4o-mini"

# ===== 路径配置 =====
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MEMORY_DIR = os.path.join(BASE_DIR, "memory")

# ===== 求职者信息模板 =====
DEFAULT_PROFILE = {
    "name": "",
    "phone": "",
    "email": "",
    "education": "本科",
    "major": "计算机科学与技术",
    "university": "",
    "graduation_year": "2026",
    "skills": [],
    "experience": [],
    "projects": [],
    "certifications": [],
    "target_companies": [],
    "target_positions": [],
}
