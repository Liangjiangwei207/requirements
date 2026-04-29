"""
主控调度器 - 编排多 Agent 协作流程
"""
import os
from .agents.job_research import JobResearchAgent
from .agents.resume import ResumeAgent
from .agents.interview import InterviewAgent
from .core.llm_client import LLMClient
from .core.memory import MemoryManager
from .core.config import DATA_DIR, MEMORY_DIR, DEFAULT_PROFILE


class SmartAssistant:
    """
    个人全流程智能助手 - 主控调度器
    协调 JobResearchAgent / ResumeAgent / InterviewAgent 三个 Agent 协同工作
    """

    def __init__(self, data_dir: str = None, memory_dir: str = None,
                 api_key: str = None, base_url: str = None, model: str = None):
        data_dir = data_dir or DATA_DIR
        memory_dir = memory_dir or MEMORY_DIR

        # 初始化核心组件
        self.llm = LLMClient(api_key=api_key, base_url=base_url, model=model)
        self.memory = MemoryManager(memory_dir)

        # 初始化三个 Agent
        self.job_agent = JobResearchAgent(
            self.llm, self.memory, os.path.join(data_dir, "jobs")
        )
        self.resume_agent = ResumeAgent(
            self.llm, self.memory, os.path.join(data_dir, "resumes")
        )
        self.interview_agent = InterviewAgent(
            self.llm, self.memory, os.path.join(data_dir, "interviews")
        )

        print("🚀 Smart Assistant 已启动")
        print("   ├── JobResearchAgent（信息采集）")
        print("   ├── ResumeAgent（简历生成）")
        print("   └── InterviewAgent（面试准备）")

    # ===== 快捷指令 =====

    def profile_set(self, key: str, value):
        """设置个人信息"""
        self.memory.set_profile(key, value)
        print(f"   ✅ 已设置 {key} = {value}")

    def profile_show(self):
        """显示当前个人信息"""
        profile = self.memory.get_profile()
        if not profile:
            print("   ℹ 个人档案为空，使用 profile set <key> <value> 设置")
            return
        import json
        print(f"\n📋 当前个人档案：")
        print(json.dumps(profile, ensure_ascii=False, indent=2))

    def profile_init(self, name: str, major: str = None, university: str = None,
                     email: str = None, phone: str = None):
        """快速初始化个人档案"""
        data = {"name": name}
        if major:
            data["major"] = major
        if university:
            data["university"] = university
        if email:
            data["email"] = email
        if phone:
            data["phone"] = phone
        self.memory.update_profile(data)
        print(f"   ✅ 个人档案已初始化：{name}")

    # ===== 流水线模式 =====

    def pipeline(self, company: str, position: str) -> dict:
        """
        全流程流水线：岗位研究 → 简历生成 → 面试准备
        """
        print(f"\n{'='*60}")
        print(f"🔄 启动全流程流水线：{company} - {position}")
        print(f"{'='*60}")

        results = {}

        # Step 1: 岗位研究
        print("\n📍 Step 1/3: 岗位研究")
        research = self.job_agent.research(company, position)
        results["research"] = research

        # Step 2: 匹配分析
        print("\n📍 Step 2/3: 匹配分析")
        match = self.job_agent.compare_with_profile(company, position)
        results["match"] = match
        score = match.get("match_score", "N/A")
        print(f"   匹配度：{score}%")

        # Step 3: 生成定制简历
        print("\n📍 Step 3/3: 生成定制简历")
        resume = self.resume_agent.generate(company, position)
        results["resume"] = resume

        print(f"\n{'='*60}")
        print("✅ 全流程完成！")
        print(f"   岗位研究：{len(research.get('tech_requirements', []))} 项技术要求")
        print(f"   匹配度：{score}%")
        print(f"   简历：已生成")
        print(f"\n💡 下一步：使用 'interview prepare {company} {position}' 开始面试准备")
        print(f"{'='*60}")

        return results

    def status(self):
        """显示系统状态"""
        print(f"\n📊 Smart Assistant 状态")
        print(f"{'─'*40}")
        profile = self.memory.get_profile()
        print(f"   用户：{profile.get('name', '未设置')}")
        print(f"   专业：{profile.get('major', '未设置')}")
        print(f"   已研究岗位：{len(self.memory.list_job_researches())} 个")
        print(f"   简历记录：{len(self.memory.get_resume_history())} 条")
        print(f"   面试记录：{len(self.memory.get_interview_records())} 条")
        print(f"{'─'*40}")
