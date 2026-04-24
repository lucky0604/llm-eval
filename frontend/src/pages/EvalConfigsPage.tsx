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
      setError(e?.message ?? 'Failed to load configs')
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
    if (!form.name) { setFormError('Name is required'); return }
    if (!form.target_id) { setFormError('Target model is required'); return }
    if (!form.judge_model_id) { setFormError('Judge model is required'); return }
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
      setFormError(e?.message ?? 'Failed to save config')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this eval config?')) return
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
        <h1 className="text-xl font-semibold">Eval Configs (Scored Mode)</h1>
        <button onClick={openCreate} className="inline-flex items-center gap-2 px-3 py-2 rounded-md bg-blue-600 text-white text-sm">
          <Plus className="w-4 h-4" /> New Config
        </button>
      </div>
      <p className="text-sm text-muted-foreground">Eval configs are for scored evaluations only (with judge model metrics). If you just want to test a model quickly, use a Basic Run from the Evaluations page.</p>

      <div className="flex items-center gap-4 text-sm text-gray-700">
        <span>Project</span>
        <select
          className="border rounded px-2 py-1 bg-white"
          value={projectId ?? ''}
          onChange={(e) => setProjectId(e.target.value || undefined)}
        >
          <option value="">All Projects</option>
          {projectsList.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name ?? p.id}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <p className="text-sm text-gray-600">Loading configs…</p>
      ) : error ? (
        <p className="text-sm text-red-600">{error}</p>
      ) : configs.length === 0 ? (
        <p className="text-sm text-gray-600">No evaluation configs. Please create one first.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead>
              <tr>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">Name</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">Target Model</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">Judge</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">Metrics</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">Concurrency</th>
                <th className="px-4 py-2 text-left text-sm font-semibold text-gray-500">Actions</th>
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
                        <Pencil className="w-4 h-4 mr-1" /> Edit
                      </button>
                      <button className="inline-flex items-center px-2 py-1 rounded border text-sm hover:bg-gray-100 text-red-600" onClick={() => handleDelete(c.id)}>
                        <Trash2 className="w-4 h-4 mr-1" /> Delete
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
            <Dialog.Title className="text-lg font-semibold mb-2">{editing ? 'Edit Config' : 'New Config'}</Dialog.Title>
            {formError && <p className="text-sm text-red-600 mb-2">{formError}</p>}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="col-span-1">
                <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
                <input className="w-full border rounded px-2 py-1" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Target Model</label>
                <select className="w-full border rounded px-2 py-1" value={form.target_id} onChange={(e) => setForm({ ...form, target_id: e.target.value })}>
                  <option value="">Select model</option>
                  {modelsList.map((m) => (
                    <option key={m.id} value={m.id}>{m.name ?? m.id}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Judge Model</label>
                <select className="w-full border rounded px-2 py-1" value={form.judge_model_id} onChange={(e) => setForm({ ...form, judge_model_id: e.target.value })}>
                  <option value="">Select judge</option>
                  {judgeModelsList.map((m) => (
                    <option key={m.id} value={m.id}>{m.name ?? m.id}</option>
                  ))}
                </select>
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Metrics</label>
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
                  <label className="block text-sm font-medium text-gray-700 mb-1">Threshold for {m}</label>
                  <input type="number" step={0.1} className="w-full border rounded px-2 py-1" value={form.metric_thresholds[m] ?? 0.5} onChange={(e) => setThreshold(m, Number(e.target.value))} />
                </div>
              ))}
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Concurrency</label>
                <input type="number" className="w-full border rounded px-2 py-1" value={form.concurrency} onChange={(e) => setForm({ ...form, concurrency: Number(e.target.value) })} />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Timeout per sample (s)</label>
                <input type="number" className="w-full border rounded px-2 py-1" value={form.timeout_per_sample} onChange={(e) => setForm({ ...form, timeout_per_sample: Number(e.target.value) })} />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Project</label>
                <select className="w-full border rounded px-2 py-1" value={form.project_id ?? projectId} onChange={(e) => setForm({ ...form, project_id: e.target.value })}>
                  <option value="">Select project</option>
                  {projectsList.map((p) => (
                    <option key={p.id} value={p.id}>{p.name ?? p.id}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-2 mt-4">
              <Dialog.Close asChild>
                <button className="px-4 py-2 text-sm border rounded-md">Cancel</button>
              </Dialog.Close>
              <button onClick={handleCreateOrUpdate} className="px-4 py-2 text-sm bg-blue-600 text-white rounded-md" disabled={saving}>
                {saving ? 'Saving…' : editing ? 'Update' : 'Create'}
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  )
}
