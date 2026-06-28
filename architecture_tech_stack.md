# 技术选型与架构（面向线上网站，支持论文上传与知识图谱检索）

## 一、产品流程（端到端）
- 用户上传论文 PDF（或 arXiv ID/URL）
- 后端触发索引任务：PDF解析 → 文本分块 → 实体/关系抽取 → 共指消解与规范化 → 图构建 → 嵌入向量 → 产出 GraphRAG 索引
- 前端查询：关键词/自然语言 → 检索服务（图+向量混合） → 返回答案、证据路径与子图
- 可视化：知识图谱浏览、筛选（时间/关系类型/权重）、节点详情与引用片段

## 二、系统架构（分层）
- 前端层：单页应用（文件上传、查询界面、图谱视图、任务进度）
- API 层：统一 REST/WebSocket 接口，接收上传、触发索引、提供检索/子图提取
- 任务层：异步管线（队列/Worker）执行解析与构图，写入图与向量存储
- 存储层：图数据库（Neo4j）、向量库（LanceDB/Milvus/FAISS）、对象存储（PDF与中间产物）、关系型DB（元数据）
- 观测层：日志、指标、可视化与告警

## 三、推荐技术栈（可替换项用“/”分隔）
- 前端
  - 框架：React + TypeScript + Vite / Next.js（SSR）
  - UI：Ant Design / MUI；图谱：Cytoscape.js（大图性能好）/ vis-network / Sigma.js（WebGL）/ D3（自定义强）
  - 上传：`<input type="file">` + 分片/断点续传（tus-js-client 或自研）
  - 状态：Redux Toolkit / Zustand；WebSocket 展示索引任务进度
- 后端 API
  - 框架：FastAPI（Python）/ Node.js（NestJS）
  - 任务队列：Celery + Redis / RQ / Dramatiq（后台异步执行 PDF→图谱）
  - 文档解析：GROBID（结构化元数据与参考文献）+ PyMuPDF(pdf→text) / pdfminer.six
  - 数据抽取：spaCy / SciSpacy（领域NER）+ HuggingFace Transformers（RE/信息抽取）+ fastcoref（共指）
  - LLM/Embeddings（第三方 AI 服务）：
    - 对话模型：Qwen `qwen-flash`
    - 向量模型：Qwen `text-embedding-v3`
    - 调用方式：HTTP REST API（OpenAI 兼容）或官方 SDK（DashScope）；统一由后端通过 API Key 调用
    - 替代：OpenAI / DeepSeek / Zhipu / bge
  - 图嵌入：Node2Vec / GraphSAGE / Neo4j GDS
- 存储与检索
  - 图数据库：Neo4j（Aura 或自建），开启索引与 GDS 算法（社区、中心性）
  - 向量库：LanceDB（本项目已有）/ FAISS / Milvus / Weaviate
  - 对象与中间产物：S3/OSS/本地磁盘；元数据：PostgreSQL/MySQL
  - 缓存：Redis；搜索：Elasticsearch/OpenSearch（可做元数据与全文）
- DevOps 与部署
  - 容器：Docker + Compose / Kubernetes；反向代理：Nginx；CDN：Cloudflare
  - CI/CD：GitHub Actions；监控：Prometheus + Grafana；链路：OpenTelemetry
  - 身份认证：JWT / OAuth2（GitHub/Google/ORCID）；RBAC（管理员/普通用户）

## 四、数据管线与 GraphRAG 关键环节
- PDF→文本
  - 优先使用 GROBID 抽取题名、作者、机构、摘要、参考文献；用 PyMuPDF/pdftotext 作为文本回退
- 文本分块（Chunking）
  - 结合结构（标题/小节）与长度窗口（如 1200/100 overlap，参考 `graphrag_project1\ragtest\settings.yaml:1`）
- 知识图谱构建
  - NER：论文、作者、机构、方法、任务、数据集、指标
  - 关系抽取：提出、引用、应用、改进、比较、评估于、隶属于；附时间戳
  - 共指与规范化：作者（ORCID/OpenAlex）、论文（DOI/arXiv ID）、机构（ROR）、方法/数据集（别名字典+语义相似度）
- 嵌入与索引
  - 文本向量入向量库（LanceDB，参考 `graphrag_project1\ragtest\settings.yaml:28`）
  - 节点图嵌入（Node2Vec/UMAP 2D坐标，用于前端定位与社区着色）
- 快照与版本
  - 记录图版本与时间；支持增量更新与回滚；保留 GraphML 快照

## 五、检索与查询（混合策略）
- 查询入口：关键词/自然语言/结构化过滤（实体类型、时间范围、权重阈值、社区）
- 检索算法
  - 步骤1：图检索（Cypher）筛出候选子图：按类型/时间/社区/中心性与多跳半径
  - 步骤2：向量检索补充证据：取 Top-K 文本段落（来自 `text_units.parquet` 的嵌入）
  - 步骤3：融合与重排：图结构分数 + 语义相关度 + 时间衰减/权重
  - 步骤4：生成与解释：LLM 生成答案，附“证据路径”（节点-关系链）与引用列表
- 典型 API（示例）
  - `POST /upload`：上传 PDF，返回任务ID
  - `GET /task/{id}`：任务状态（解析、抽取、入库）
  - `GET /graph/subgraph`：参数：起点实体、关系类型、半径、时间窗
  - `GET /search`：参数：query，返回答案+路径+片段
  - `GET /entity/{id}`：实体详情与关联关系

### API 调用示例（后端统一封装）

采用 OpenAI 兼容接口调用 Qwen；通过环境变量配置 `API_KEY` 与 `BASE_URL`。

```python
from openai import OpenAI
import os

client = OpenAI(base_url=os.getenv("LLM_BASE_URL"), api_key=os.getenv("LLM_API_KEY"))

resp = client.chat.completions.create(model="qwen-flash", messages=[{"role":"user","content":"解释GraphRAG"}])
text = resp.choices[0].message.content

emb = client.embeddings.create(model="text-embedding-v3", input=["A CHRISTMAS CAROL"])
vector = emb.data[0].embedding
```

可替换为官方 DashScope SDK 或 `litellm` 统一代理；前端不直接调用 LLM，均经后端 API。

## 六、前端交互设计（MVP）
- 上传页：拖拽/选择文件、进度条、任务状态流（WebSocket）
- 检索页：搜索框、结果列表、证据片段、路径可视化（点击展开子图）
- 图谱页：大图浏览、筛选器（类型/时间/权重）、社区/热力视图、节点详情抽屉
- 细节
  - 大图建议 `Cytoscape.js` + WebGL；千级以上节点更稳定
  - `vis-network`/D3 适合中小图与自定义美化（项目中已用 `christmas/viewer.html:1`）
  - 不在前端直接连接 Neo4j（避免泄露凭据），统一走后端 API

## 七、安全与合规
- 切勿在前端暴露 API Key；所有密钥只存后端与安全配置（环境变量/密钥管理）
- 上传安全：文件类型校验、大小限制、病毒扫描（ClamAV）、存储权限最小化
- 数据合规：遵循 arXiv 使用协议；保留来源、作者与引用；尊重版权
- 隐私与访问：用户隔离、租户/项目级命名空间与访问控制

## 八、部署与上线建议
- 前端：Vercel/Netlify 部署 SPA；或与后端同域由 Nginx 反代
- 后端：Render/Railway/DigitalOcean/AWS/Azure；持久化挂载（Neo4j、向量库、对象存储）
- 生产化：日志与告警、错误重试、任务重入、队列监控；自动扩缩容与限流

## 九、路线图（里程碑）
- 里程碑1：MVP（上传→解析→图谱可视化→基础检索）
- 里程碑2：Neo4j 接入、混合检索与证据路径、前端筛选器
- 里程碑3：增量更新管线、评估指标与监控、社区/时间视图
- 里程碑4：规模化与云部署、租户与权限、性能优化

---

参考实现：当前仓库已具备从 `parquet` 到前端图的基础链路（`christmas/build_graph_json.py:1` 生成 `output/graph.json`，`christmas/viewer.html:1` 展示与搜索）。后续在此基础上接入 Neo4j 与检索 API，即可完成线上化的 GraphRAG 系统。
