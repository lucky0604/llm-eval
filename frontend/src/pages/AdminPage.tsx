import { useEffect, useState } from 'react'
import { admin, tenants, models, judgeModels } from '../api/client'

export default function AdminPage() {
  const [settings, setSettings] = useState<any>({})
  const [modelList, setModelList] = useState<any[]>([])
  const [judgeList, setJudgeList] = useState<any[]>([])
  const [tenantList, setTenantList] = useState<any[]>([])

  useEffect(() => {
    admin.getSettings().then(setSettings).catch(() => {})
    models.list().then(setModelList).catch(() => {})
    judgeModels.list().then(setJudgeList).catch(() => {})
    tenants.list().then(setTenantList).catch(() => {})
  }, [])

  const saveSettings = async (key: string, value: string) => {
    await admin.updateSettings({ [key]: value })
    admin.getSettings().then(setSettings)
  }

  return (
    <div className="space-y-8">
      <h2 className="text-2xl font-bold">Admin Settings</h2>

      <section>
        <h3 className="text-lg font-semibold mb-2">Langfuse Configuration</h3>
        <div className="space-y-2 max-w-md">
          <div>
            <label className="text-sm text-muted-foreground">Public Key</label>
            <input className="w-full px-3 py-2 border rounded-md" value={settings.langfuse_public_key || ''}
              onChange={e => setSettings({ ...settings, langfuse_public_key: e.target.value })}
              onBlur={e => saveSettings('langfuse_public_key', e.target.value)} />
          </div>
          <div>
            <label className="text-sm text-muted-foreground">Host URL</label>
            <input className="w-full px-3 py-2 border rounded-md" value={settings.langfuse_host || ''}
              onChange={e => setSettings({ ...settings, langfuse_host: e.target.value })}
              onBlur={e => saveSettings('langfuse_host', e.target.value)} />
          </div>
          <div>
            <label className="text-sm text-muted-foreground">Secret Key</label>
            <input type="password" className="w-full px-3 py-2 border rounded-md" placeholder="Enter to update"
              onBlur={e => { if (e.target.value) saveSettings('langfuse_secret_key', e.target.value); e.target.value = '' }} />
          </div>
          <div>
            <label className="text-sm text-muted-foreground">Max Concurrent Evaluations</label>
            <input type="number" className="w-full px-3 py-2 border rounded-md" value={settings.max_concurrent_evaluations || 1}
              onChange={e => setSettings({ ...settings, max_concurrent_evaluations: parseInt(e.target.value) || 1 })}
              onBlur={e => admin.updateSettings({ max_concurrent_evaluations: parseInt(e.target.value) || 1 })} />
          </div>
        </div>
      </section>

      <section>
        <h3 className="text-lg font-semibold mb-2">Tenants</h3>
        <table className="w-full border-collapse">
          <thead><tr className="border-b text-left"><th className="p-2">Name</th><th className="p-2">Status</th></tr></thead>
          <tbody>
            {tenantList.map(t => <tr key={t.id} className="border-b"><td className="p-2">{t.name}</td><td className="p-2">{t.status}</td></tr>)}
          </tbody>
        </table>
      </section>

      <section>
        <h3 className="text-lg font-semibold mb-2">Model Endpoints</h3>
        <table className="w-full border-collapse">
          <thead><tr className="border-b text-left"><th className="p-2">Name</th><th className="p-2">Model</th><th className="p-2">Status</th></tr></thead>
          <tbody>
            {modelList.map(m => <tr key={m.id} className="border-b"><td className="p-2">{m.name}</td><td className="p-2">{m.model_name}</td><td className="p-2">{m.status}</td></tr>)}
          </tbody>
        </table>
      </section>

      <section>
        <h3 className="text-lg font-semibold mb-2">Judge Models</h3>
        <table className="w-full border-collapse">
          <thead><tr className="border-b text-left"><th className="p-2">Name</th><th className="p-2">Model</th><th className="p-2">Status</th></tr></thead>
          <tbody>
            {judgeList.map(j => <tr key={j.id} className="border-b"><td className="p-2">{j.name}</td><td className="p-2">{j.model_name}</td><td className="p-2">{j.status}</td></tr>)}
          </tbody>
        </table>
      </section>
    </div>
  )
}
