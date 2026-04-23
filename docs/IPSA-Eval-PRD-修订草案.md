# IPSA-Eval：LLM 应用评测与上线门禁平台 PRD（修订草案）

> 说明：
> - 本文档为修订草案，不写固定版本号。
> - 当前目标是先把产品边界、MVP 范围、数据模型、执行架构和上线门禁机制改到“可开工”状态。
> - 待你确认后，再整理为正式的 1.0 PRD。

---

## 1. 项目背景

### 1.1 基础设施背景

当前基础设施情况：

- 已有 **3 台 H20 GPU 服务器** 需要纳入统一集群管理
- 集群目标：
  1. 统一管理计算资源，合理分配给多个模型服务
  2. GPU 使用情况可视化
  3. 模型服务运行情况可视化（监控、追踪）
  4. 集成 Langfuse，形成较完整的 LLM 可观测与评测基础设施

### 1.2 已确认的集群方案

- 使用 **标准 Kubernetes（kubeadm 部署）**
- 不采用 Run:AI
- 控制平面：3 台 CPU 服务器部署 control plane（HA etcd）
- 计算节点：3 台 H20 作为 worker nodes，通过 NVIDIA GPU Operator 管理

### 1.3 本项目要解决的问题

在上述集群环境中，需要建设一个 **业务团队可自助使用的 LLM 应用评测平台**，目标不是做通用 benchmark，而是为“模型 / RAG 应用 / 对话应用”提供：

- 数据集上传与版本管理
- 评测配置管理
- 自动化评测执行
- 评测结果可视化
- 与 Langfuse 的追踪/实验能力联动
- 为 CI/CD 提供“是否允许上线”的质量门禁结果

---

## 2. 产品定位

### 2.1 产品定义

**IPSA-Eval** 是一个面向多租户、多项目的 **LLM 应用评测与上线门禁平台**。

平台聚焦应用级评测，不只评“模型本身”，还支持评：

1. **Model Endpoint**：直接评某个模型服务端点
2. **App Endpoint**：评完整应用链路（例如检索 + rerank + prompt + model）
3. **Trace Replay**：基于线上 trace 回放做离线评测

### 2.2 不做什么

本期不做：

- 通用大模型 benchmark 平台（如学术榜单型评测）
- LLM 应用搭建平台
- 模型服务部署平台
- 完整 CI/CD 平台
- 自动生成高质量评测集的平台

### 2.3 核心价值

- **降低评测门槛**：业务团队通过 UI 配置和上传数据即可发起评测
- **评测对象更贴近真实上线对象**：不仅能评裸模型，也能评完整应用链路
- **建立可追溯的上线门禁**：上线依据不是某次“口头通过”，而是结构化、可复现的评测工件
- **统一线下评测与线上观测**：通过 Langfuse 关联实验结果与线上 trace
- **多租户隔离**：不同业务团队的数据、配置、运行记录、结果隔离

---

## 3. 目标用户与权限角色

### 3.1 目标用户

| 角色 | 描述 |
|------|------|
| 业务团队算法 / 开发 | 负责具体场景的模型、RAG、Agent 或问答应用，需要在发版前做评测 |
| PM / 技术负责人 | 查看趋势、失败样本、历史对比，决定是否允许上线 |
| DevOps / 平台团队 | 维护模型端点目录、集群资源策略、租户配额、平台健康 |
| 平台管理员 | 管理租户、项目、资源配额、系统设置 |

### 3.2 权限模型

平台分为两层身份模型：

#### 人员身份（Web UI）

- `platform_admin`
  - 创建 / 禁用租户
  - 配置全局模型目录
  - 配置全局资源策略
- `tenant_admin`
  - 管理本租户项目、成员、API Token、数据集、配置
- `member`
  - 上传数据集
  - 创建评测配置
  - 发起评测
  - 查看结果
- `viewer`
  - 只读查看结果、报告、趋势，不可修改

#### 机器身份（API / CI）

- `tenant_api_token`
  - 用于项目脚本、CI/CD 调用
- `service_token`
  - 用于平台内部服务与执行器通信

### 3.3 隔离边界

隔离维度：

- `tenant`
- `project`
- `environment`（可选：dev / staging / prod）

隔离对象：

- 数据集
- 评测配置
- 评测运行记录
- 结果摘要
- 导出报告
- API Token
- Langfuse 映射配置

---

## 4. 范围定义

## 4.1 MVP 范围（本期必须做）

1. 登录与基础权限
2. 租户 / 项目管理
3. 数据集上传、解析、预览、版本化
4. 评测目标管理（模型端点 / 应用端点）
5. 评测配置模板管理
6. 手动/API 触发评测
7. Kubernetes Job 执行器
8. 运行状态与进度展示
9. 结果总览、失败样例查看
10. Langfuse 深链跳转
11. 上线门禁 API（基于评测工件查询）
12. 基础资源隔离与配额控制

### 4.2 延后项（后续迭代）

- 定时调度评测
- A/B 对比评测
- 多模态评测
- 站内通知中心
- PDF 导出
- 自动生成评测集
- 线上指标下降自动触发离线评测
- Trace 自动回放批评测
- 人工标注工作台

---

## 5. 核心概念模型

### 5.1 Tenant

业务租户，代表一个业务团队或组织边界。

### 5.2 Project

租户下的具体业务项目，是日常使用的主要工作空间。

示例：

- 智能客服
- 内部知识库问答
- 销售助手
- 内容审核

### 5.3 Evaluation Target（评测目标）

评测平台不直接把“模型 URL”作为唯一评测对象，而是抽象成 `EvaluationTarget`。

#### 类型 A：Model Endpoint

用于直接评估单个模型服务端点。

适合：

- 通用问答
- Prompt 测试
- 不依赖外部检索的生成任务

#### 类型 B：App Endpoint

用于评估完整应用链路。

适合：

- RAG
- Agent
- 带系统 Prompt、检索器、重排器、工具调用的业务服务

#### 类型 C：Trace Replay

用于基于线上流量抽样得到的 trace 做回放评测。

适合：

- 线上回归验证
- 发布前后对比
- 用真实流量构造回归集

### 5.4 Dataset（数据集）

数据集不是单一格式，而是按评测模式区分 schema 的版本化资源。

### 5.5 Evaluation Config（评测配置）

评测配置是可复用模板，包含：

- 目标类型
- 目标对象
- 评测模式
- 指标集合
- Judge 模型
- 阈值
- 运行参数
- 输出保留策略

### 5.6 Evaluation Run（评测运行）

一次具体评测执行实例，绑定：

- 数据集版本
- 评测配置版本
- 目标版本
- Judge 版本
- 执行时间
- 结果摘要

### 5.7 Release Gate Artifact（上线门禁工件）

用于给 CI/CD 或外部系统读取的稳定对象，不直接依赖某个临时 run id，而是绑定：

- target_revision
- dataset_version
- config_version / config_hash
- judge_model_version
- metric_results
- pass / fail
- executed_at

---

## 6. 数据集设计

### 6.1 数据集原则

- 支持版本化
- 支持预览
- 支持字段校验
- 支持按模式校验
- 支持从文件导入
- 支持记录 schema 类型
- 推荐 JSONL 作为主格式
- CSV 仅保留给简单单轮文本评测

### 6.2 支持的数据集类型

#### 类型 1：Prompt Eval Dataset

适用于单轮文本生成任务。

推荐字段：

- `input`：必填
- `expected_output`：可选
- `metadata`：可选

#### 类型 2：RAG Eval Dataset

适用于 RAG 离线评测。

推荐字段：

- `input`：必填
- `expected_output`：某些指标必需
- `retrieval_context`：数组，某些指标必需
- `metadata`：可选

#### 类型 3：Conversation Eval Dataset

适用于多轮问答 / Chatbot / Agent。

推荐字段：

- `messages`：必填，消息数组
- `expected_output`：可选
- `retrieval_context`：可选
- `metadata`：可选

### 6.3 支持的文件格式

#### 推荐：JSONL

优点：

- 易于表达数组字段
- 易于表达多轮对话
- 易于扩展 metadata
- 与后续多模态/工具调用更兼容

#### 保留：CSV

仅适用于简单单轮评测。

CSV 最低字段：

- `input`

可选字段：

- `expected_output`
- `retrieval_context`（用分隔符或 JSON 字符串承载）
- `metadata`（JSON 字符串）

### 6.4 字段兼容矩阵

| 指标 | 是否需要 `expected_output` | 是否需要 `retrieval_context` |
|------|----------------------------|------------------------------|
| answer_relevancy | 否 | 否 |
| faithfulness | 否 | 是 |
| contextual_relevancy | 否 | 是 |
| context_precision | 通常是 | 是 |
| context_recall | 是 | 是 |
| g-eval | 视配置而定 | 视配置而定 |

### 6.5 数据集上传流程

1. 选择项目
2. 选择数据集模式
3. 上传文件
4. 自动校验 schema
5. 展示前 10 条预览
6. 展示字段缺失/格式错误
7. 保存为数据集版本

### 6.6 数据集版本策略

每次上传生成一个不可变版本：

- `dataset_id`：逻辑数据集
- `dataset_version_id`：具体版本
- `version_label`：如 `v2026-04-21-1`
- `schema_type`
- `row_count`
- `source_file_path`
- `created_by`
- `created_at`

---

## 7. 评测指标与配置设计

### 7.1 支持的指标（MVP）

#### 通用

- `answer_relevancy`
- `g_eval:*`

#### RAG

- `faithfulness`
- `contextual_relevancy`
- `context_precision`
- `context_recall`

### 7.2 指标使用原则

平台不允许“任意数据集 + 任意指标”的自由组合，而是做前置兼容校验。

例如：

- 数据集中没有 `retrieval_context`，则不能选择 `faithfulness`
- 数据集中没有 `expected_output`，则不能选择 `context_recall`
- Conversation 模式下只展示兼容的指标子集

### 7.3 Judge 模型配置

支持三类 Judge：

1. 外部商业模型（如 OpenAI / Anthropic）
2. 自建 OpenAI-compatible 端点
3. 平台预配置 Judge 模型池

Judge 配置需记录：

- provider
- model_name
- endpoint / route
- temperature
- timeout
- max_tokens
- credential_ref

### 7.4 评测配置模板字段

- `name`
- `project_id`
- `target_type`
- `target_id`
- `dataset_schema_type`
- `metrics`
- `metric_thresholds`
- `judge_config`
- `sampling_strategy`
- `concurrency`
- `timeout_policy`
- `result_retention_days`
- `config_version`
- `config_hash`

### 7.5 G-Eval 自定义标准

G-Eval 支持业务通过自然语言定义标准。

示例：

- 回答是否足够礼貌
- 是否严格按照客服 SOP 回复
- 是否包含不允许承诺的内容
- 是否适合作为销售跟进话术

平台需要支持：

- 创建自定义标准
- 保存为模板
- 在运行中复用
- 查看每条样本的 judge reason

---

## 8. 评测目标与模型目录

### 8.1 评测目标管理

平台维护统一 `EvaluationTarget` 目录。

基础字段：

- `id`
- `tenant_id` 或 `global`
- `project_id`
- `name`
- `target_type`
- `endpoint_url`
- `auth_ref`
- `status`
- `owner`
- `metadata`
- `revision`

### 8.2 Model Endpoint 字段示例

- `model_name`
- `provider_type`
- `api_style`（OpenAI-compatible / custom）
- `supports_chat`
- `supports_responses`
- `supports_embeddings`
- `supports_multimodal`

### 8.3 App Endpoint 字段示例

- `app_name`
- `route`
- `request_template`
- `response_path`
- `retrieval_context_path`（可选）
- `trace_correlation_mode`
- `release_tag`

### 8.4 模型 / 应用可发现性

业务团队在 UI 可查看：

- 名称
- 类型
- 当前状态
- 当前 revision / release_tag
- 所属项目
- 支持能力
- 最近心跳时间

---

## 9. 评测执行架构

### 9.1 触发方式

MVP 支持：

- Web UI 手动触发
- API 触发
- CI/CD 主动查询门禁结果

本期不做：

- 定时自动调度
- 定时 cron 评测

### 9.2 执行方式

每次评测运行对应一个 **Kubernetes Job**。

执行步骤：

1. 用户选择数据集版本 + 配置模板 + 评测目标
2. 后端生成 `EvaluationRun`
3. 调度器创建 K8s Job
4. Job 拉取数据集文件
5. Job 调用目标对象（模型端点或应用端点）
6. 计算指标
7. 写入结果摘要到 PostgreSQL
8. 写入详细 trace / score 到 Langfuse
9. 生成 Release Gate Artifact
10. 更新运行状态

### 9.3 为什么本期不用 CronJob

本期主要是“按需触发评测”，不是“按计划定时评测”。因此执行器统一使用 Job，减少模型复杂度。

### 9.4 Job 生命周期

Job 状态：

- `pending`
- `queued`
- `running`
- `cancelling`
- `cancelled`
- `succeeded`
- `failed`
- `timed_out`

支持能力：

- 取消运行
- 失败重试
- 自动清理 Job 资源
- 保留日志与摘要结果

### 9.5 并发与配额

MVP 建议：

- 单租户默认最多 2 个并发运行
- 单项目默认最多 1 个高资源运行
- 平台管理员可按租户配置配额

### 9.6 资源隔离策略

建议组合：

- Namespace 级 ResourceQuota
- LimitRange
- 低优先级评测 PriorityClass
- Node Affinity / Tolerations（按 GPU 节点策略）
- NetworkPolicy 限制访问外部目标
- Job 级 requests / limits

### 9.7 与线上服务隔离

为避免影响线上推理：

- 评测 Job 默认使用低优先级
- 评测 Job 使用独立 quota
- 可配置只允许访问指定测试端点
- 平台可以选择非高峰期执行大批量评测

---

## 10. Langfuse 集成设计

### 10.1 集成目标

Langfuse 不作为租户与权限的主系统，而作为：

- 评测 trace 存储与跳转入口
- score 存储与分析入口
- 线上 trace 与线下实验结果关联入口
- 版本变化观察辅助工具

### 10.2 集成边界

平台自身负责：

- 租户
- 项目
- 数据集元数据
- 配置模板
- 运行编排
- 门禁工件
- 访问控制

Langfuse 承担：

- traces
- observation / trace 级 scores
- experiment 关联
- 线上/线下联动分析

### 10.3 为什么不把全部主数据都放进 Langfuse

因为平台还需要：

- 更明确的多租户隔离
- 更明确的项目权限
- 门禁工件的稳定查询
- 与内部发布流程绑定的版本字段
- 面向业务团队的更简化产品界面

### 10.4 建议写入内容

对于一次 `EvaluationRun`，写入：

- trace
- 每条样本的 output
- judge scores
- score comment / reason
- dataset item 关联
- run 标识
- target_revision
- config_hash

### 10.5 深链

平台结果页提供：

- 跳转到 Langfuse trace
- 跳转到 run 对应的实验视图
- 跳转到 score analytics（如后续启用）

---

## 11. 结果展示设计

### 11.1 运行总览

展示：

- run 状态
- 目标名称 / 版本
- 数据集名称 / 版本
- 配置名称 / 版本
- Judge 模型
- 总样本数
- 成功 / 失败样本数
- 总体 pass / fail
- 开始/结束时间
- 执行耗时

### 11.2 指标结果

展示：

- 每个指标平均分
- P50 / P90 / 最低分
- 阈值线
- 是否通过
- 分布图

### 11.3 失败样本

按样本展示：

- input
- actual_output
- expected_output（若有）
- retrieval_context（若有）
- 各项指标得分
- judge 原因
- trace 链接

### 11.4 历史趋势

按同一项目 / 同一配置 / 同一目标查看：

- 过去 N 次运行结果
- 按 release_tag 对比
- 按 dataset_version 对比
- 按 config_version 对比

---

## 12. 上线门禁机制

### 12.1 门禁原则

门禁基于 **Release Gate Artifact**，而不是简单读取“某个 run 是否通过”。

### 12.2 门禁工件字段

- `artifact_id`
- `project_id`
- `target_id`
- `target_revision`
- `dataset_version_id`
- `config_version`
- `config_hash`
- `judge_model_signature`
- `metric_results`
- `overall_status`
- `executed_at`
- `expires_at`（可选）

### 12.3 门禁通过规则

默认满足以下条件才算通过：

1. 运行成功完成
2. 必选指标全部达到阈值
3. 目标 revision 与待发布 revision 一致
4. 数据集版本在允许范围内
5. 配置版本与当前门禁策略一致
6. 门禁结果未过期（若启用过期策略）

### 12.4 门禁 API

建议提供：

- `GET /api/gates/latest?project_id=&target_revision=`
- `GET /api/gates/{artifact_id}`
- `POST /api/evaluations`
- `GET /api/evaluations/{id}`

### 12.5 CI/CD 集成方式

CI/CD 不再查询 `evaluation_id -> passed`，而是查询：

- 指定 `target_revision`
- 指定 `project`
- 返回最新可用门禁工件
- 若不存在或不通过，则阻止部署

---

## 13. 非功能需求

### 13.1 性能

- 单文件大小默认上限：100MB
- 单次运行可配置样本数上限
- 支持分页加载失败样本
- 支持运行日志异步查看

### 13.2 安全

- 人员登录与 API Token 分离
- API Token 加密存储
- 对象存储按租户/项目隔离路径
- 结果访问按租户和项目鉴权
- 敏感 endpoint / credential 不直接暴露给普通成员

### 13.3 可靠性

- 运行状态机幂等
- Job 重试机制
- 后端与执行器解耦
- 关键摘要结果持久化到 PostgreSQL
- 失败时保留错误信息与调试入口

### 13.4 可扩展性

- 支持新增指标
- 支持新增目标类型
- 支持新增 Judge 提供方
- 支持未来接入多模态 schema
- 支持未来引入定时调度与 A/B 对比

---

## 14. 技术架构

### 14.1 技术选型

| 层级 | 技术 | 说明 |
|------|------|------|
| 前端 | React + TypeScript + shadcn/ui | 中后台管理界面 |
| 后端 | FastAPI + Python 3.11+ | 适合集成评测框架 |
| 数据库 | PostgreSQL | 主业务数据 |
| 缓存/队列（可选） | Redis | 运行状态缓存、轻队列 |
| 对象存储 | S3 / MinIO | 数据集文件与导出文件 |
| 评测执行器 | Python Runner + DeepEval | 评测逻辑 |
| 观测与实验 | Langfuse | trace / score / experiment 视图 |
| 部署 | Kubernetes | 与现有集群统一 |

### 14.2 系统分层

1. Web Frontend
2. API Backend
3. Orchestrator / Scheduler
4. Runner Image
5. PostgreSQL
6. Object Storage
7. Langfuse
8. Evaluation Targets（模型/应用端点）

### 14.3 架构原则

- 控制面与执行面分离
- 业务主数据与评测明细分层存储
- Job 无状态执行
- 门禁工件可独立查询
- 支持后续接入更多评测框架

---

## 15. 核心数据模型（修订版）

```python
class Tenant:
    id: UUID
    name: str
    status: str
    created_at: datetime

class User:
    id: UUID
    tenant_id: UUID | None
    email: str
    role: str  # platform_admin / tenant_admin / member / viewer
    status: str
    created_at: datetime

class Project:
    id: UUID
    tenant_id: UUID
    name: str
    key: str
    description: str | None
    created_at: datetime

class ApiToken:
    id: UUID
    tenant_id: UUID
    project_id: UUID | None
    name: str
    token_hash: str
    token_type: str  # tenant_api_token / service_token
    created_at: datetime
    expires_at: datetime | None

class EvaluationTarget:
    id: UUID
    tenant_id: UUID | None
    project_id: UUID | None
    name: str
    target_type: str  # model_endpoint / app_endpoint / trace_replay
    endpoint_url: str
    auth_ref: str | None
    status: str
    revision: str | None
    metadata: dict
    created_at: datetime

class Dataset:
    id: UUID
    tenant_id: UUID
    project_id: UUID
    name: str
    schema_type: str  # prompt / rag / conversation
    latest_version_id: UUID | None
    created_at: datetime

class DatasetVersion:
    id: UUID
    dataset_id: UUID
    version_label: str
    file_path: str
    row_count: int
    schema_snapshot: dict
    created_by: UUID
    created_at: datetime

class EvaluationConfig:
    id: UUID
    tenant_id: UUID
    project_id: UUID
    name: str
    target_type: str
    metrics: list[str]
    metric_thresholds: dict
    judge_config: dict
    runtime_config: dict
    config_version: str
    config_hash: str
    created_by: UUID
    created_at: datetime

class EvaluationRun:
    id: UUID
    tenant_id: UUID
    project_id: UUID
    target_id: UUID
    target_revision: str | None
    dataset_version_id: UUID
    config_id: UUID
    config_version: str
    config_hash: str
    judge_signature: str
    status: str
    summary_results: dict
    langfuse_run_ref: str | None
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None

class ReleaseGateArtifact:
    id: UUID
    tenant_id: UUID
    project_id: UUID
    target_id: UUID
    target_revision: str | None
    dataset_version_id: UUID
    config_version: str
    config_hash: str
    judge_signature: str
    overall_status: str  # passed / failed
    metric_results: dict
    evaluation_run_id: UUID
    executed_at: datetime
    expires_at: datetime | None
```

---

## 16. API 设计（修订版）

### 16.1 认证

- Web：登录态 / Session / JWT
- API：`Authorization: Bearer <token>`

### 16.2 项目与目标

- `GET /api/projects`
- `POST /api/projects`
- `GET /api/projects/{id}`

- `GET /api/targets`
- `POST /api/targets`
- `GET /api/targets/{id}`
- `PUT /api/targets/{id}`

### 16.3 数据集

- `POST /api/datasets`
- `GET /api/datasets`
- `GET /api/datasets/{id}`
- `GET /api/datasets/{id}/versions`
- `GET /api/dataset-versions/{id}`
- `DELETE /api/datasets/{id}`

### 16.4 评测配置

- `POST /api/eval-configs`
- `GET /api/eval-configs`
- `GET /api/eval-configs/{id}`
- `PUT /api/eval-configs/{id}`
- `DELETE /api/eval-configs/{id}`

### 16.5 评测运行

- `POST /api/evaluations`
- `GET /api/evaluations`
- `GET /api/evaluations/{id}`
- `POST /api/evaluations/{id}/cancel`
- `POST /api/evaluations/{id}/retry`

### 16.6 结果与报告

- `GET /api/evaluations/{id}/samples`
- `GET /api/evaluations/{id}/metrics`
- `GET /api/evaluations/{id}/langfuse-link`

### 16.7 门禁

- `GET /api/gates/latest`
- `GET /api/gates/{id}`

### 16.8 平台管理

- `POST /api/admin/tenants`
- `GET /api/admin/tenants`
- `POST /api/admin/tokens`
- `GET /api/admin/resource-policies`

---

## 17. 风险与应对

| 风险 | 等级 | 应对 |
|------|------|------|
| 只评模型端点会偏离真实应用质量 | 高 | 引入 app_endpoint 与 trace_replay 两类目标 |
| 数据集字段不足导致指标无法运行 | 高 | 做 schema 类型化与指标兼容校验 |
| 多租户只靠 API Key 不足以支撑 UI 产品 | 高 | 人员登录与机器 token 分离，引入角色权限 |
| 评测任务抢占 GPU 影响线上服务 | 高 | Job 低优先级 + quota + 资源限制 + 网络隔离 |
| 只存 run 状态无法支撑稳定门禁 | 高 | 引入 ReleaseGateArtifact |
| Langfuse 与平台主数据职责重叠 | 中 | 平台保留主数据与权限，Langfuse 承担观测/分数/实验 |
| CSV 过早绑定导致后续多轮评测困难 | 中 | 以 JSONL 为主，CSV 仅做简化入口 |

---

## 18. 里程碑建议

### 阶段 1：可用 MVP

- 登录与租户/项目
- 目标管理
- 数据集上传与版本化
- 配置模板
- 手动发起评测
- Job Runner
- 结果页
- Langfuse 深链
- 门禁 API

### 阶段 2：增强版

- API Token 细粒度权限
- 历史趋势与对比
- 失败样本筛选
- 更完善的运行调试信息
- 简单报告导出
- Trace Replay 导入

### 阶段 3：平台化

- 定时调度
- A/B 对比
- 自动回归评测
- 人工标注
- 多模态
- 多评测框架接入

---

## 19. 开发优先级建议

### P0

- 项目/权限模型
- 评测目标抽象
- 数据集 schema 设计
- Job 执行器
- 门禁工件
- 结果页

### P1

- 历史趋势
- 更好的 Langfuse 联动
- 项目级配额
- API Token 管理

### P2

- 导出
- 定时任务
- A/B
- 多模态

---

## 20. 结论

这版修订后的 PRD 的目标是把 IPSA-Eval 从“模型评测看板”升级为“可落地的 LLM 应用评测与上线门禁平台”。

关键变化有四个：

1. **评测对象升级**：从只评模型端点，升级到支持模型 / 应用 / trace 回放
2. **数据集升级**：从通用 CSV，升级到按模式定义 schema 和版本
3. **权限升级**：从单纯 API Key 隔离，升级到人员权限 + 机器 token 双体系
4. **门禁升级**：从 run 是否通过，升级到可追溯、可复现的 Release Gate Artifact

待这版结构确认后，再整理成正式的 1.0 PRD。