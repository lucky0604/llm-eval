import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { evaluations, datasets, evalConfigs } from '../api/client'

export default function DashboardPage() {
  const [stats, setStats] = useState({ evals: 0, datasets: 0, configs: 0, running: 0 })

  useEffect(() => {
    Promise.all([evaluations.list(), datasets.list(), evalConfigs.list()])
      .then(([evals, ds, configs]) => {
        setStats({
          evals: evals.length,
          datasets: ds.length,
          configs: configs.length,
          running: evals.filter((e: any) => e.status === 'running').length,
        })
      })
      .catch(() => {})
  }, [])

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">Dashboard</h2>
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: 'Evaluations', value: stats.evals, link: '/evaluations' },
          { label: 'Datasets', value: stats.datasets, link: '/datasets' },
          { label: 'Configs', value: stats.configs, link: '/configs' },
          { label: 'Running', value: stats.running, link: '/evaluations' },
        ].map(card => (
          <Link key={card.label} to={card.link} className="p-6 border rounded-lg hover:bg-accent">
            <p className="text-3xl font-bold">{card.value}</p>
            <p className="text-sm text-muted-foreground mt-1">{card.label}</p>
          </Link>
        ))}
      </div>
    </div>
  )
}
