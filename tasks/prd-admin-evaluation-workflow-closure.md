# PRD: 管理员配置闭环与评测主流程打通

## 1. Introduction / Overview

当前 IPSA-Eval 已具备基础登录、部分后台接口、评测执行引擎和结果展示能力，但管理员完成关键配置并真正发起评测的产品闭环尚未完成。

目前系统存在以下核心问题：

- 管理员可以登录，但无法在 UI 中完整配置 target model 和 judge model
- 用户管理能力基本缺失，管理员无法通过系统维护其他用户
- 数据集、评测配置、发起评测等页面大多停留在列表展示层，缺少关键新增/编辑操作
- 评测执行依赖模型、数据集版本、评测配置等前置资源，当前这些资源无法顺畅地在系统中准备齐全

本功能的目标是以**最小可用版本**补齐管理员配置闭环，使平台管理员无需改数据库、无需手工调用接口，即可仅通过 UI 完成关键资源配置，并成功发起一次完整评测。

---

## 2. Goals

- 让平台管理员能够在 UI 中新增、编辑、停用 target model 和 judge model
- 让平台管理员能够在 UI 中创建和管理基础用户，并分配基础角色
- 让用户能够在 UI 中创建和编辑评测配置（Eval Config）
- 让用户能够在 UI 中发起评测，并查看运行状态与结果
- 让管理员无需直接改数据库或手工拼 API，即可从 UI 打通一次完整评测
- 将缺失的关键闭环控制在最小可用范围内，避免一次性扩展过多后台复杂能力

---

## 3. User Stories

### US-001: 管理员查看并维护 Target Model
**Description:** 作为平台管理员，我希望在后台查看、创建、编辑和停用 target model，这样我才能配置评测实际调用的模型端点。

**Acceptance Criteria:**
- [ ] 管理员可在后台看到 target model 列表，至少包含名称、base URL、model name、provider type、状态、描述
- [ ] 管理员可通过表单创建新的 target model
- [ ] 创建表单支持填写 `name`、`base_url`、`model_name`、`api_key`、`provider_type`、`description`
- [ ] 管理员可编辑已有 target model 的非只读字段
- [ ] 管理员可停用 target model，停用后不应再出现在可执行评测的可选列表中
- [ ] API key 在 UI 中不可明文回显
- [ ] 表单提交失败时显示明确错误信息，不允许静默失败
- [ ] Typecheck/lint passes
- [ ] Verify in browser using dev-browser skill

### US-002: 管理员查看并维护 Judge Model
**Description:** 作为平台管理员，我希望在后台查看、创建、编辑和停用 judge model，这样系统才能对评测结果进行打分和裁判。

**Acceptance Criteria:**
- [ ] 管理员可在后台看到 judge model 列表，至少包含名称、base URL、model name、provider type、temperature、max tokens、timeout、状态、描述
- [ ] 管理员可通过表单创建新的 judge model
- [ ] 创建表单支持填写 `name`、`base_url`、`model_name`、`api_key`、`provider_type`、`temperature`、`max_tokens`、`timeout`、`description`
- [ ] 管理员可编辑已有 judge model 的可编辑字段
- [ ] 管理员可停用 judge model，停用后不可被新的评测配置引用
- [ ] API key 在 UI 中不可明文回显
- [ ] 表单提交失败时显示明确错误信息
- [ ] Typecheck/lint passes
- [ ] Verify in browser using dev-browser skill

### US-003: 管理员创建与维护基础用户
**Description:** 作为平台管理员，我希望在系统内创建、查看、修改和禁用基础用户，这样我不需要直接改数据库来维护可登录账号。

**Acceptance Criteria:**
- [ ] 管理员可查看用户列表，至少包含邮箱、角色、状态、tenant 归属（如有）和创建时间
- [ ] 管理员可创建用户，至少支持填写邮箱、初始密码、角色
- [ ] 角色至少支持 `platform_admin` 和 `member`
- [ ] 管理员可修改用户角色和状态
- [ ] 管理员可禁用用户，禁用后该用户无法继续登录
- [ ] 不允许创建重复邮箱用户
- [ ] 所有用户管理接口均要求平台管理员权限
- [ ] Typecheck/lint passes
- [ ] Verify in browser using dev-browser skill

### US-004: 用户创建并编辑 Eval Config
**Description:** 作为已登录用户，我希望通过 UI 创建和编辑评测配置，这样我可以定义要评测的目标模型、裁判模型、指标和运行参数。

**Acceptance Criteria:**
- [ ] 用户可在 Eval Config 页面看到配置列表和“新建配置”入口
- [ ] 创建表单至少支持填写 `project_id`、`name`、`target_id`、`judge_model_id`、`metrics`、`metric_thresholds`、`concurrency`、`timeout_per_sample`
- [ ] `target_id` 只能从 active 的 target model 中选择
- [ ] `judge_model_id` 只能从 active 的 judge model 中选择
- [ ] 用户可编辑已有 Eval Config
- [ ] 表单提交失败时显示后端返回的明确错误信息
- [ ] Typecheck/lint passes
- [ ] Verify in browser using dev-browser skill

### US-005: 用户从 UI 发起一次评测
**Description:** 作为已登录用户，我希望从 UI 选择评测配置和数据集版本并发起评测，这样我可以不借助手工 API 完成一次评测执行。

**Acceptance Criteria:**
- [ ] Evaluations 页面提供“发起评测”入口
- [ ] 发起评测表单至少支持选择 `config_id` 和 `dataset_version_id`
- [ ] 提交前校验必填项未空缺
- [ ] 提交成功后跳转到运行列表或结果页，并能看到新任务状态
- [ ] 若后端返回 `Config not found`、`Dataset version not found`、`Target model is inactive`、`Judge model is inactive` 或 schema 兼容性错误，UI 必须明确展示错误
- [ ] Typecheck/lint passes
- [ ] Verify in browser using dev-browser skill

### US-006: 用户查看评测运行状态与结果
**Description:** 作为已登录用户，我希望看到评测运行状态、结果摘要和样本级结果，这样我可以判断评测是否成功并分析结果。

**Acceptance Criteria:**
- [ ] 运行列表页可看到状态、开始时间、样本数、操作入口
- [ ] 对 `queued`、`pending`、`running` 状态的任务可继续轮询刷新
- [ ] 结果页可展示 summary metrics、样本结果、错误信息
- [ ] 当评测失败时，错误信息在结果页可见
- [ ] Typecheck/lint passes
- [ ] Verify in browser using dev-browser skill

### US-007: 系统在前置资源缺失时给出可执行指引
**Description:** 作为已登录用户，我希望在缺少模型、数据集版本或评测配置时看到明确提示，这样我知道下一步该补什么，而不是卡在无意义的报错里。

**Acceptance Criteria:**
- [ ] 当系统没有 active target model 时，相关页面显示“请先配置 Target Model”类型提示
- [ ] 当系统没有 active judge model 时，相关页面显示“请先配置 Judge Model”类型提示
- [ ] 当没有可用 Eval Config 时，Evaluations 页面显示“请先创建评测配置”类型提示
- [ ] 当没有可用 dataset version 时，发起评测入口显示“请先上传数据集版本”类型提示
- [ ] 提示文案包含明确跳转入口或下一步建议
- [ ] Typecheck/lint passes
- [ ] Verify in browser using dev-browser skill

---

## 4. Functional Requirements

- FR-1: 系统必须提供 Target Model 的列表、创建、编辑、停用能力。
- FR-2: 系统必须提供 Judge Model 的列表、创建、编辑、停用能力。
- FR-3: Target Model 和 Judge Model 的新增与编辑必须通过前端表单完成，不允许仅依赖数据库手工录入。
- FR-4: 模型相关敏感字段（如 API key）必须在后端继续使用现有加密机制存储，前端不得明文回显。
- FR-5: 系统必须提供基础用户管理能力，至少支持平台管理员创建用户、修改角色、修改状态、禁用用户。
- FR-6: 所有用户管理相关接口必须要求 `platform_admin` 权限。
- FR-7: 系统必须提供 Eval Config 的列表、创建、编辑能力。
- FR-8: Eval Config 创建与编辑时，Target Model 和 Judge Model 必须来自当前 active 资源集合。
- FR-9: 系统必须提供从 UI 发起评测的入口，并允许用户选择 Eval Config 与 Dataset Version。
- FR-10: 发起评测时，若后端返回前置资源缺失或状态错误，前端必须展示明确错误信息。
- FR-11: 系统必须保留现有评测结果页和运行状态页能力，并确保新流程与其兼容。
- FR-12: 当关键前置资源缺失时，系统必须在相关页面显示引导提示，而不是只显示空列表。
- FR-13: 本次功能必须以“管理员无需改数据库即可从 UI 跑通一次完整评测”为验收基线。

---

## 5. Non-Goals (Out of Scope)

- 不做复杂 RBAC 体系，角色先限定为基础版本（如 `platform_admin`、`member`）
- 不做邀请邮件、密码找回、单点登录等完整账号体系增强
- 不做项目级精细权限矩阵
- 不做模型连通性自动探测或健康检查系统
- 不做批量导入用户
- 不做高级审计日志、操作留痕、审批流
- 不做评测配置模板市场、配置复用系统或版本比对高级能力
- 不做评测任务调度系统重构，不处理当前内存队列持久化问题

---

## 6. Design Considerations

- 优先复用现有 `AdminPage`、`EvalConfigsPage`、`EvaluationsPage` 页面，而不是一次性引入新的复杂信息架构
- Admin 页面建议拆分为多个清晰区块或标签页：
  - 平台设置
  - Target Models
  - Judge Models
  - Users
- 列表页不应只显示空表格，空状态需要告诉用户“为什么为空”和“下一步去哪里”
- 创建/编辑操作优先使用页内表单或弹窗表单，避免为了最小版本引入过多路由复杂度
- 删除/停用操作应使用确认交互，避免误操作
- 对于后端已返回的明确错误，应在 UI 中原样或经过简单转译后展示给用户

---

## 7. Technical Considerations

- 现有后端已提供以下资源接口，可优先复用：
  - `/api/models`
  - `/api/judge-models`
  - `/api/tenants`
  - `/api/eval-configs`
  - `/api/evaluations`
  - `/api/admin/settings`
- 用户管理 API 当前大概率缺失，需要新增后端接口及前端 client
- 模型与 judge model 的 API key 已有加密逻辑，新增 UI 时必须兼容现有加密/更新方式
- 评测执行依赖 `EvaluationConfig`、`DatasetVersion`、`ModelEndpoint`、`JudgeModel`、`PlatformSettings`
- 发起评测时，后端已存在资源状态校验，前端应围绕这些校验补齐可理解的交互，而不是绕过后端约束
- 现有评测执行队列使用内存队列，重启后队列丢失的问题本次不处理，但 PRD 应注明该限制仍然存在
- 对于 UI 故障排查，应优先展示后端 `detail` 字段，减少“静默失败”

---

## 8. Success Metrics

- 平台管理员可以在不改数据库的前提下，从 UI 完成 target model 和 judge model 配置
- 平台管理员可以在不改数据库的前提下，从 UI 创建至少一个基础用户
- 用户可以从 UI 创建至少一个 Eval Config
- 用户可以从 UI 发起至少一次评测并进入结果页
- 当关键前置资源缺失时，用户能在 10 秒内理解下一步该去哪里配置
- 管理员首次从登录到成功发起一次评测的操作路径不超过 6 个主要步骤

---

## 9. Open Questions

- 用户创建后是否需要立即支持 tenant 绑定，还是最小版本先允许为空/默认值？
- 平台管理员创建用户时，是否需要强制设置 tenant，还是允许后续再关联项目成员关系？
- Eval Config 页面是否需要同时支持删除，还是最小版本先提供创建和编辑即可？
- Datasets 页面是否已具备足够的后端上传能力供最小版本直接接 UI，还是还需要额外补充交互与接口校验？
- 发起评测的入口应放在 Evaluations 页面内，还是从 Eval Config / Dataset 页面跳转更符合当前信息架构？

---

## Appendix: Recommended MVP Sequence

建议按以下顺序实施，以最快打通主流程：

1. 补模型管理 UI（Target + Judge）
2. 补基础用户管理 API 与 UI
3. 补 Eval Config 创建/编辑 UI
4. 补发起评测入口
5. 补关键空状态与错误提示

这样可以在最短时间内达成本 PRD 的核心目标：

**管理员无需改数据库，仅通过 UI 完成关键配置，并成功跑通一次完整评测。**
