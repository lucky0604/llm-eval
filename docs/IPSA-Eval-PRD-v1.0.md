# IPSA-Eval：LLM 模型评测平台 PRD

> **文档版本**：v1.0  
> **创建日期**：2026-04-21  
> **作者**：Lemond  
> **状态**：待评审  

---

## 1. 背景与目标

### 1.1 业务背景

当前基础设施情况：

- **3 台 H20 GPU 服务器**需要上集群管理
- 集群目标：
  1. 统一管理计算资源，合理分配给多个模型服务
  2. GPU 使用情况可视化
  3. 模型服务运行情况可视化（监控、追踪）
  4. 集成 Langfuse + RAGAS，为模型服务提供更健壮的生产环境

### 1.2 集群架构决策

**已确认方案**：
- 使用 **标准 K8s**（kubeadm 部署），而非 K3s
- **不采用 Run:AI**（闭源商业平台，3 台 H20 规模不经济，且与开源组件集成困难）
- 控制平面：3 台 CPU 服务器部署 control plane（HA etcd）
- 计算节点：3 台 H20 作为 worker nodes，通过 NVIDIA GPU Operator 管理

```
┌──────────────────────────────────────────────┐
│         K8s Control Plane (3节点 CPU)         │
│   kube-apiserver / etcd / scheduler (HA)     │
└──────────────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│         K8s Worker Nodes (3节点 H20)          │
│   nvidia-device-plugin / GPU Operator         │
│   vLLM / KServe 模型推理 Pods                 │
└──────────────────────────────────────────────┘
```

### 1.3 本次需求范围

在上述集群环境中，**业务团队需要一个自服务的 LLM 模型评测平台**，用于在模型服务上线前进行质量评估。

核心诉求：
- 业务团队自行上传数据集发起评测，无需 DevOps 介入
- 多租户隔离，不同业务团队评测不同场景
- 评测结果可视化，支持上线卡点

---

## 2. 问题陈述

### 2.1 现存问题

1. **模型上线缺乏质量门槛**：目前模型部署缺乏系统化的评测流程，模型质量依赖人工评估
2. **评测对应用开发团队有门槛**：DeepEval 等框架需要写代码，对业务团队不友好
3. **评测工具分散**：Langfuse 做追踪、RAGAS 做评估、vLLM 做推理，没有统一入口
4. **多租户场景缺失**：无法让不同业务团队隔离地使用同一套评测能力

### 2.2 为什么不用现成产品

| 方案 | 放弃原因 |
|------|---------|
| **Run:AI** | 闭源商业授权，按 GPU 收费；生态封闭，与 Langfuse/RAGAS 等开源组件集成困难 |
| **Opik (Comet ML)** | ClickHouse 依赖运维重；设计目标（数千万 trace/天）与实际需求不匹配；租户隔离改造风险高 |
| **OpenCompass** | 面向模型基础能力 benchmark（MMMU、GSM8K），不适合应用级 RAG 评测 |
| **Dify** | LLM 应用开发平台，非评测专用，评测能力薄弱 |

---

## 3. 产品概述

### 3.1 产品定位

**IPSA-Eval** 是一款面向多租户的 LLM 模型评测平台，为业务团队提供：
- 自助式数据集上传与管理
- 灵活配置评测任务（选模型、选指标、设阈值）
- DeepEval 驱动的自动化评测执行
- 评测结果可视化与历史趋势追踪
- Langfuse 集成，线上服务追踪与评测结果联动

### 3.2 目标用户

| 角色 | 角色描述 |
|------|---------|
| 业务团队算法/开发 | 负责特定业务场景的 RAG 或 LLM 应用，需要在发版前验证模型质量 |
| DevOps / 基础架构 | 负责 vLLM 模型服务部署和集群管理，提供可评测模型列表 |
| PM / 技术负责人 | 关注评测结果趋势，决定模型是否可上线 |

### 3.3 核心价值

- **降低评测门槛**：业务团队通过 UI 上传数据集即可发起评测，无需写代码
- **标准化上线流程**：评测通过才允许模型上线，建立质量卡点
- **多租户安全隔离**：不同业务团队数据、评测结果完全隔离
- **评测可观测性**：评测结果写入 Langfuse，线上追踪与线下评测结果一体化查看

---

## 4. 功能需求

### 4.1 租户管理

**功能描述**：平台支持多租户，不同租户（业务团队）之间完全隔离。

| 功能点 | 描述 |
|--------|------|
| 租户注册 | 管理员创建租户，生成租户 ID 和 API Key |
| 租户隔离 | 数据集、评测配置、评测结果均按租户隔离 |
| 租户配额 | 可选：限制每个租户的数据集数量、评测次数 |

**数据隔离策略**：
- 租户在数据库层通过 `tenant_id` 字段隔离
- 对象存储（数据集文件）按租户目录隔离：`s3://bucket/{tenant_id}/datasets/`
- API 请求通过 API Key 识别租户

### 4.2 数据集管理

**功能描述**：业务团队上传数据集文件，系统解析并存储，供后续评测使用。

| 功能点 | 描述 |
|--------|------|
| 数据集上传 | 支持 CSV/JSON 文件上传，文件存储到 S3/PVC |
| 格式支持 | CSV（必须包含 `question` 列，可选 `context`、`ground_truth`）；JSON（数组对象） |
| 数据集预览 | 上传后展示前 10 条数据，支持手动标注/修正 |
| 数据集管理 | 列表、删除、下载；按名称搜索 |
| 数据校验 | 检查文件格式、行数、空值，给出错误提示 |

**数据集文件格式示例（CSV）**：

```csv
question,context,ground_truth
"什么是 RAG？","RAG 是检索增强生成...","RAG（Retrieval-Augmented Generation）是一种..."
"如何优化 vLLM 的吞吐？","可以通过调整 tensor_parallel...","优化 vLLM 吞吐的方法包括..."
```

### 4.3 评测配置管理

**功能描述**：业务团队创建评测配置，定义用什么模型、什么指标、什么阈值。

| 功能点 | 描述 |
|--------|------|
| 选择目标模型 | 从 vLLM 端点列表中选择（由 DevOps 预配置） |
| 选择评测指标 | 支持多选：faithfulness、answer_relevancy、context_precision、context_recall、g-eval:* |
| 配置 Judge 模型 | 选择用哪个 LLM 做评审（GPT-4o / Claude / 自有 vLLM 端点） |
| 设置通过阈值 | 每个指标设置 0-1 的通过阈值 |
| G-Eval 自定义 | 支持用自然语言定义自定义评测标准（LLM-as-Judge） |

**预置指标说明**：

| 指标 | 说明 | 适用场景 |
|------|------|---------|
| `faithfulness` | 答案是否基于 context，无幻觉 | RAG 场景 |
| `answer_relevancy` | 答案是否针对问题 | 通用 |
| `context_precision` | 检索结果排序质量 | RAG 场景 |
| `context_recall` | 检索结果召回质量 | RAG 场景 |
| `g-eval:*` | 自定义 LLM-as-Judge 标准 | 任意 |

### 4.4 评测任务执行

**功能描述**：业务团队选择数据集和配置，触发一次评测任务。

| 功能点 | 描述 |
|--------|------|
| 触发方式 | UI 手动触发 / API 触发 / CI/CD Webhook 触发 |
| 任务队列 | 任务进入队列，依次执行；可查看排队状态 |
| 实时进度 | 显示已处理/总行数，预计剩余时间 |
| 中途取消 | 支持取消正在执行的评测任务 |
| 失败重试 | 失败任务支持重试，保留原始配置 |

**执行流程**：

```
业务组触发评测
       ↓
读取数据集文件（s3://bucket/{tenant_id}/datasets/{id}.csv）
       ↓
读取评测配置（指标、阈值、Judge 模型）
       ↓
启动 DeepEval Job（K8s CronJob / Job）
       ↓
对数据集每一行调用目标 vLLM 端点
       ↓
DeepEval 计算各项指标
       ↓
结果写入 Langfuse（作为 Experiment traces）
       ↓
判断是否通过阈值 → 更新任务状态（passed / failed）
       ↓
通知业务组（Webhook / 站内消息）
```

### 4.5 评测结果展示

**功能描述**：展示每次评测的详细结果和历史趋势。

| 功能点 | 描述 |
|--------|------|
| 评测摘要 | 通过/失败状态、各指标得分、平均分 |
| 指标详情 | 每个指标的具体得分分布（直方图） |
| 不合格案例 | 列出未通过的行，点击查看原始 question / response / 得分 |
| 历史趋势 | 同一配置的多轮评测得分对比（折线图） |
| 报告导出 | 支持导出 PDF / JSON 格式的评测报告 |
| Langfuse 跳转 | 直接跳转到 Langfuse 查看对应的 trace |

### 4.6 模型服务发现

**功能描述**：DevOps 部署 vLLM 模型服务后，业务团队能在 UI 中看到可评测的模型列表。

| 功能点 | 描述 |
|--------|------|
| 模型列表 | 展示所有可评测的 vLLM 端点（名称、URL、状态） |
| 模型状态 | 在线/离线；离线时不可发起评测 |
| 模型详情 | 展示模型版本、支持的模态、备注信息 |

### 4.7 集成 Langfuse

**功能描述**：评测结果和线上追踪结果统一写入 Langfuse。

| 功能点 | 描述 |
|--------|------|
| 评测结果写入 | DeepEval 评测结果作为 Experiment 写入 Langfuse |
| 线上追踪 | 业务组接入 Langfuse SDK，线上推理请求进入 Langfuse |
| 结果对比 | 同一模型服务可对比"评测数据上的表现"和"线上实际表现" |

---

## 5. 非功能需求

### 5.1 性能

- 数据集文件大小限制：单个文件最大 100MB
- 评测任务并发数：同一租户最多 2 个并发评测任务
- 评测速度：取决于数据集行数和模型响应时间，无强制要求

### 5.2 安全

- API 认证：API Key 方式，租户隔离
- 数据安全：数据集文件按租户隔离存储
- 敏感信息：模型端点 URL、Judge 模型配置不暴露给其他租户

### 5.3 部署

- 部署方式：Kubernetes（与集群其他服务同一集群）
- 数据库：PostgreSQL（已有或新增）
- 对象存储：S3 / MinIO
- 评测执行：K8s Job（每个评测任务一个 Job，任务完成后自动清理）

### 5.4 可扩展性

- 指标可扩展：后续可新增自定义 DeepEval 指标
- Judge 模型可扩展：新增模型只需配置端点，无需改代码

---

## 6. 技术架构

### 6.1 技术选型

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| 前端 | React + shadcn/ui + TypeScript | 现代化 UI 组件库，开发效率高 |
| 后端 | FastAPI + Python 3.11+ | Python 原生集成 DeepEval |
| 数据库 | PostgreSQL | 租户、配置、任务等主数据 |
| 对象存储 | S3 / MinIO | 数据集文件存储 |
| 评测引擎 | DeepEval | 50+ 评测指标，G-Eval LLM-as-Judge |
| 追踪层 | Langfuse（自托管） | 评测结果 + 线上追踪 |
| 部署 | Kubernetes | 与集群其他服务统一管理 |

### 6.2 系统架构图

```
┌─────────────────────────────────────────────────────────────────────┐
│                         IPSA-Eval 系统                               │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                    React Frontend                             │    │
│  │   租户管理 / 数据集上传 / 评测配置 / 结果展示 / 模型列表       │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                              │                                      │
│                              ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                    FastAPI Backend                            │    │
│  │   REST API / 租户鉴权 / 任务队列 / DeepEval Runner            │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                    │                        │                        │
│         ┌──────────┘                        └──────────┐             │
│         ▼                                              ▼             │
│  ┌──────────────┐                          ┌──────────────────┐      │
│  │  PostgreSQL  │                          │  S3 / MinIO      │      │
│  │  租户/配置    │                          │  数据集文件      │      │
│  │  /任务数据   │                          │                  │      │
│  └──────────────┘                          └──────────────────┘      │
│         │                                                       │      │
│         └──────────────────┬────────────────────────────────────┘    │
│                            ▼                                          │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                  K8s Cluster                                  │    │
│  │                                                              │    │
│  │   ┌──────────────┐    ┌──────────────┐    ┌─────────────┐  │    │
│  │   │ DeepEval     │    │   vLLM-1     │    │  Langfuse   │  │    │
│  │   │ Job Runner   │───▶│  Inference   │    │  (Tracing)  │  │    │
│  │   └──────────────┘    └──────────────┘    └─────────────┘  │    │
│  │                                                              │    │
│  └─────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────┘
```

### 6.3 核心数据模型

```python
# 租户
class Tenant:
    id: UUID
    name: str
    api_key: str  # SHA256 哈希存储
    created_at: datetime

# 数据集
class Dataset:
    id: UUID
    tenant_id: UUID
    name: str
    file_path: str  # S3 path: {tenant_id}/datasets/{id}.csv
    row_count: int
    columns: list[str]
    uploaded_at: datetime

# 评测配置
class EvaluationConfig:
    id: UUID
    tenant_id: UUID
    name: str
    target_model_endpoint: str      # vLLM 端点 URL
    judge_model: str                # GPT-4o / Claude / 自有端点
    metrics: list[str]              # ["faithfulness", "answer_relevancy", "g-eval:consistency"]
    pass_threshold: float           # 0.75
    g_eval_criteria: dict | None    # 自定义 G-Eval 描述
    created_at: datetime

# 评测任务
class EvaluationRun:
    id: UUID
    tenant_id: UUID
    config_id: UUID
    dataset_id: UUID
    status: str  # pending / running / passed / failed / cancelled
    results: dict  # 详细结果 JSON
    langfuse_trace_id: str | None
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None

# 模型端点（DevOps 预配置）
class ModelEndpoint:
    id: UUID
    name: str
    endpoint_url: str
    model_type: str  # vllm / transformers / triton
    status: str  # online / offline
    metadata: dict
```

### 6.4 核心 API 设计

```
认证：所有 API 通过 X-API-Key Header 识别租户

数据集管理
  POST   /api/v1/datasets                    # 上传数据集
  GET    /api/v1/datasets                    # 租户数据集列表
  GET    /api/v1/datasets/{id}               # 数据集详情 + 预览
  DELETE /api/v1/datasets/{id}               # 删除数据集

评测配置管理
  POST   /api/v1/eval-configs                # 创建评测配置
  GET    /api/v1/eval-configs                # 评测配置列表
  GET    /api/v1/eval-configs/{id}           # 评测配置详情
  PUT    /api/v1/eval-configs/{id}           # 更新评测配置
  DELETE /api/v1/eval-configs/{id}           # 删除评测配置

评测任务管理
  POST   /api/v1/evaluations                 # 创建并触发评测任务
  GET    /api/v1/evaluations                 # 评测任务列表
  GET    /api/v1/evaluations/{id}            # 评测结果详情
  GET    /api/v1/evaluations/{id}/report     # 下载评测报告 (PDF/JSON)
  POST   /api/v1/evaluations/{id}/cancel     # 取消评测任务
  POST   /api/v1/evaluations/{id}/retry      # 重试失败任务

模型端点（只读，业务团队使用）
  GET    /api/v1/models                      # 可评测模型列表
  GET    /api/v1/models/{id}                 # 模型详情

管理员 API
  POST   /api/v1/admin/tenants               # 创建租户
  GET    /api/v1/admin/model-endpoints       # 管理模型端点
  POST   /api/v1/admin/model-endpoints       # 添加模型端点
```

---

## 7. 上线卡点机制

### 7.1 评测驱动的上线流程

```
业务组完成模型开发
        ↓
在 IPSA-Eval 上传评测数据集
        ↓
创建评测任务，选择目标模型 + 评测指标
        ↓
触发评测 → 等待结果
        ↓
评测通过？ ──否──▶ 修复模型 / 调整数据 → 重新评测
        │
       是
        ↓
系统标记模型为"已通过评测"状态
        ↓
CI/CD 读取 IPSA-Eval API 确认评测通过 → 继续部署流程
```

### 7.2 CI/CD 集成

评测平台提供 API 供 CI/CD 读取评测结果：

```bash
# CI/CD 脚本示例
EVAL_STATUS=$(curl -s -H "X-API-Key: $IPSA_EVAL_KEY" \
  "https://ipsa-eval/api/v1/evaluations/{id}/status")

if [ "$EVAL_STATUS" != "passed" ]; then
  echo "评测未通过，阻止部署"
  exit 1
fi
```

---

## 8. 后续扩展方向（本期不做）

以下功能在本期范围外，可作为后续迭代参考：

| 功能 | 说明 |
|------|------|
| 自动数据生成 | 根据产品文档 / FAQ 自动合成评测数据集（LLM 生成） |
| A/B 对比评测 | 同一数据集对比两个模型版本的得分 |
| 评测告警 | 线上模型指标异常下降时自动触发评测 |
| 评测调度 | 支持定时自动跑评测（每日/每次发版前） |
| 多模态评测 | 支持图片+文本的多模态评测 |

---

## 9. 依赖关系

### 9.1 外部依赖

| 依赖项 | 依赖方 | 说明 |
|--------|--------|------|
| Kubernetes 集群 | 本系统 | 运行环境，需已部署 GPU Operator |
| NVIDIA GPU Operator | DeepEval Job | H20 GPU 调度和监控 |
| vLLM 模型服务 | 评测执行 | 至少 1 个可用的 vLLM 端点 |
| Langfuse | 本系统 + 线上追踪 | 评测结果写入 + 线上追踪 |
| PostgreSQL | 本系统 | 主数据库，需有可用实例 |
| S3 / MinIO | 本系统 | 数据集文件存储 |
| DeepEval | 评测执行 | 核心评测引擎 |

### 9.2 与其他项目的边界

| 项目 | 边界说明 |
|------|---------|
| **vLLM 部署** | 由 DevOps 负责，IPSA-Eval 只读取配置好的端点列表 |
| **Langfuse 部署** | 独立部署，IPSA-Eval 通过 SDK 写入 traces |
| **KServe** | 模型推理服务层，IPSA-Eval 触发的是 vLLM 直接推理，不走 KServe |

---

## 10. 风险与 Mitigation

| 风险 | 等级 | Mitigation |
|------|------|-----------|
| 评测结果依赖 Judge 模型质量 | 中 | 提供多 Judge 模型选择，允许业务组配置 |
| DeepEval 对 vLLM 兼容性 | 低 | DeepEval 支持任意 OpenAI-compatible API，vLLM 兼容 |
| 数据集上传带恶意内容 | 低 | 文件格式校验 + 租户隔离；不执行数据集内容 |
| 评测任务占用 GPU 资源影响线上服务 | 中 | 评测 Job 可设置 lower priority / resource limit |

---

## 11. 附录

### 11.1 DeepEval 指标列表（本期使用）

```
RAG 指标：
  - faithfulness
  - answer_relevancy
  - context_precision
  - context_recall
  - contextual_relevancy
  - ragas (综合指标)

自定义指标：
  - g-eval (通过自然语言定义任意评测标准)

Agent 指标（本期不使用）：
  - task_completion
  - tool_correctness
  - goal_accuracy
```

### 11.2 参考资料

- DeepEval GitHub: https://github.com/confident-ai/deepeval
- DeepEval G-Eval: https://deepeval.com/docs/metrics-llm-evals
- Langfuse + RAGAS 集成: https://langfuse.com/integrations/frameworks/ragas
- vLLM OpenAI-compatible API: https://docs.vllm.ai/en/latest/

---

*本文档为 IPSA-Eval 产品需求说明，待评审后确认开发范围和优先级。*