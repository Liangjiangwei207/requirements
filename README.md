# Smart Assistant - 个人全流程智能助手系统

基于多 Agent 协作架构，服务于应届生求职全流程。

## 🏗️ 架构

```
Smart Assistant（主控调度器）
├── JobResearchAgent    🔍 信息采集（岗位研究、JD 分析、匹配度评估）
├── ResumeAgent         📄 简历生成（岗位定制化简历、Markdown 导出）
├── InterviewAgent      🎯 面试准备（CoT 出题、模拟问答、自动评分）
├── MemoryManager       🧠 共享记忆（跨 Agent 上下文传递）
└── LLMClient           🤖 统一 LLM 接口（OpenAI 兼容）
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install openai
```

### 2. 配置 API Key

编辑 `smart_assistant/core/config.py`：

```python
OPENAI_API_KEY = "your-api-key-here"
OPENAI_BASE_URL = "https://api.deepseek.com/v1"  # 或其他兼容接口
OPENAI_MODEL = "deepseek-chat"
```

或通过环境变量：

```bash
set OPENAI_API_KEY=your-api-key-here
set OPENAI_BASE_URL=https://api.deepseek.com/v1
```

### 3. 运行

```bash
cd smart-assistant
python -m cli -i
```

## 📖 使用示例

### 全流程流水线

```
> pipeline 字节跳动 后端开发
```

自动执行：岗位研究 → 匹配分析 → 生成定制简历

### 单步操作

```
# 设置个人信息
> profile init 张三 计算机科学与技术 XX大学

# 研究岗位
> research 腾讯 Java开发

# 生成简历
> resume 腾讯 Java开发

# 准备面试
> interview prepare 腾讯 Java开发 5

# 模拟面试
> interview answer （输入你的回答）

# 查看状态
> status
```

## 📁 项目结构

```
smart-assistant/
├── cli.py              # CLI 入口
├── controller.py       # 主控调度器
├── core/
│   ├── config.py       # 配置文件
│   ├── llm_client.py   # LLM 客户端
│   └── memory.py       # 共享记忆模块
├── agents/
│   ├── job_research.py # 信息采集 Agent
│   ├── resume.py       # 简历生成 Agent
│   └── interview.py    # 面试准备 Agent
├── utils/
│   └── helpers.py      # 工具函数
├── memory/             # 持久化记忆存储
└── data/
    ├── jobs/           # 岗位研究数据
    ├── resumes/        # 生成的简历
    └── interviews/     # 面试记录
```

## 🔑 核心特性

1. **多 Agent 协作**：三个专职 Agent 通过共享记忆协同工作
2. **长链推理（CoT）**：面试出题和评分使用 Chain-of-Thought 确保深度
3. **跨会话记忆**：记忆持久化，重启后保留上下文
4. **岗位定制化**：简历根据目标岗位 JD 自动调整
5. **OpenAI 兼容**：支持 DeepSeek / 智谱 / Ollama 等多种 LLM

## 📄 License

MIT
