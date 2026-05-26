# CircuitEval

基于 LLM 的智能测试用例生成与电路仿真评测平台，支持多模型接入、知识库管理和向量检索。

## 最佳实践

想要使用 AI 大模型生成的测试用例更全面、更具体、更准确，应该将跟需求有关的相关文档（需求文档、设计文档、接口文档、过往具有参考价值的老用例、UI 设计图等）上传到知识库中，这样 AI 大模型通过学习生成的测试用例就会更符合实际需求。

## 功能特点

- 多模型支持（Deepseek、Qwen，易于扩展的模型接入架构）
- 知识库管理（文档导入与解析：Excel 测试用例、Word 需求文档、PDF、纯文本等）
- 向量检索（基于 Milvus 的高性能语义相似度搜索）
- 测试用例生成（AI 自动生成测试用例，含用例描述、测试步骤、预期结果等）
- 测试用例评审（AI 自动评审已有测试用例）
- 电路仿真分析（集成电路相关测试支持）

## 系统要求

- Python 3.12+
- Django 5.x
- Milvus 2.x（可选）
- MySQL

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/charlotte-12s/CircuitEval.git
cd CircuitEval
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的 API Key：

```plaintext
DEEPSEEK_API_KEY="your-deepseek-api-key-here"
```

### 4. 数据库迁移

```bash
python manage.py migrate
```

### 5. 启动项目

```bash
python manage.py runserver
```

访问 http://127.0.0.1:8000/

## 演示视频

- [测试用例生成](videos/测试用例生成.mp4)
- [测试用例评审](videos/测试用例评审.mp4)
- [知识库文档上传](videos/知识库文档上传.mp4)

## 项目结构

```
CircuitEval/
├── apps/
│   ├── agents/          # AI 代理模块（生成、分析、评审）
│   ├── core/            # 核心应用（视图、模型、表单）
│   ├── knowledge/       # 知识库模块（文档解析、向量化、检索）
│   ├── llm/             # 语言模型集成（Deepseek、Qwen）
│   └── simulation/      # 电路仿真模块
├── config/              # Django 项目配置
├── static/              # 静态资源（CSS、JS）
├── templates/           # HTML 模板
├── utils/               # 工具类
├── videos/              # 演示视频
├── manage.py            # Django 管理脚本
└── requirements.txt     # 项目依赖
```

## 致谢

- [DeepSeek](https://platform.deepseek.com/) - 大模型 API
- [LangChain](https://github.com/langchain-ai/langchain) - LLM 应用框架
- [Milvus](https://milvus.io/) - 向量数据库

## License

Apache License 2.0
