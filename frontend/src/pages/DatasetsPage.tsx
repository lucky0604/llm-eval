import { useEffect, useState } from 'react'
import { datasets as datasetsApi } from '../api/client'

export default function DatasetsPage() {
  const [items, setItems] = useState<any[]>([])
  const [projectId, setProjectId] = useState('')

  useEffect(() => {
    datasetsApi.list(projectId || undefined).then(setItems).catch(() => {})
  }, [projectId])

  return (
    <div>
      <h2 className="text-2xl font-bold mb-4">Datasets</h2>
      <input placeholder="Filter by project ID" value={projectId} onChange={e => setProjectId(e.target.value)}
        className="mb-4 px-3 py-2 border rounded-md w-80" />
      <table className="w-full border-collapse">
        <thead>
          <tr className="border-b text-left">
            <th className="p-2">Name</th><th className="p-2">Schema</th><th className="p-2">Versions</th>
          </tr>
        </thead>
        <tbody>
          {items.map(d => (
            <tr key={d.id} className="border-b hover:bg-accent">
              <td className="p-2">{d.name}</td>
              <td className="p-2"><span className="px-2 py-0.5 bg-secondary rounded text-xs">{d.schema_type}</span></td>
              <td className="p-2">{d.latest_version_id ? 'Yes' : 'None'}</td>
            </tr>
          ))}
          {items.length === 0 && <tr><td colSpan={3} className="p-4 text-center text-muted-foreground">No datasets</td></tr>}
        </tbody>
      </table>
    </div>
  )
}
