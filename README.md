# 基于 GraphRAG 的中医药跨文献知识图谱与可解释问答系统

## 项目简介

本项目为毕业设计，面向《本草纲目》《伤寒杂病论》及现代中医药研究文本，构建基于 GraphRAG 的跨文献知识图谱与智能问答系统。项目围绕文本切分、实体关系抽取、知识图谱构建、图谱可视化以及问答交互展开，重点体现中医药垂直领域的知识组织与跨文献关联发现能力。

## 项目亮点

- 基于 GraphRAG 构建多文献知识图谱，支持全局检索与局部检索。
- 面向中医药领域自定义实体类型，如 `herb`、`formula`、`symptom`、`disease`、`compound` 等。
- 提供图谱可视化前端，支持关系筛选、桥接节点定位和节点详情联动查询。
- 支持跨文献知识发现与可解释问答，突出古籍知识与现代研究之间的关联。
- 项目结构清晰，适合继续扩展为线上化 GraphRAG 应用。

## 当前备份内容

本目录为适合上传到 GitHub 的精简版本，仅保留核心代码、配置、Prompt 模板和设计文档，不包含密钥、缓存、中间产物与大体积输出文件。

### 目录结构

```text
christmas_github_backup/
├── app.py
├── index.html
├── settings.yaml
├── architecture_tech_stack.md
├── prompts/
└── README.md
```

## 技术栈

- Python
- Flask
- GraphRAG
- LanceDB
- HTML / JavaScript
- ForceGraph
- 大模型 API（Qwen / OpenAI 兼容接口）

## 核心功能

1. 文本知识抽取与图谱构建
2. 中医药领域实体与关系建模
3. 图谱可视化与节点交互
4. GraphRAG 全局 / 局部问答
5. 跨文献桥接关系发现

## 运行说明

### 1. 环境准备

- 安装 Python 3.10 及以上版本
- 安装项目依赖
- 配置 GraphRAG 所需模型密钥

### 2. 配置环境变量

请在项目根目录自行创建 `.env` 文件，并配置你的模型密钥，例如：

```env
GRAPHRAG_API_KEY=your_api_key_here
```

注意：`.env` 不应上传到 GitHub。

### 3. 准备输入数据

将待处理的中医药文本放入 `input/` 目录，再执行 GraphRAG 索引流程生成 `output/` 数据。

### 4. 启动项目

当索引完成且存在 `output/` 目录后，可运行：

```bash
python app.py
```

然后在浏览器访问：

```text
http://localhost:5000
```

## 未包含内容说明

以下内容未放入当前备份目录：

- `.env`
- `cache/`
- `output/`
- `logs/`
- `.venv/`
- 原始大体积数据

这样做是为了避免泄露密钥、减小仓库体积，并保持 GitHub 仓库整洁。

## 后续建议

- 可补充 `requirements.txt` 方便他人快速安装依赖。
- 可新增项目截图目录，如 `assets/`，提升 GitHub 展示效果。
- 可在仓库主页补充研究背景、功能截图和演示视频链接。
