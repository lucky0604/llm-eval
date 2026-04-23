import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { evaluations } from '../api/client'

export default function ResultsPage() {
  const { id } = useParams<{ id: string }>()
  const [run, setRun] = useState<any>(null)
  const [samples, setSamples] = useState<any[]>([])
  const [metrics, setMetrics] = useState<any>({})

  useEffect(() => {
    if (!id) return
    evaluations.get(id).then(setRun).catch(() => {})
    evaluations.metrics(id).then(setMetrics).catch(() => {})
    evaluations.samples(id).then(setSamples).catch(() => {})
    const interval = setInterval(() => {
      evaluations.get(id).then(r => { setRun(r); if (!['running', 'pending', 'queued'].includes(r.status)) clearInterval(interval) }).catch(() => {})
    }, 5000)
    return () => clearInterval(interval)
  }, [id])

  if (!run) return <div>Loading...</div>

  return (
    <div>
      <h2 className="text-2xl font-bold mb-4">Evaluation Result</h2>

      <div className="grid grid-cols-4 gap-4 mb-6">
        <div className="p-4 border rounded"><p className="text-sm text-muted-foreground">Status</p><p className="font-bold">{run.status}</p></div>
        <div className="p-4 border rounded"><p className="text-sm text-muted-foreground">Total</p><p className="font-bold">{run.total_samples ?? '-'}</p></div>
        <div className="p-4 border rounded"><p className="text-sm text-muted-foreground">Succeeded</p><p className="font-bold">{run.succeeded_samples ?? '-'}</p></div>
        <div className="p-4 border rounded"><p className="text-sm text-muted-foreground">Failed</p><p className="font-bold text-destructive">{run.failed_samples ?? '-'}</p></div>
      </div>

      {metrics && Object.keys(metrics).length > 0 && (
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-2">Metrics</h3>
          <table className="w-full border-collapse">
            <thead>
              <tr className="border-b text-left">
                <th className="p-2">Metric</th><th className="p-2">Mean</th><th className="p-2">P50</th><th className="p-2">Min</th><th className="p-2">Threshold</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(metrics).map(([name, data]: [string, any]) => (
                <tr key={name} className="border-b">
                  <td className="p-2">{name}</td>
                  <td className="p-2">{data.mean}</td>
                  <td className="p-2">{data.p50}</td>
                  <td className="p-2">{data.min}</td>
                  <td className="p-2">{data.passed_threshold === true ? 'Pass' : data.passed_threshold === false ? 'Fail' : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {run.error_message && (
        <div className="mb-6 p-4 border border-destructive rounded bg-destructive/10">
          <p className="font-semibold text-destructive">Error</p>
          <p className="text-sm mt-1">{run.error_message}</p>
        </div>
      )}

      <div>
        <h3 className="text-lg font-semibold mb-2">Samples</h3>
        <div className="space-y-2">
          {samples.map(s => (
            <details key={s.id} className="border rounded p-2">
              <summary className="cursor-pointer text-sm font-medium">Sample {s.sample_index}: {s.input.slice(0, 80)}...</summary>
              <div className="mt-2 text-sm space-y-1 pl-4">
                <p><strong>Input:</strong> {s.input}</p>
                <p><strong>Output:</strong> {s.actual_output}</p>
                {s.expected_output && <p><strong>Expected:</strong> {s.expected_output}</p>}
                <p><strong>Scores:</strong> {JSON.stringify(s.metric_scores)}</p>
                {s.judge_reasons && <p><strong>Reasons:</strong> {JSON.stringify(s.judge_reasons)}</p>}
                {s.error && <p className="text-destructive"><strong>Error:</strong> {s.error}</p>}
              </div>
            </details>
          ))}
        </div>
      </div>
    </div>
  )
}
