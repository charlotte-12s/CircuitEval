<div align="center">

# CircuitEval

### LLM 驱动的智能测试用例生成与电路仿真评测平台

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Milvus](https://img.shields.io/badge/Milvus-2.x-00A1EA?logo=milvus&logoColor=white)](https://milvus.io/)
[![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek-4D6BFE?logo=deepseek&logoColor=white)](https://platform.deepseek.com/)

**多模型接入 | 知识库管理 | 向量检索 | AI 用例生成 | 电路仿真**

[快速开始](#-快速开始) · [功能特点](#-功能特点) · [工作原理](#-工作原理) · [演示视频](#-演示视频) · [项目结构](#-项目结构) · [致谢](#-致谢)

</div>

---

## ✨ 功能特点

| | 功能 | 说明 |
|:---:|:---|:---|
| 🤖 | **多模型支持** | 接入 DeepSeek、Qwen 等大模型，架构易扩展，快速接入新模型 |
| 📚 | **知识库管理** | 文档导入与解析：Excel 测试用例、Word 需求文档、PDF、纯文本等 |
| 🔍 | **向量检索** | 基于 Milvus 的高性能语义相似度搜索，精准匹配相关知识片段 |
| 📝 | **测试用例生成** | AI 自动生成测试用例，含用例描述、测试步骤、预期结果等 |
| 🛡️ | **测试用例评审** | AI 自动评审已有测试用例，发现遗漏与不足 |
| ⚡ | **电路仿真分析** | 集成电路相关测试支持，面向硬件验证场景 |

---

## 🧠 工作原理

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          CircuitEval 架构                               │
│                                                                         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐              │
│  │   📄 文档输入  │    │  📚 知识库    │    │  🔍 向量检索  │              │
│  │              │    │              │    │              │              │
│  │ · Excel 用例 │───▶│ 文档解析     │───▶│ Milvus 语义  │              │
│  │ · Word 需求  │    │ 分块切分     │    │ 相似度搜索    │              │
│  │ · PDF 文档   │    │ 向量化存储   │    │ 上下文召回    │              │
│  │ · 纯文本     │    │              │    │              │              │
│  └──────────────┘    └──────────────┘    └──────┬───────┘              │
│                                                  │                      │
│                                                  ▼                      │
│                                          ┌──────────────┐              │
│                                          │   🤖 LLM     │              │
│                                          │              │              │
│                                          │  DeepSeek    │              │
│                                          │  Qwen        │              │
│                                          │  可扩展...   │              │
│                                          └──────┬───────┘              │
│                                                  │                      │
│                          ┌───────────────────────┼───────────────┐      │
│                          ▼                       ▼               ▼      │
│                  ┌──────────────┐    ┌──────────────┐   ┌────────────┐ │
│                  │ 📝 用例生成   │    │ 🛡️ 用例评审   │   │ ⚡ 电路仿真 │ │
│                  │              │    │              │   │            │ │
│                  │ · 用例描述   │    │ · 完整性检查 │   │ · IC 测试  │ │
│                  │ · 测试步骤   │    │ · 准确性评估 │   │ · 仿真分析 │ │
│                  │ · 预期结果   │    │ · 改进建议   │   │            │ │
│                  └──────────────┘    └──────────────┘   └────────────┘ │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

**核心流程：** 将需求文档、设计文档等上传至知识库，系统自动解析并构建向量索引。当发起用例生成或评审时，系统通过语义检索召回最相关的知识片段作为上下文，送入 LLM 生成高质量、贴合需求的测试用例。

---

## 🚀 快速开始

### 系统要求

- Python 3.12+
- Django 5.x
- Milvus 2.x（可选）
- MySQL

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

访问 http://127.0.0.1:8000/ 即可使用。

---

## 🎬 演示视频

> 下方视频展示了 CircuitEval 的核心功能，建议全屏观看以获得最佳体验。

| 测试用例生成 | 测试用例评审 | 知识库文档上传 |
|:---:|:---:|:---:|
| [![测试用例生成](https://img.shields.io/badge/▶_播放-测试用例生成-FF6B6B?style=for-the-badge)](videos/测试用例生成.mp4) | [![测试用例评审](https://img.shields.io/badge/▶_播放-测试用例评审-4ECDC4?style=for-the-badge)](videos/测试用例评审.mp4) | [![知识库文档上传](https://img.shields.io/badge/▶_播放-知识库文档上传-45B7D1?style=for-the-badge)](videos/知识库文档上传.mp4) |

---

<details>
<summary><strong>💡 最佳实践</strong></summary>

想要使用 AI 大模型生成的测试用例更全面、更具体、更准确，应该将跟需求有关的相关文档上传到知识库中，这样 AI 大模型通过学习生成的测试用例就会更符合实际需求。

推荐的文档类型：

- **需求文档** — 明确测试目标与验收标准
- **设计文档** — 理解系统架构与接口定义
- **接口文档** — 覆盖 API 参数与边界条件
- **过往具有参考价值的老用例** — 延续测试风格与用例规范
- **UI 设计图** — 补充交互与视觉相关的测试场景

</details>

<details>
<summary><strong>📁 项目结构</strong></summary>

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

</details>

---

## 🙏 致谢

- [DeepSeek](https://platform.deepseek.com/) — 大模型 API
- [LangChain](https://github.com/langchain-ai/langchain) — LLM 应用框架
- [Milvus](https://milvus.io/) — 向量数据库

---

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=charlotte-12s/CircuitEval&type=Date)](https://star-history.com/#charlotte-12s/CircuitEval&Date)

---

<div align="center">

**如果这个项目对你有帮助，请给个 Star ⭐ 支持一下！**

[![Star](https://img.shields.io/badge/⭐_Star-FFD700?style=for-the-badge)](https://github.com/charlotte-12s/CircuitEval)
[![Bug](https://img.shields.io/badge/🐛_Report_Bug-FF6B6B?style=for-the-badge)](https://github.com/charlotte-12s/CircuitEval/issues)
[![Feature](https://img.shields.io/badge/💡_Request_Feature-4ECDC4?style=for-the-badge)](https://github.com/charlotte-12s/CircuitEval/issues)

</div>
