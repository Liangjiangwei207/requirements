"""
共享记忆模块 - 跨 Agent 上下文传递的核心
"""
import os
import json
from datetime import datetime
from typing import Any, Optional


class MemoryManager:
    """跨会话共享记忆管理器"""

    def __init__(self, memory_dir: str):
        self.memory_dir = memory_dir
        os.makedirs(memory_dir, exist_ok=True)
        self._memory_file = os.path.join(memory_dir, "shared_memory.json")
        self._memory = self._load()

    def _load(self) -> dict:
        """加载持久化记忆"""
        if os.path.exists(self._memory_file):
            with open(self._memory_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {
            "profile": {},
            "job_research": {},
            "resume_history": [],
            "interview_records": [],
            "interactions": [],
        }

    def save(self):
        """持久化记忆到磁盘"""
        with open(self._memory_file, "w", encoding="utf-8") as f:
            json.dump(self._memory, f, ensure_ascii=False, indent=2)

    # ===== 个人信息管理 =====
    def set_profile(self, key: str, value: Any):
        """设置个人信息的某个字段"""
        self._memory["profile"][key] = value
        self.save()

    def get_profile(self, key: str = None) -> Any:
        """获取个人信息，不传 key 则返回全部"""
        if key:
            return self._memory["profile"].get(key)
        return self._memory["profile"]

    def update_profile(self, data: dict):
        """批量更新个人信息"""
        self._memory["profile"].update(data)
        self.save()

    # ===== 岗位研究 =====
    def save_job_research(self, company: str, position: str, data: dict):
        """保存岗位研究结果"""
        key = f"{company}_{position}"
        self._memory["job_research"][key] = {
            **data,
            "researched_at": datetime.now().isoformat(),
        }
        self.save()

    def get_job_research(self, company: str, position: str) -> Optional[dict]:
        """获取已有的岗位研究"""
        key = f"{company}_{position}"
        return self._memory["job_research"].get(key)

    def list_job_researches(self) -> list:
        """列出所有研究过的岗位"""
        return list(self._memory["job_research"].keys())

    # ===== 简历历史 =====
    def add_resume_record(self, record: dict):
        """记录简历生成历史"""
        record["created_at"] = datetime.now().isoformat()
        self._memory["resume_history"].append(record)
        self.save()

    def get_resume_history(self) -> list:
        """获取简历生成历史"""
        return self._memory["resume_history"]

    # ===== 面试记录 =====
    def add_interview_record(self, record: dict):
        """记录面试准备历史"""
        record["created_at"] = datetime.now().isoformat()
        self._memory["interview_records"].append(record)
        self.save()

    def get_interview_records(self) -> list:
        """获取面试记录"""
        return self._memory["interview_records"]

    # ===== 交互日志 =====
    def log_interaction(self, agent: str, action: str, result: str = ""):
        """记录 Agent 交互日志"""
        self._memory["interactions"].append({
            "timestamp": datetime.now().isoformat(),
            "agent": agent,
            "action": action,
            "result_summary": result[:200] if result else "",
        })
        # 只保留最近 100 条
        self._memory["interactions"] = self._memory["interactions"][-100:]
        self.save()

    def get_context_for_agent(self, agent_name: str) -> str:
        """为指定 Agent 生成上下文摘要，供 LLM 使用"""
        profile = self._memory.get("profile", {})
        recent = self._memory.get("interactions", [])[-10:]

        context_parts = [
            f"## 当前用户档案\n{json.dumps(profile, ensure_ascii=False, indent=2)}",
        ]

        if recent:
            context_parts.append("\n## 最近交互记录")
            for item in recent:
                context_parts.append(
                    f"- [{item['timestamp']}] {item['agent']}: {item['action']}"
                )

        return "\n".join(context_parts)
