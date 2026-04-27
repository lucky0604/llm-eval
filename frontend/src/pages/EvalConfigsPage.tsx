import { useEffect, useMemo, useState } from 'react'
import * as Dialog from '@radix-ui/react-dialog'
import { Plus, Pencil, Trash2 } from 'lucide-react'
import { evalConfigs, models, judgeModels, projects } from '../api/client'

type EvalConfigOut = {
  id: string
  tenant_id: string
  project_id: string
  name: string
  target_id: string
  metrics: string[]
  metric_thresholds: Record<string, number>
  judge_model_id: string
  concurrency: number
  timeout_per_sample: number
}

type ConfigFormData = {
  id?: string
  name: string
  target_id: string
  metrics: string[]
  metric_thresholds: Record<string, number>
  judge_model_id: string
  concurrency: number
  timeout_per_sample: number
  project_id?: string
}

export default function EvalConfigsPage() {
  const [projectId, setProjectId] = useState<string | undefined>(undefined)
  const [projectsList, setProjectsList] = useState<any[]>([])
  const [configs, setConfigs] = useState<EvalConfigOut[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string>('')

  // Create/Edit dialog state
  const [openDialog, setOpenDialog] = useState(false)
  const [editing, setEditing] = useState<boolean>(false)
  const [form, setForm] = useState<ConfigFormData>({
    name: '',
    target_id: '',
    metrics: [],
    metric_thresholds: {},
    judge_model_id: '',
    concurrency: 5,
    timeout_per_sample: 30,
  })
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState<string>('')

  // Lookup helpers
  const [modelsList, setModelsList] = useState<any[]>([])
  const [judgeModelsList, setJudgeModelsList] = useState<any[]>([])

  // Load initial data
  useEffect(() => {
    loadProjects()
  }, [])

  useEffect(() => {
    refreshConfigs()
  }, [projectId])

  const loadProjects = async () => {
    try {
      const list = await projects.list()
      setProjectsList(list ?? [])
      if (!projectId && (list ?? []).length > 0) {
        setProjectId(list[0].id)
      }
    } catch {
      setProjectsList([])
    }
  }

  const refreshConfigs = async () => {
    try {
      setLoading(true)
      const list = await evalConfigs.list(projectId)
      setConfigs(list ?? [])
      setError('')
    } catch (e: any) {
      setError(e?.message ?? '加载配置失败')
    } finally {
      setLoading(false)
    }
  }

  const openCreate = () => {
    setEditing(false)
    setForm({
      name: '',
      target_id: '',
      metrics: [],
      metric_thresholds: {},
      judge_model_id: '',
      concurrency: 5,
      timeout_per_sample: 30,
    } as ConfigFormData)
    setFormError('')
    setOpenDialog(true)
  }

  const openEdit = async (id: string) => {
    try {
      const data: any = await evalConfigs.get(id)
      setEditing(true)
      const parsed: ConfigFormData = {
        id,
        name: data.name ?? '',
        target_id: data.target_id ?? '',
        metrics: data.metrics ?? [],
        metric_thresholds: data.metric_thresholds ?? {},
        judge_model_id: data.judge_model_id ?? '',
        concurrency: data.concurrency ?? 5,
        timeout_per_sample: data.timeout_per_sample ?? 30,
        project_id: data.project_id,
      }
      setForm(parsed)
      setOpenDialog(true)
    } catch {
      // ignore
    }
  }

  const handleCreateOrUpdate = async () => {
    if (!form.name) { setFormError('名称为必填项'); return }
    if (!form.target_id) { setFormError('目标模型为必填项'); return }
    if (!form.judge_model_id) { setFormError('评判模型为必填项'); return }
    const payload: any = {
      name: form.name,
      target_id: form.target_id,
      metrics: form.metrics,
      metric_thresholds: form.metric_thresholds,
      judge_model_id: form.judge_model_id,
      concurrency: form.concurrency,
      timeout_per_sample: form.timeout_per_sample,
      project_id: form.project_id ?? projectId,
    }
    try {
      setSaving(true)
      if (editing && form.id) {
        await evalConfigs.update(form.id, payload)
      } else {
        await evalConfigs.create(payload as any)
      }
      setOpenDialog(false)
      await refreshConfigs()
      setFormError('')
    } catch (e: any) {
      setFormError(e?.message ?? '保存配置失败')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('确定删除此评估配置？')) return
    try {
      await evalConfigs.delete(id)
      await refreshConfigs()
    } catch {
      // ignore
    }
  }

  // Lazy load model lists
  useEffect(() => {
    const load = async () => {
      try {
        const m = await models.list()
        setModelsList(m ?? [])
      } catch {
        setModelsList([])
      }
      try {
        const j = await judgeModels.list()
        setJudgeModelsList(j ?? [])
      } catch {
        setJudgeModelsList([])
      }
    }
    load()
  }, [])

  // Metrics options
  const availableMetrics = useMemo(
    () => [
      'answer_relevancy',
      'faithfulness',
      'contextual_precision',
      'contextual_recall',
      'contextual_relevancy',
      'hallucination',
      'bias',
      'toxicity',
    ],
    []
  )

  const onMetricToggle = (m: string) => {
    const has = form.metrics.includes(m)
    const nextMetrics = has ? form.metrics.filter((x) => x !== m) : [...form.metrics, m]
    const nextThresholds = { ...form.metric_thresholds }
    if (!has) nextThresholds[m] = 0.5
    else delete nextThresholds[m]
    setForm({ ...form, metrics: nextMetrics, metric_thresholds: nextThresholds })
  }

  const setThreshold = (metric: string, value: number) => {
    setForm({ ...form, metric_thresholds: { ...form.metric_thresholds, [metric]: value } })
  }

  return (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">评估配置 (评分模式)</h1>
        <button onClick={openCreate} className="inline-flex items-center gap-2 px-3 py-2 rounded-md bg-blue-600 text-white text-sm">
          <Plus className="w-4 h-4" /> 新建配置
        </button>
      </div>
      <p className="text-sm text-muted-foreground">评估配置仅用于评分评估（需搭配评判模型指标）。如需快速测试模型，请使用评估任务页的「基础运行」。</p>

      <div className="flex items-center gap-4 text-sm text-gray-700">
        <span>项目</span>
        <select
          className="border rounded px-2 py-1 bg-white"
          value={projectId ?? ''}
          onChange={(e) => setProjectId(e.target.value || undefined)}
        >
          <option value="">全部项目</option>
          {projectsList.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name ?? p.id}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <p className="text-sm text-gray-600">加载配置中…</p>
      ) : error ? (
        <p className="text-sm text-red-600">{error}</p>
      ) : configs.length === 0 ? (
        <p className="text-sm text-gray-600">暂无评估配置，请先创建。</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead>
              <tr>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">名称</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">目标模型</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">评判模型</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">指标</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">并发数</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {configs.map((c) => {
                const target = modelsList.find((m: any) => m.id === c.target_id)
                const judge = judgeModelsList.find((j: any) => j.id === c.judge_model_id)
                return (
                  <tr key={c.id} className="border-b hover:bg-gray-50">
                    <td className="px-4 py-2 text-sm text-gray-900">{c.name}</td>
                    <td className="px-4 py-2 text-sm text-gray-700">{target?.name ?? c.target_id}</td>
                    <td className="px-4 py-2 text-sm text-gray-700">{judge?.name ?? c.judge_model_id}</td>
                    <td className="px-4 py-2 text-sm text-gray-700">{c.metrics?.join(', ')}</td>
                    <td className="px-4 py-2 text-sm text-gray-700">{c.concurrency}</td>
                    <td className="px-4 py-2 space-x-2">
                      <button className="inline-flex items-center px-2 py-1 rounded border text-sm hover:bg-gray-100" onClick={() => openEdit(c.id)}>
                        <Pencil className="w-4 h-4 mr-1" /> 编辑
                      </button>
                      <button className="inline-flex items-center px-2 py-1 rounded border text-sm hover:bg-gray-100 text-red-600" onClick={() => handleDelete(c.id)}>
                        <Trash2 className="w-4 h-4 mr-1" /> 删除
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      <Dialog.Root open={openDialog} onOpenChange={setOpenDialog}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/50" />
          <Dialog.Content className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-background p-6 rounded-lg shadow-lg w-full max-w-lg max-h-[90vh] overflow-y-auto">
            <Dialog.Title className="text-lg font-semibold mb-2">{editing ? '编辑配置' : '新建配置'}</Dialog.Title>
            {formError && <p className="text-sm text-red-600 mb-2">{formError}</p>}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="col-span-1">
                <label className="block text-sm font-medium text-gray-700 mb-1">名称</label>
                <input className="w-full border rounded px-2 py-1" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">目标模型</label>
                <select className="w-full border rounded px-2 py-1" value={form.target_id} onChange={(e) => setForm({ ...form, target_id: e.target.value })}>
                  <option value="">选择模型</option>
                  {modelsList.map((m) => (
                    <option key={m.id} value={m.id}>{m.name ?? m.id}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">评判模型</label>
                <select className="w-full border rounded px-2 py-1" value={form.judge_model_id} onChange={(e) => setForm({ ...form, judge_model_id: e.target.value })}>
                  <option value="">选择评判模型</option>
                  {judgeModelsList.map((m) => (
                    <option key={m.id} value={m.id}>{m.name ?? m.id}</option>
                  ))}
                </select>
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">指标</label>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                  {availableMetrics.map((m) => (
                    <label key={m} className="flex items-center gap-2 text-sm">
                      <input type="checkbox" checked={form.metrics.includes(m)} onChange={() => onMetricToggle(m)} />
                      <span className="capitalize">{m}</span>
                    </label>
                  ))}
                </div>
              </div>
              {form.metrics.map((m) => (
                <div key={m} className="md:col-span-1">
                  <label className="block text-sm font-medium text-gray-700 mb-1">{m} 阈值</label>
                  <input type="number" step={0.1} className="w-full border rounded px-2 py-1" value={form.metric_thresholds[m] ?? 0.5} onChange={(e) => setThreshold(m, Number(e.target.value))} />
                </div>
              ))}
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">并发数</label>
                <input type="number" className="w-full border rounded px-2 py-1" value={form.concurrency} onChange={(e) => setForm({ ...form, concurrency: Number(e.target.value) })} />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">单样本超时 (秒)</label>
                <input type="number" className="w-full border rounded px-2 py-1" value={form.timeout_per_sample} onChange={(e) => setForm({ ...form, timeout_per_sample: Number(e.target.value) })} />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">项目</label>
                <select className="w-full border rounded px-2 py-1" value={form.project_id ?? projectId} onChange={(e) => setForm({ ...form, project_id: e.target.value })}>
                  <option value="">选择项目</option>
                  {projectsList.map((p) => (
                    <option key={p.id} value={p.id}>{p.name ?? p.id}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-2 mt-4">
              <Dialog.Close asChild>
                <button className="px-4 py-2 text-sm border rounded-md">取消</button>
              </Dialog.Close>
              <button onClick={handleCreateOrUpdate} className="px-4 py-2 text-sm bg-blue-600 text-white rounded-md" disabled={saving}>
                {saving ? '保存中…' : editing ? '更新' : '创建'}
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  )
}
