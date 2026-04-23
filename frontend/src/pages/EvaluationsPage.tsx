import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { evaluations } from '../api/client'

const statusColors: Record<string, string> = {
  succeeded: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
  running: 'bg-blue-100 text-blue-800',
  pending: 'bg-yellow-100 text-yellow-800',
  queued: 'bg-gray-100 text-gray-800',
  cancelled: 'bg-gray-100 text-gray-600',
}

export default function EvaluationsPage() {
  const [items, setItems] = useState<any[]>([])

  useEffect(() => {
    evaluations.list().then(setItems).catch(() => {})
    const interval = setInterval(() => evaluations.list().then(setItems).catch(() => {}), 5000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div>
      <h2 className="text-2xl font-bold mb-4">Evaluations</h2>
      <table className="w-full border-collapse">
        <thead>
          <tr className="border-b text-left">
            <th className="p-2">Status</th><th className="p-2">Started</th><th className="p-2">Samples</th><th className="p-2">Actions</th>
          </tr>
        </thead>
        <tbody>
          {items.map(e => (
            <tr key={e.id} className="border-b hover:bg-accent">
              <td className="p-2">
                <span className={`px-2 py-0.5 rounded text-xs ${statusColors[e.status] || 'bg-gray-100'}`}>{e.status}</span>
              </td>
              <td className="p-2 text-sm">{e.started_at ? new Date(e.started_at).toLocaleString() : '-'}</td>
              <td className="p-2 text-sm">{e.succeeded_samples ?? '-'}/{e.total_samples ?? '-'}</td>
              <td className="p-2">
                <Link to={`/evaluations/${e.id}`} className="text-primary hover:underline text-sm">View</Link>
                {['running', 'pending', 'queued'].includes(e.status) && (
                  <button onClick={() => evaluations.cancel(e.id)} className="ml-2 text-destructive hover:underline text-sm">Cancel</button>
                )}
              </td>
            </tr>
          ))}
          {items.length === 0 && <tr><td colSpan={4} className="p-4 text-center text-muted-foreground">No evaluations</td></tr>}
        </tbody>
      </table>
    </div>
  )
}
