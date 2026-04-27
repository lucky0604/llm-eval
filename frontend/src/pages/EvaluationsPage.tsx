import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus } from 'lucide-react'
import * as Dialog from '@radix-ui/react-dialog'
import { evaluations, evalConfigs, datasets, models, judgeModels, projects as projectsApi } from '../api/client'

const statusColors: Record<string, string> = {
  succeeded: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
  running: 'bg-blue-100 text-blue-800',
  pending: 'bg-yellow-100 text-yellow-800',
  queued: 'bg-gray-100 text-gray-800',
  cancelled: 'bg-gray-100 text-gray-600',
}

interface EvalRun { id: string; mode: string; status: string; started_at: string | null; total_samples: number | null; succeeded_samples: number | null }

export default function EvaluationsPage() {
  const [items, setItems] = useState<EvalRun[]>([])
  const [loading, setLoading] = useState(false)

  const [openLaunch, setOpenLaunch] = useState(false)
  const [mode, setMode] = useState<'basic' | 'scored'>('basic')

  const [projectList, setProjectList] = useState<any[]>([])
  const [configOptions, setConfigOptions] = useState<any[]>([])
  const [datasetOptions, setDatasetOptions] = useState<any[]>([])
  const [modelList, setModelList] = useState<any[]>([])
  const [hasJudges, setHasJudges] = useState(true)

  const [selectedProject, setSelectedProject] = useState('')
  const [selectedConfig, setSelectedConfig] = useState('')
  const [selectedTarget, setSelectedTarget] = useState('')
  const [selectedDataset, setSelectedDataset] = useState('')
  const [datasetVersions, setDatasetVersions] = useState<any[]>([])
  const [selectedVersion, setSelectedVersion] = useState('')
  const [launching, setLaunching] = useState(false)
  const [launchError, setLaunchError] = useState('')

  useEffect(() => {
    loadEvaluations()
    const t = setInterval(loadEvaluations, 5000)
    return () => clearInterval(t)
  }, [])

  const loadEvaluations = async () => {
    setLoading(true)
    try { const list = await evaluations.list(); setItems(list ?? []) } catch { }
    finally { setLoading(false) }
  }

  const onOpenLaunch = async () => {
    setLaunchError(''); setSelectedProject(''); setSelectedConfig(''); setSelectedTarget('')
    setSelectedDataset(''); setSelectedVersion(''); setDatasetVersions([])
    const [projs, configs, ds, m, j] = await Promise.all([
      projectsApi.list().catch(() => []),
      evalConfigs.list().catch(() => []),
      datasets.list().catch(() => []),
      models.list('all').catch(() => []),
      judgeModels.list('all').catch(() => []),
    ])
    setProjectList(projs); setConfigOptions(configs); setDatasetOptions(ds)
    setModelList(m.filter((x: any) => x.status === 'active')); setHasJudges(j.some((x: any) => x.status === 'active'))
    setOpenLaunch(true)
  }

  useEffect(() => {
    if (!selectedDataset) { setDatasetVersions([]); return }
    datasets.listVersions(selectedDataset).then(vs => setDatasetVersions(vs ?? [])).catch(() => setDatasetVersions([]))
  }, [selectedDataset])

  const handleLaunch = async () => {
    if (!selectedVersion) { setLaunchError('请选择数据集版本'); return }
    setLaunching(true); setLaunchError('')
    try {
      if (mode === 'basic') {
        if (!selectedProject || !selectedTarget) { setLaunchError('请选择项目和目标模型'); setLaunching(false); return }
        await evaluations.createBasic(selectedProject, selectedTarget, selectedVersion)
      } else {
        if (!selectedConfig) { setLaunchError('请选择评估配置'); setLaunching(false); return }
        await evaluations.create(selectedConfig, selectedVersion)
      }
      setOpenLaunch(false)
      loadEvaluations()
    } catch (e: any) {
      setLaunchError(e?.message || '启动评估失败')
    } finally { setLaunching(false) }
  }

  const canLaunch = mode === 'basic'
    ? !!selectedProject && !!selectedTarget && !!selectedVersion
    : !!selectedConfig && !!selectedVersion

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-2xl font-bold">评估任务</h2>
        <button onClick={onOpenLaunch} className="inline-flex items-center gap-1 px-3 py-2 text-sm bg-primary text-primary-foreground rounded-md">
          <Plus size={16} /> 新建评估
        </button>
      </div>

      {loading && items.length === 0 ? <p className="text-sm text-muted-foreground">加载中...</p> : (
        <table className="w-full border-collapse">
          <thead><tr className="border-b text-left">
            <th className="p-2">模式</th><th className="p-2">状态</th><th className="p-2">启动时间</th><th className="p-2">样本</th><th className="p-2">操作</th>
          </tr></thead>
          <tbody>
            {items.map(e => (
              <tr key={e.id} className="border-b hover:bg-accent">
                 <td className="p-2"><span className={`px-2 py-0.5 rounded text-xs ${e.mode === 'basic' ? 'bg-blue-50 text-blue-700' : 'bg-purple-50 text-purple-700'}`}>{e.mode === 'basic' ? '基础运行' : '评分评估'}</span></td>
                 <td className="p-2"><span className={`px-2 py-0.5 rounded text-xs ${statusColors[e.status] || 'bg-gray-100'}`}>{e.status === 'succeeded' ? '已完成' : e.status === 'failed' ? '失败' : e.status === 'running' ? '运行中' : e.status === 'pending' ? '等待中' : e.status === 'queued' ? '排队中' : e.status === 'cancelled' ? '已取消' : e.status}</span></td>
                <td className="p-2 text-sm">{e.started_at ? new Date(e.started_at).toLocaleString() : '-'}</td>
                <td className="p-2 text-sm">{e.succeeded_samples ?? '-'}/{e.total_samples ?? '-'}</td>
                <td className="p-2">
                  <Link to={`/evaluations/${e.id}`} className="text-primary hover:underline text-sm">查看</Link>
                  {['running', 'pending', 'queued'].includes(e.status) && (
                    <button onClick={() => evaluations.cancel(e.id)} className="ml-2 text-destructive hover:underline text-sm">取消</button>
                  )}
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan={5} className="p-4 text-center text-muted-foreground">暂无评估任务，点击「新建评估」开始。</td></tr>}
          </tbody>
        </table>
      )}

      <Dialog.Root open={openLaunch} onOpenChange={setOpenLaunch}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/50" />
          <Dialog.Content className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-background p-6 rounded-lg shadow-lg w-full max-w-lg max-h-[90vh] overflow-y-auto">
            <Dialog.Title className="text-lg font-semibold mb-4">启动评估</Dialog.Title>
            {launchError && <div className="p-3 mb-3 bg-red-50 border border-red-200 rounded-md text-sm text-red-700">{launchError}</div>}

            <div className="flex gap-2 mb-4">
              <button onClick={() => setMode('basic')}
                className={`flex-1 px-3 py-2 text-sm rounded-md border ${mode === 'basic' ? 'bg-primary text-primary-foreground' : 'hover:bg-accent'}`}>
                基础运行
              </button>
              <button onClick={() => setMode('scored')}
                className={`flex-1 px-3 py-2 text-sm rounded-md border ${mode === 'scored' ? 'bg-primary text-primary-foreground' : 'hover:bg-accent'}`}>
                评分评估
              </button>
            </div>

            <p className="text-xs text-muted-foreground mb-4">
              {mode === 'basic'
                ? '基础运行将目标模型与数据集进行测试，无需评判模型或评估配置。'
                : '评分评估使用评判模型计算指标，需要搭配含评判模型的评估配置。'}
            </p>

            {mode === 'scored' && !hasJudges && (
              <div className="p-3 mb-3 bg-yellow-50 border border-yellow-200 rounded-md text-sm text-yellow-800">
                未找到活跃的评判模型。评分评估需要评判模型，请在管理页添加，或使用基础运行。
              </div>
            )}
            {mode === 'scored' && configOptions.length === 0 && (
              <div className="p-3 mb-3 bg-yellow-50 border border-yellow-200 rounded-md text-sm text-yellow-800">
                未找到评估配置，请先在评估配置页创建。
              </div>
            )}
            {modelList.length === 0 && (
              <div className="p-3 mb-3 bg-yellow-50 border border-yellow-200 rounded-md text-sm text-yellow-800">
                未找到活跃的目标模型，请先在管理页添加。
              </div>
            )}

            <div className="space-y-4">
              {mode === 'basic' && (
                <>
                  <div>
                    <label className="block text-sm font-medium mb-1">项目</label>
                    <select className="w-full px-3 py-2 border rounded-md text-sm" value={selectedProject} onChange={e => setSelectedProject(e.target.value)}>
                      <option value="">选择项目</option>
                      {projectList.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                    </select>
                    {projectList.length === 0 && (
                      <p className="text-xs text-muted-foreground mt-1">暂无项目，<Link to="/projects" className="text-primary underline">请先创建</Link>。</p>
                    )}
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-1">目标模型</label>
                    <select className="w-full px-3 py-2 border rounded-md text-sm" value={selectedTarget} onChange={e => setSelectedTarget(e.target.value)}>
                      <option value="">选择目标模型</option>
                      {modelList.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
                    </select>
                  </div>
                </>
              )}
              {mode === 'scored' && (
                <div>
                  <label className="block text-sm font-medium mb-1">评估配置</label>
                  <select className="w-full px-3 py-2 border rounded-md text-sm" value={selectedConfig} onChange={e => { setSelectedConfig(e.target.value); setSelectedVersion('') }}>
                    <option value="">选择配置</option>
                    {configOptions.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
              )}
              <div>
                <label className="block text-sm font-medium mb-1">数据集</label>
                <select className="w-full px-3 py-2 border rounded-md text-sm" value={selectedDataset} onChange={e => { setSelectedDataset(e.target.value); setSelectedVersion('') }}>
                  <option value="">选择数据集</option>
                  {datasetOptions.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              </div>
              {selectedDataset && datasetVersions.length > 0 && (
                <div>
                  <label className="block text-sm font-medium mb-1">数据集版本</label>
                  <select className="w-full px-3 py-2 border rounded-md text-sm" value={selectedVersion} onChange={e => setSelectedVersion(e.target.value)}>
                    <option value="">选择版本</option>
                    {datasetVersions.map(v => <option key={v.id} value={v.id}>{v.version_label} ({v.row_count} 行)</option>)}
                  </select>
                </div>
              )}
              {selectedDataset && datasetVersions.length === 0 && (
                <p className="text-sm text-yellow-600">该数据集暂无版本，请先上传数据。</p>
              )}
            </div>

            <div className="flex justify-end gap-2 mt-6">
              <Dialog.Close asChild><button className="px-4 py-2 text-sm border rounded-md">取消</button></Dialog.Close>
              <button onClick={handleLaunch} disabled={launching || !canLaunch} className="px-4 py-2 text-sm bg-primary text-primary-foreground rounded-md disabled:opacity-50">
                {launching ? '启动中...' : '启动'}
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  )
}
