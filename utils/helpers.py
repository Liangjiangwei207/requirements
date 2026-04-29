"""
工具函数
"""
import json
import os
from datetime import datetime


def load_json(filepath: str) -> dict:
    """加载 JSON 文件"""
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(filepath: str, data: dict):
    """保存 JSON 文件"""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def timestamp() -> str:
    """获取当前时间戳字符串"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def print_banner():
    """打印启动 Banner"""
    banner = """
╔══════════════════════════════════════════════╗
║     Smart Assistant v1.0                      ║
║     个人全流程智能助手系统                      ║
║     ─────────────────────                     ║
║     🔍 信息采集  📄 简历生成  🎯 面试准备      ║
╚══════════════════════════════════════════════╝
"""
    print(banner)
