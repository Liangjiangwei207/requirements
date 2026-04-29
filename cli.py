"""
CLI 入口 - 命令行交互界面
"""
import sys
import argparse
from .controller import SmartAssistant


def interactive_mode(assistant: SmartAssistant):
    """交互式命令行模式"""
    print("\n" + "=" * 50)
    print("  Smart Assistant - 个人全流程智能助手")
    print("  输入 'help' 查看可用命令")
    print("=" * 50)

    while True:
        try:
            user_input = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见！")
            break

        if not user_input:
            continue

        parts = user_input.split(maxsplit=2)
        cmd = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []

        # ===== 帮助 =====
        if cmd in ("help", "h", "?"):
            print("""
可用命令：

  【个人档案】
    profile init <姓名> [专业] [学校] [邮箱] [手机]
    profile set <字段> <值>          设置单个字段
    profile show                     显示当前档案

  【岗位研究】
    research <公司> <岗位>           研究目标岗位
    match <公司> <岗位>              匹配度分析

  【简历生成】
    resume [公司] [岗位]             生成简历（可指定目标岗位）
    improve <部分> <反馈>            改进简历某部分

  【面试准备】
    interview prepare <公司> <岗位> [数量]  生成面试题
    interview current                查看当前题目
    interview answer <你的回答>      提交回答并获取评分
    interview summary                查看面试总结

  【流水线】
    pipeline <公司> <岗位>           全流程：研究→简历→面试题

  【系统】
    status                          查看系统状态
    exit / quit                     退出
""")

        # ===== 个人档案 =====
        elif cmd == "profile":
            if not args:
                assistant.profile_show()
            elif args[0] == "init":
                assistant.profile_init(*args[1:])
            elif args[0] == "set" and len(args) >= 3:
                assistant.profile_set(args[1], " ".join(args[2:]))
            elif args[0] == "show":
                assistant.profile_show()
            else:
                print("   ❌ 用法：profile init/set/show")

        # ===== 岗位研究 =====
        elif cmd == "research":
            if len(args) >= 2:
                result = assistant.job_agent.research(args[0], args[1])
                import json
                print(f"\n📋 岗位分析结果：")
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print("   ❌ 用法：research <公司> <岗位>")

        elif cmd == "match":
            if len(args) >= 2:
                result = assistant.job_agent.compare_with_profile(args[0], args[1])
                import json
                print(f"\n🎯 匹配分析结果：")
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print("   ❌ 用法：match <公司> <岗位>")

        # ===== 简历 =====
        elif cmd == "resume":
            company = args[0] if len(args) >= 1 else None
            position = args[1] if len(args) >= 2 else None
            result = assistant.resume_agent.generate(company, position)
            import json
            print(f"\n📄 简历已生成")
            print(f"   保存位置：data/resumes/")

        elif cmd == "improve":
            if len(args) >= 2:
                section = args[0]
                feedback = " ".join(args[1:])
                result = assistant.resume_agent.improve(section, feedback)
                import json
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print("   ❌ 用法：improve <部分> <反馈>")

        # ===== 面试 =====
        elif cmd == "interview":
            if not args:
                print("   ❌ 用法：interview prepare/current/answer/summary")
            elif args[0] == "prepare" and len(args) >= 3:
                count = int(args[3]) if len(args) >= 4 else 5
                result = assistant.interview_agent.prepare(args[1], args[2], count=count)
                q = assistant.interview_agent.get_current_question()
                if "error" not in q:
                    print(f"\n📝 第 {q['index']}/{q['total']} 题 [{q['difficulty']}]")
                    print(f"   {q['question']}")
            elif args[0] == "current":
                q = assistant.interview_agent.get_current_question()
                if "error" in q:
                    print(f"   ❌ {q['error']}")
                elif "message" in q:
                    print(f"   ℹ {q['message']}")
                else:
                    print(f"\n📝 第 {q['index']}/{q['total']} 题 [{q['category']}] [{q['difficulty']}]")
                    print(f"   {q['question']}")
                    if q.get("hints"):
                        print(f"   💡 提示：{'、'.join(q['hints'])}")
            elif args[0] == "answer":
                answer = " ".join(args[1:])
                if not answer:
                    print("   ❌ 请输入你的回答")
                else:
                    result = assistant.interview_agent.simulate_answer(answer)
                    import json
                    print(f"\n📊 评估结果：")
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                    # 自动显示下一题
                    next_q = assistant.interview_agent.get_current_question()
                    if "error" not in next_q and "message" not in next_q:
                        print(f"\n📝 下一题（第 {next_q['index']}/{next_q['total']} 题）：")
                        print(f"   {next_q['question']}")
            elif args[0] == "summary":
                summary = assistant.interview_agent._generate_summary()
                import json
                print(json.dumps(summary, ensure_ascii=False, indent=2))
            else:
                print("   ❌ 用法：interview prepare/current/answer/summary")

        # ===== 流水线 =====
        elif cmd == "pipeline":
            if len(args) >= 2:
                assistant.pipeline(args[0], args[1])
            else:
                print("   ❌ 用法：pipeline <公司> <岗位>")

        # ===== 系统 =====
        elif cmd == "status":
            assistant.status()
        elif cmd in ("exit", "quit", "q"):
            print("\n👋 再见！")
            break
        else:
            print(f"   ❓ 未知命令：{cmd}，输入 'help' 查看帮助")


def main():
    parser = argparse.ArgumentParser(
        description="Smart Assistant - 个人全流程智能助手"
    )
    parser.add_argument("--api-key", help="LLM API Key", default=None)
    parser.add_argument("--base-url", help="LLM API Base URL", default=None)
    parser.add_argument("--model", help="LLM 模型名称", default=None)
    parser.add_argument("--interactive", "-i", action="store_true", help="交互模式")

    args = parser.parse_args()

    assistant = SmartAssistant(
        api_key=args.api_key,
        base_url=args.base_url,
        model=args.model,
    )

    if args.interactive or len(sys.argv) == 1:
        interactive_mode(assistant)


if __name__ == "__main__":
    main()
