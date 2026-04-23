import { useEffect, useState } from 'react'
import { evalConfigs, models, judgeModels } from '../api/client'

export default function EvalConfigsPage() {
  const [configs, setConfigs] = useState<any[]>([])
  const [modelList, setModelList] = useState<any[]>([])
  const [judgeList, setJudgeList] = useState<any[]>([])

  useEffect(() => {
    Promise.all([evalConfigs.list(), models.list(), judgeModels.list()])
      .then(([c, m, j]) => { setConfigs(c); setModelList(m); setJudgeList(j) })
      .catch(() => {})
  }, [])

  return (
    <div>
      <h2 className="text-2xl font-bold mb-4">Evaluation Configs</h2>
      <table className="w-full border-collapse">
        <thead>
          <tr className="border-b text-left">
            <th className="p-2">Name</th><th className="p-2">Target Model</th><th className="p-2">Judge</th><th className="p-2">Metrics</th><th className="p-2">Concurrency</th>
          </tr>
        </thead>
        <tbody>
          {configs.map(c => {
            const target = modelList.find((m: any) => m.id === c.target_id)
            const judge = judgeList.find((j: any) => j.id === c.judge_model_id)
            return (
              <tr key={c.id} className="border-b hover:bg-accent">
                <td className="p-2">{c.name}</td>
                <td className="p-2">{target?.name || c.target_id}</td>
                <td className="p-2">{judge?.name || c.judge_model_id}</td>
                <td className="p-2">{c.metrics?.join(', ')}</td>
                <td className="p-2">{c.concurrency}</td>
              </tr>
            )
          })}
          {configs.length === 0 && <tr><td colSpan={5} className="p-4 text-center text-muted-foreground">No configs</td></tr>}
        </tbody>
      </table>
    </div>
  )
}
