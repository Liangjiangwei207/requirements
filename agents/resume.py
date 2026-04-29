"""
简历生成 Agent - 根据岗位要求生成定制化简历
"""
import json
import os
from datetime import datetime
from ..core.llm_client import LLMClient
from ..core.memory import MemoryManager


class ResumeAgent:
    """
    简历生成 Agent
    职责：根据个人档案 + 岗位要求，生成定制化简历
    """

    def __init__(self, llm: LLMClient, memory: MemoryManager, data_dir: str):
        self.llm = llm
        self.memory = memory
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)

    def generate(self, company: str = None, position: str = None,
                 format: str = "markdown") -> dict:
        """
        生成定制化简历
        :param company: 目标公司（可选，用于定制化）
        :param position: 目标岗位（可选，用于定制化）
        :param format: 输出格式 markdown / json
        :return: 简历内容
        """
        print(f"\n📄 [{self.__class__.__name__}] 正在生成简历 ...")

        profile = self.memory.get_profile()

        if not profile.get("name"):
            print("   ⚠ 个人档案为空，请先设置个人信息")
            return {"error": "请先使用 profile 命令设置个人信息"}

        # 如果指定了公司和岗位，先获取岗位分析
        job_context = ""
        if company and position:
            research = self.memory.get_job_research(company, position)
            if not research:
                print(f"   → 未找到 {company}-{position} 的岗位研究，先进行研究...")
                from .job_research import JobResearchAgent
                job_agent = JobResearchAgent(self.llm, self.memory,
                                            os.path.join(self.data_dir, "..", "jobs"))
                research = job_agent.research(company, position)
            job_context = f"\n\n目标岗位分析：\n{json.dumps(research, ensure_ascii=False, indent=2)}"

        system_prompt = """你是一位专业的简历撰写顾问。请根据求职者的个人信息和目标岗位要求，
生成一份专业、简洁、有针对性的简历。

简历要求：
1. 结构清晰：基本信息 → 教育背景 → 专业技能 → 项目经历 → 实习经历 → 荣誉证书
2. 内容量化：用数据说话，如"提升了 80%"、"处理了 10万+ 请求"
3. 针对性：根据目标岗位调整技能和经历的顺序
4. 简洁专业：不使用花哨的形容词，注重事实描述
5. 中文输出

以 JSON 格式输出：
{
  "title": "简历标题",
  "sections": {
    "basic_info": {"name": "", "phone": "", "email": "", "github": "", "blog": ""},
    "education": [{"school": "", "major": "", "degree": "", "time": "", "gpa": "", "courses": []}],
    "skills": [{"category": "", "items": []}],
    "projects": [
      {"name": "", "role": "", "time": "", "tech": [], "description": "", "highlights": []}
    ],
    "experience": [
      {"company": "", "position": "", "time": "", "description": "", "achievements": []}
    ],
    "certifications": [{"name": "", "time": "", "level": ""}],
    "self_evaluation": "自我评价（100字以内）"
  },
  "tailored_tips": ["定制化建议1", "建议2"]
}"""

        user_prompt = f"""求职者信息：
{json.dumps(profile, ensure_ascii=False, indent=2)}
{job_context}

请生成一份专业简历。如果提供了目标岗位，请针对性优化。"""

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
            resume_data = json.loads(result_raw)
        except (json.JSONDecodeError, TypeError):
            print("   ⚠ JSON 解析失败，使用原始内容")
            resume_data = {"raw_content": result_raw}

        # 保存结果
        filename = f"resume_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if company and position:
            filename += f"_{company}_{position}"

        self._save_markdown(filename, resume_data, company, position)
        self._save_json(filename, resume_data)

        # 记录
        self.memory.add_resume_record({
            "filename": filename,
            "company": company,
            "position": position,
            "sections": list(resume_data.get("sections", {}).keys()),
        })

        self.memory.log_interaction(
            "ResumeAgent",
            f"生成简历 {filename}",
            f"面向 {company or '通用'} - {position or '不限定'}",
        )

        print(f"   ✅ 简历已生成！文件：{filename}")
        return resume_data

    def improve(self, section: str, feedback: str) -> dict:
        """
        根据反馈改进简历的某个部分
        :param section: 要改进的部分（education/skills/projects/experience 等）
        :param feedback: 用户的改进意见
        :return: 改进后的内容
        """
        profile = self.memory.get_profile()

        system_prompt = f"""你是简历优化专家。请根据用户反馈，改进简历的「{section}」部分。
要求更加专业、量化、有说服力。以 JSON 格式返回改进后的内容。"""

        user_prompt = f"""当前简历 {section} 部分：
{json.dumps(profile.get(section, []), ensure_ascii=False, indent=2)}

用户反馈：{feedback}

请改进这部分内容。"""

        result_raw = self.llm.structured_output(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_format={"type": "json_object"},
        )

        try:
            if "```json" in result_raw:
                result_raw = result_raw.split("```json")[1].split("```")[0]
            improved = json.loads(result_raw)
        except (json.JSONDecodeError, TypeError):
            improved = {"improved_content": result_raw}

        self.memory.log_interaction("ResumeAgent", f"改进 {section} 部分", feedback[:100])
        print(f"   ✅ {section} 部分已改进")
        return improved

    def _save_markdown(self, filename: str, data: dict,
                       company: str = None, position: str = None):
        """保存为 Markdown 格式"""
        sections = data.get("sections", {})
        md_lines = [
            f"# {data.get('title', '个人简历')}",
            "",
        ]

        if company:
            md_lines.append(f"> 🎯 目标岗位：{company} - {position or '不限'}")
            md_lines.append("")

        # 基本信息
        basic = sections.get("basic_info", {})
        if basic:
            md_lines.append("## 👤 基本信息")
            for k, v in basic.items():
                if v:
                    label_map = {
                        "name": "姓名", "phone": "电话", "email": "邮箱",
                        "github": "GitHub", "blog": "个人博客"
                    }
                    md_lines.append(f"- **{label_map.get(k, k)}**：{v}")
            md_lines.append("")

        # 教育背景
        for edu in sections.get("education", []):
            md_lines.append("## 🎓 教育背景")
            md_lines.append(f"**{edu.get('school', '')}** | {edu.get('major', '')} | {edu.get('degree', '')}")
            md_lines.append(f"⏰ {edu.get('time', '')}")
            if edu.get("gpa"):
                md_lines.append(f"📊 GPA：{edu['gpa']}")
            if edu.get("courses"):
                md_lines.append(f"📖 主修课程：{'、'.join(edu['courses'][:6])}")
            md_lines.append("")

        # 专业技能
        for skill_group in sections.get("skills", []):
            md_lines.append("## 💻 专业技能")
            md_lines.append(f"**{skill_group.get('category', '')}**：{'、'.join(skill_group.get('items', []))}")
            md_lines.append("")

        # 项目经历
        projects = sections.get("projects", [])
        if projects:
            md_lines.append("## 🚀 项目经历")
            for proj in projects:
                md_lines.append(f"### {proj.get('name', '')}")
                md_lines.append(f"**{proj.get('role', '')}** | ⏰ {proj.get('time', '')}")
                if proj.get("tech"):
                    md_lines.append(f"🔧 技术栈：{'、'.join(proj['tech'])}")
                md_lines.append(f"{proj.get('description', '')}")
                for hl in proj.get("highlights", []):
                    md_lines.append(f"  - ✅ {hl}")
                md_lines.append("")

        # 实习经历
        exps = sections.get("experience", [])
        if exps:
            md_lines.append("## 💼 实习/工作经历")
            for exp in exps:
                md_lines.append(f"### {exp.get('company', '')} - {exp.get('position', '')}")
                md_lines.append(f"⏰ {exp.get('time', '')}")
                md_lines.append(f"{exp.get('description', '')}")
                for ach in exp.get("achievements", []):
                    md_lines.append(f"  - 🏆 {ach}")
                md_lines.append("")

        # 荣誉证书
        certs = sections.get("certifications", [])
        if certs:
            md_lines.append("## 🏅 荣誉证书")
            for cert in certs:
                md_lines.append(f"- {cert.get('name', '')}（{cert.get('time', '')} {cert.get('level', '')}）")
            md_lines.append("")

        # 自我评价
        evaluation = sections.get("self_evaluation", "")
        if evaluation:
            md_lines.append("## 📝 自我评价")
            md_lines.append(evaluation)
            md_lines.append("")

        # 定制化建议
        tips = data.get("tailored_tips", [])
        if tips:
            md_lines.append("---")
            md_lines.append("### 💡 简历定制化建议")
            for tip in tips:
                md_lines.append(f"- {tip}")

        filepath = os.path.join(self.data_dir, f"{filename}.md")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines))

    def _save_json(self, filename: str, data: dict):
        """保存原始 JSON 数据"""
        filepath = os.path.join(self.data_dir, f"{filename}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
