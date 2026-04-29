"""
面试准备 Agent - 多轮模拟问答 + 自动评分
"""
import json
import os
from datetime import datetime
from ..core.llm_client import LLMClient
from ..core.memory import MemoryManager


class InterviewAgent:
    """
    面试准备 Agent
    职责：根据岗位要求生成面试题、模拟问答、评分并给出改进建议
    核心特性：长链推理（CoT）生成高质量问答
    """

    def __init__(self, llm: LLMClient, memory: MemoryManager, data_dir: str):
        self.llm = llm
        self.memory = memory
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self._current_session = {}

    def prepare(self, company: str, position: str,
                question_type: str = "mixed", count: int = 5) -> dict:
        """
        生成面试题库
        :param company: 公司名
        :param position: 岗位名
        :param question_type: technical / behavioral / mixed
        :param count: 题目数量
        :return: 面试题库
        """
        print(f"\n🎯 [{self.__class__.__name__}] 正在准备面试题（{company} - {position}）...")

        # 获取岗位研究
        research = self.memory.get_job_research(company, position)
        if not research:
            from .job_research import JobResearchAgent
            job_agent = JobResearchAgent(self.llm, self.memory,
                                        os.path.join(self.data_dir, "..", "jobs"))
            research = job_agent.research(company, position)

        profile = self.memory.get_profile()

        system_prompt = """你是一位资深技术面试官。请根据岗位要求生成面试题。

**重要：请使用长链推理（Chain-of-Thought），步骤如下：**
1. 分析岗位的核心技术要求
2. 确定考察维度（基础知识、工程实践、系统设计、软技能等）
3. 根据难度梯度设计题目（基础→中等→进阶）
4. 为每道题编写参考答案和评分标准

以 JSON 格式输出：
{
  "metadata": {"company": "", "position": "", "total": 0, "difficulty": ""},
  "questions": [
    {
      "id": 1,
      "category": "类别（如：数据结构/算法/系统设计/行为面试）",
      "difficulty": "基础/中等/进阶",
      "question": "面试题目",
      "follow_ups": ["追问1", "追问2"],
      "reference_answer": "参考答案（详细，包含 CoT 推理过程）",
      "key_points": ["关键考察点1", "关键考察点2"],
      "score_criteria": "评分标准",
      "common_mistakes": ["常见错误1", "常见错误2"]
    }
  ]
}"""

        type_desc = {
            "technical": "纯技术题（编程、算法、系统设计）",
            "behavioral": "行为面试题（STAR 法则、团队协作、项目经验）",
            "mixed": "技术 + 行为混合",
        }

        user_prompt = f"""请为以下岗位生成 {count} 道面试题：

公司：{company}
岗位：{position}
题目类型：{type_desc.get(question_type, 'mixed')}

岗位技术要求：
{json.dumps(research.get('tech_requirements', []), ensure_ascii=False)}

求职者技能背景：
{json.dumps(profile.get('skills', []), ensure_ascii=False)}

请按难度梯度出题，并给出详细的参考答案。"""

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
            questions_data = json.loads(result_raw)
        except (json.JSONDecodeError, TypeError):
            print("   ⚠ JSON 解析失败")
            questions_data = {"metadata": {"company": company, "position": position},
                              "questions": []}

        # 保存并启动会话
        self._current_session = {
            "company": company,
            "position": position,
            "started_at": datetime.now().isoformat(),
            "questions": questions_data,
            "answers": [],
            "current_q_index": 0,
        }

        total = len(questions_data.get("questions", []))
        print(f"   ✅ 已生成 {total} 道面试题")
        print(f"   💡 输入 'simulate' 开始模拟面试，或用 'ask <编号>' 查看具体题目")

        return questions_data

    def simulate_answer(self, user_answer: str) -> dict:
        """
        评估用户的面试回答
        :param user_answer: 用户的回答
        :return: 评估结果
        """
        if not self._current_session.get("questions"):
            return {"error": "请先使用 prepare 命令生成面试题"}

        questions = self._current_session["questions"].get("questions", [])
        q_index = self._current_session["current_q_index"]

        if q_index >= len(questions):
            return {"error": "所有题目已完成", "total_score": self._calc_total_score()}

        current_q = questions[q_index]

        system_prompt = """你是一位严格但公正的面试评分官。请评估候选人的回答。

评估维度：
1. 技术准确性（0-25分）
2. 表达清晰度（0-25分）
3. 深度与广度（0-25分）
4. 实际经验结合（0-25分）

请使用长链推理：
1. 回顾标准答案的关键考察点
2. 逐项对比候选人的回答
3. 识别亮点和不足
4. 给出具体改进建议

以 JSON 格式输出：
{
  "question_id": 题目ID,
  "scores": {
    "technical_accuracy": 0,
    "clarity": 0,
    "depth": 0,
    "experience_integration": 0,
    "total": 0
  },
  "strengths": ["亮点1", "亮点2"],
  "weaknesses": ["不足1", "不足2"],
  "missing_points": ["遗漏的关键点"],
  "improved_answer": "改进后的参考答案",
  "follow_up_suggestion": "追问建议",
  "overall_comment": "总体评价"
}"""

        user_prompt = f"""面试题：{current_q.get('question', '')}

关键考察点：
{json.dumps(current_q.get('key_points', []), ensure_ascii=False)}

参考答案要点：
{current_q.get('reference_answer', '')[:500]}

候选人的回答：
{user_answer}

请评估。"""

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
            evaluation = json.loads(result_raw)
        except (json.JSONDecodeError, TypeError):
            evaluation = {"overall_comment": result_raw, "scores": {"total": 0}}

        # 记录
        self._current_session["answers"].append({
            "question_id": current_q.get("id"),
            "question": current_q.get("question", ""),
            "user_answer": user_answer,
            "evaluation": evaluation,
        })
        self._current_session["current_q_index"] = q_index + 1

        total_score = evaluation.get("scores", {}).get("total", 0)
        print(f"   📊 第 {q_index + 1} 题评分：{total_score}/100")

        # 检查是否全部完成
        if self._current_session["current_q_index"] >= len(questions):
            self._finalize_session()

        return evaluation

    def get_current_question(self) -> dict:
        """获取当前面试题"""
        if not self._current_session.get("questions"):
            return {"error": "请先使用 prepare 命令生成面试题"}

        questions = self._current_session["questions"].get("questions", [])
        idx = self._current_session["current_q_index"]

        if idx >= len(questions):
            return {"message": "所有题目已完成", "summary": self._generate_summary()}

        q = questions[idx]
        return {
            "index": idx + 1,
            "total": len(questions),
            "category": q.get("category", ""),
            "difficulty": q.get("difficulty", ""),
            "question": q.get("question", ""),
            "hints": q.get("key_points", []),
        }

    def _calc_total_score(self) -> dict:
        """计算总分"""
        answers = self._current_session.get("answers", [])
        if not answers:
            return {"total": 0, "count": 0, "average": 0}

        scores = [a.get("evaluation", {}).get("scores", {}).get("total", 0) for a in answers]
        return {
            "total": sum(scores),
            "count": len(scores),
            "average": round(sum(scores) / len(scores), 1),
            "per_question": scores,
        }

    def _generate_summary(self) -> dict:
        """生成面试总结报告"""
        score_info = self._calc_total_score()
        answers = self._current_session.get("answers", [])

        all_strengths = []
        all_weaknesses = []
        for a in answers:
            ev = a.get("evaluation", {})
            all_strengths.extend(ev.get("strengths", []))
            all_weaknesses.extend(ev.get("weaknesses", []))

        return {
            "company": self._current_session.get("company"),
            "position": self._current_session.get("position"),
            "score": score_info,
            "top_strengths": all_strengths[:5],
            "top_weaknesses": all_weaknesses[:5],
            "recommendation": "建议继续加强薄弱环节后重新练习" if score_info.get("average", 0) < 70 else "表现不错，可以准备下一轮",
        }

    def _finalize_session(self):
        """结束面试会话，保存记录"""
        summary = self._generate_summary()

        # 保存到文件
        filename = f"interview_{self._current_session.get('company', 'general')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        filepath = os.path.join(self.data_dir, f"{filename}.json")

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self._current_session, f, ensure_ascii=False, indent=2)

        # 记录到记忆
        self.memory.add_interview_record({
            "company": self._current_session.get("company"),
            "position": self._current_session.get("position"),
            "score": summary.get("score"),
            "recommendation": summary.get("recommendation"),
        })

        self.memory.log_interaction(
            "InterviewAgent",
            f"完成面试模拟 {self._current_session.get('company', '')}",
            f"平均分 {summary.get('score', {}).get('average', 'N/A')}",
        )

        print(f"\n   🎉 面试模拟完成！")
        print(f"   📊 平均分：{summary.get('score', {}).get('average', 'N/A')}/100")
        print(f"   💡 {summary.get('recommendation', '')}")
        print(f"   📁 详细记录：{filepath}")
