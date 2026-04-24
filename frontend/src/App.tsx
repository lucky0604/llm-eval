import { Routes, Route, Navigate } from 'react-router-dom'
import { useState, useEffect } from 'react'
import { auth } from './api/client'
import Layout from './components/Layout'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import ProjectsPage from './pages/ProjectsPage'
import DatasetsPage from './pages/DatasetsPage'
import EvalConfigsPage from './pages/EvalConfigsPage'
import EvaluationsPage from './pages/EvaluationsPage'
import ResultsPage from './pages/ResultsPage'
import AdminPage from './pages/AdminPage'

export default function App() {
  const [user, setUser] = useState<{ id: string; email: string; role: string } | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (token) {
      auth.me().then(u => setUser(u)).catch(() => localStorage.removeItem('token')).finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  if (loading) return <div className="flex h-screen items-center justify-center">Loading...</div>

  if (!user) return <LoginPage onLogin={(u) => setUser(u)} />

  return (
    <Layout user={user} onLogout={() => { localStorage.removeItem('token'); setUser(null) }}>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/projects" element={<ProjectsPage />} />
        <Route path="/datasets" element={<DatasetsPage />} />
        <Route path="/configs" element={<EvalConfigsPage />} />
        <Route path="/evaluations" element={<EvaluationsPage />} />
        <Route path="/evaluations/:id" element={<ResultsPage />} />
        <Route path="/admin" element={<AdminPage user={user!} />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </Layout>
  )
}
