"""
信息采集 Agent - 自动抓取目标公司/岗位的 JD 和行业动态
"""
import json
import os
from ..core.llm_client import LLMClient
from ..core.memory import MemoryManager


class JobResearchAgent:
    """
    信息采集 Agent
    职责：搜索目标岗位 JD、分析岗位要求、提供匹配建议
    """

    def __init__(self, llm: LLMClient, memory: MemoryManager, data_dir: str):
        self.llm = llm
        self.memory = memory
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)

    def research(self, company: str, position: str) -> dict:
        """
        研究目标岗位
        :param company: 公司名称
        :param position: 岗位名称
        :return: 岗位分析结果
        """
        print(f"\n🔍 [{self.__class__.__name__}] 正在研究 {company} - {position} ...")

        # 1. 检查缓存
        cached = self.memory.get_job_research(company, position)
        if cached:
            print(f"   → 发现缓存数据（{cached.get('researched_at', '未知时间')}）")
            return cached

        # 2. 构建研究 prompt
        context = self.memory.get_context_for_agent("JobResearchAgent")

        system_prompt = """你是一位资深的技术招聘分析师。你的任务是：
1. 根据用户提供的公司和岗位名称，分析该岗位的典型 JD（职位描述）
2. 提取核心技术要求、工具栈、软技能
3. 分析该岗位的薪资范围和市场趋势
4. 给出求职者应该重点准备的方向

请以 JSON 格式输出，结构如下：
{
  "company": "公司名",
  "position": "岗位名",
  "jd_summary": "JD 概述（200字以内）",
  "tech_requirements": ["技术要求1", "技术要求2", ...],
  "tool_stack": ["工具1", "工具2", ...],
  "soft_skills": ["软技能1", "软技能2", ...],
  "salary_range": "预估薪资范围",
  "market_trend": "市场趋势分析",
  "prep_suggestions": ["建议1", "建议2", "建议3"],
  "difficulty": "入门/中级/高级"
}"""

        user_prompt = f"""请帮我分析以下岗位：
公司：{company}
岗位：{position}

当前用户档案：
{context}

请基于你的知识库，分析该岗位的典型要求和求职建议。"""

        result_raw = self.llm.structured_output(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_format={"type": "json_object"},
        )

        # 3. 解析结果
        try:
            # 提取 JSON 部分
            if "```json" in result_raw:
                result_raw = result_raw.split("```json")[1].split("```")[0]
            elif "```" in result_raw:
                result_raw = result_raw.split("```")[1].split("```")[0]

            result = json.loads(result_raw)
        except (json.JSONDecodeError, TypeError):
            print("   ⚠ LLM 返回的不是有效 JSON，使用原始文本")
            result = {
                "company": company,
                "position": position,
                "jd_summary": result_raw,
                "tech_requirements": [],
                "tool_stack": [],
                "soft_skills": [],
                "salary_range": "待确认",
                "market_trend": "待确认",
                "prep_suggestions": [],
                "difficulty": "待确认",
            }

        # 4. 缓存到记忆
        self.memory.save_job_research(company, position, result)

        # 5. 保存到文件
        self._save_to_file(company, position, result)

        # 6. 记录交互
        self.memory.log_interaction(
            "JobResearchAgent",
            f"研究了 {company} - {position}",
            result.get("jd_summary", "")[:100],
        )

        print(f"   ✅ 研究完成！发现 {len(result.get('tech_requirements', []))} 项技术要求")
        return result

    def compare_with_profile(self, company: str, position: str) -> dict:
        """
        将岗位要求与个人档案进行匹配分析
        :return: 匹配度分析结果
        """
        research = self.research(company, position)
        profile = self.memory.get_profile()

        system_prompt = """你是一位求职顾问。请对比岗位要求与求职者的个人档案，
给出匹配度分析和改进建议。

以 JSON 格式输出：
{
  "match_score": 75,
  "matched_skills": ["已匹配的技能"],
  "missing_skills": ["缺少的技能"],
  "strengths": ["个人优势"],
  "improvement_plan": [
    {"area": "改进领域", "action": "具体行动", "priority": "高/中/低"}
  ]
}"""

        user_prompt = f"""岗位要求：
{json.dumps(research, ensure_ascii=False, indent=2)}

求职者档案：
{json.dumps(profile, ensure_ascii=False, indent=2)}

请分析匹配度并给出改进建议。"""

        result_raw = self.llm.structured_output(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_format={"type": "json_object"},
        )

        try:
            if "```json" in result_raw:
                result_raw = result_raw.split("```json")[1].split("```")[0]
            elif "```" in result_raw:
                result_raw = result_raw.split("```")[1].split("```")[0]
            result = json.loads(result_raw)
        except (json.JSONDecodeError, TypeError):
            result = {"match_score": 0, "matched_skills": [], "missing_skills": [],
                      "strengths": [], "improvement_plan": []}

        self.memory.log_interaction(
            "JobResearchAgent",
            f"匹配分析 {company} - {position}",
            f"匹配度 {result.get('match_score', 'N/A')}%",
        )

        return result

    def _save_to_file(self, company: str, position: str, data: dict):
        """保存研究数据到文件"""
        filename = f"{company}_{position}".replace(" ", "_").replace("/", "_")
        filepath = os.path.join(self.data_dir, f"{filename}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
