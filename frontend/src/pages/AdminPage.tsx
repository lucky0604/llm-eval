import { ReactNode, useEffect, useState } from 'react'
import { admin, tenants, models, judgeModels, users as usersApi } from '../api/client'
import * as Dialog from '@radix-ui/react-dialog'
import * as Tabs from '@radix-ui/react-tabs'
import { Plus, Pencil, Trash2, UserPlus, ShieldOff, ShieldCheck } from 'lucide-react'

interface AdminPageProps { user: { id: string; email: string; role: string } }

interface ModelOut { id: string; name: string; base_url: string; model_name: string; api_key: string | null; provider_type: string; status: string; description?: string }
interface JudgeOut { id: string; name: string; base_url: string; model_name: string; api_key: string | null; provider_type: string; temperature: number; max_tokens: number; timeout: number; status: string; description?: string }
interface UserOut { id: string; email: string; role: string; tenant_id: string | null; status: string }

interface ModelFormData { name: string; base_url: string; model_name: string; api_key: string; provider_type: string; description: string }
interface JudgeFormData { name: string; base_url: string; model_name: string; api_key: string; provider_type: string; temperature: number; max_tokens: number; timeout: number; description: string }
interface UserFormData { email: string; password: string; role: string }

interface FormDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  error: string
  saving: boolean
  onSave: () => void
  children: ReactNode
}

const emptyModelForm: ModelFormData = { name: '', base_url: '', model_name: '', api_key: '', provider_type: 'openai_compatible', description: '' }
const emptyJudgeForm: JudgeFormData = { name: '', base_url: '', model_name: '', api_key: '', provider_type: 'openai_compatible', temperature: 0, max_tokens: 1024, timeout: 60, description: '' }
const emptyUserForm: UserFormData = { email: '', password: '', role: 'member' }

const PROVIDER_TYPES = ['openai_compatible', 'openai', 'azure', 'anthropic']

function FormDialog({ open, onOpenChange, title, error, saving, onSave, children }: FormDialogProps) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/50" />
        <Dialog.Content className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-background p-6 rounded-lg shadow-lg w-full max-w-md max-h-[90vh] overflow-y-auto">
          <Dialog.Title className="text-lg font-semibold mb-4">{title}</Dialog.Title>
          {error && <p className="text-sm text-red-500 mb-3">{error}</p>}
          <div className="grid grid-cols-1 gap-3">{children}</div>
          <div className="flex justify-end gap-2 mt-4">
            <Dialog.Close asChild><button className="px-4 py-2 text-sm border rounded-md">Cancel</button></Dialog.Close>
            <button onClick={onSave} disabled={saving} className="px-4 py-2 text-sm bg-primary text-primary-foreground rounded-md disabled:opacity-50">
              {saving ? 'Saving...' : 'Save'}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <label className="text-sm text-muted-foreground">{label}</label>
      {children}
    </div>
  )
}

export default function AdminPage({ user: currentUser }: AdminPageProps) {
  const [settings, setSettings] = useState<Record<string, any>>({})
  const [modelList, setModelList] = useState<ModelOut[]>([])
  const [judgeList, setJudgeList] = useState<JudgeOut[]>([])
  const [tenantList, setTenantList] = useState<any[]>([])
  const [userList, setUserList] = useState<UserOut[]>([])

  useEffect(() => { refreshAll() }, [])

  const refreshAll = () => {
    admin.getSettings().then(setSettings).catch(() => {})
    models.list('all').then(setModelList).catch(() => {})
    judgeModels.list('all').then(setJudgeList).catch(() => {})
    tenants.list().then(setTenantList).catch(() => {})
    usersApi.list().then(setUserList).catch(() => {})
  }
  const refreshModels = () => models.list('all').then(setModelList).catch(() => {})
  const refreshJudges = () => judgeModels.list('all').then(setJudgeList).catch(() => {})
  const refreshUsers = () => usersApi.list().then(setUserList).catch(() => {})
  const saveSettings = async (key: string, value: any) => { await admin.updateSettings({ [key]: value }); admin.getSettings().then(setSettings) }

  // --- Model dialog state ---
  const [modelOpen, setModelOpen] = useState(false)
  const [editingModel, setEditingModel] = useState<ModelOut | null>(null)
  const [modelForm, setModelForm] = useState<ModelFormData>(emptyModelForm)
  const [modelSaving, setModelSaving] = useState(false)
  const [modelError, setModelError] = useState('')

  const openCreateModel = () => { setEditingModel(null); setModelForm(emptyModelForm); setModelError(''); setModelOpen(true) }
  const openEditModel = (m: ModelOut) => {
    setEditingModel(m)
    setModelForm({ name: m.name, base_url: m.base_url, model_name: m.model_name, api_key: '', provider_type: m.provider_type, description: m.description || '' })
    setModelError('')
    setModelOpen(true)
  }
  const handleSaveModel = async () => {
    setModelSaving(true); setModelError('')
    try {
      if (editingModel) {
        const payload: Record<string, any> = { ...modelForm }
        if (!payload.api_key) delete payload.api_key
        await models.update(editingModel.id, payload)
      } else {
        await models.create(modelForm)
      }
      setModelOpen(false)
      refreshModels()
    } catch (e: any) { setModelError(e?.message || 'Failed') } finally { setModelSaving(false) }
  }
  const handleDisableModel = async (id: string) => {
    if (!window.confirm('Disable this model endpoint?')) return
    await models.update(id, { status: 'inactive' })
    refreshModels()
  }
  const handleEnableModel = async (id: string) => {
    await models.update(id, { status: 'active' })
    refreshModels()
  }

  // --- Judge dialog state ---
  const [judgeOpen, setJudgeOpen] = useState(false)
  const [editingJudge, setEditingJudge] = useState<JudgeOut | null>(null)
  const [judgeForm, setJudgeForm] = useState<JudgeFormData>(emptyJudgeForm)
  const [judgeSaving, setJudgeSaving] = useState(false)
  const [judgeError, setJudgeError] = useState('')

  const openCreateJudge = () => { setEditingJudge(null); setJudgeForm(emptyJudgeForm); setJudgeError(''); setJudgeOpen(true) }
  const openEditJudge = (j: JudgeOut) => {
    setEditingJudge(j)
    setJudgeForm({ name: j.name, base_url: j.base_url, model_name: j.model_name, api_key: '', provider_type: j.provider_type, temperature: j.temperature, max_tokens: j.max_tokens, timeout: j.timeout, description: j.description || '' })
    setJudgeError('')
    setJudgeOpen(true)
  }
  const handleSaveJudge = async () => {
    setJudgeSaving(true); setJudgeError('')
    try {
      if (editingJudge) {
        const payload: Record<string, any> = { ...judgeForm }
        if (!payload.api_key) delete payload.api_key
        await judgeModels.update(editingJudge.id, payload)
      } else {
        await judgeModels.create(judgeForm)
      }
      setJudgeOpen(false)
      refreshJudges()
    } catch (e: any) { setJudgeError(e?.message || 'Failed') } finally { setJudgeSaving(false) }
  }
  const handleDisableJudge = async (id: string) => {
    if (!window.confirm('Disable this judge model?')) return
    await judgeModels.update(id, { status: 'inactive' })
    refreshJudges()
  }
  const handleEnableJudge = async (id: string) => {
    await judgeModels.update(id, { status: 'active' })
    refreshJudges()
  }

  // --- User dialog state ---
  const [userOpen, setUserOpen] = useState(false)
  const [userForm, setUserForm] = useState<UserFormData>(emptyUserForm)
  const [userSaving, setUserSaving] = useState(false)
  const [userError, setUserError] = useState('')

  const openCreateUser = () => { setUserForm(emptyUserForm); setUserError(''); setUserOpen(true) }
  const handleCreateUser = async () => {
    setUserSaving(true); setUserError('')
    try {
      await usersApi.create(userForm)
      setUserOpen(false)
      refreshUsers()
    } catch (e: any) { setUserError(e?.message || 'Failed') } finally { setUserSaving(false) }
  }
  const handleChangeRole = async (userId: string, currentRole: string) => {
    const newRole = currentRole === 'platform_admin' ? 'member' : 'platform_admin'
    if (!window.confirm(`Change role to ${newRole}?`)) return
    try { await usersApi.updateRole(userId, newRole); refreshUsers() } catch (e: any) { alert(e?.message || 'Failed') }
  }
  const handleToggleStatus = async (u: UserOut) => {
    const newStatus = u.status === 'active' ? 'disabled' : 'active'
    if (!window.confirm(`${newStatus === 'disabled' ? 'Disable' : 'Enable'} user ${u.email}?`)) return
    try { await usersApi.updateStatus(u.id, newStatus); refreshUsers() } catch (e: any) { alert(e?.message || 'Failed') }
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Admin</h2>

      <Tabs.Root defaultValue="models">
        <Tabs.List className="flex gap-1 border-b mb-4">
          {['models', 'judges', 'users', 'settings'].map(v => (
            <Tabs.Trigger key={v} value={v}
              className="px-4 py-2 text-sm border-b-2 border-transparent data-[state=active]:border-primary capitalize">
              {v}
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        {/* MODELS TAB */}
        <Tabs.Content value="models">
          <div className="flex justify-between items-center mb-3">
            <h3 className="text-lg font-semibold">Model Endpoints</h3>
            <button onClick={openCreateModel} className="inline-flex items-center gap-1 px-3 py-2 text-sm bg-primary text-primary-foreground rounded-md">
              <Plus size={16} /> Add Model
            </button>
          </div>
          {modelList.length === 0 ? <p className="text-sm text-muted-foreground">No model endpoints yet. Add one to get started.</p> : (
            <table className="w-full border-collapse text-sm">
              <thead><tr className="border-b text-left">
                <th className="p-2">Name</th><th className="p-2">Model</th><th className="p-2">Base URL</th>
                <th className="p-2">Provider</th><th className="p-2">Status</th><th className="p-2">Actions</th>
              </tr></thead>
              <tbody>
                {modelList.map(m => (
                  <tr key={m.id} className="border-b hover:bg-accent">
                    <td className="p-2">{m.name}</td><td className="p-2">{m.model_name}</td>
                    <td className="p-2 text-xs font-mono">{m.base_url}</td>
                    <td className="p-2">{m.provider_type}</td>
                    <td className="p-2"><span className={`px-2 py-0.5 rounded text-xs ${m.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-600'}`}>{m.status}</span></td>
                    <td className="p-2 whitespace-nowrap">
                      <button onClick={() => openEditModel(m)} className="inline-flex items-center gap-1 px-2 py-1 text-xs border rounded-md mr-1"><Pencil size={12}/> Edit</button>
                      {m.status === 'active' ? (
                        <button onClick={() => handleDisableModel(m.id)} className="inline-flex items-center gap-1 px-2 py-1 text-xs border rounded-md text-red-600"><Trash2 size={12}/> Disable</button>
                      ) : (
                        <button onClick={() => handleEnableModel(m.id)} className="inline-flex items-center gap-1 px-2 py-1 text-xs border rounded-md text-green-600"><ShieldCheck size={12}/> Enable</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Tabs.Content>

        {/* JUDGES TAB */}
        <Tabs.Content value="judges">
          <div className="flex justify-between items-center mb-3">
            <h3 className="text-lg font-semibold">Judge Models</h3>
            <button onClick={openCreateJudge} className="inline-flex items-center gap-1 px-3 py-2 text-sm bg-primary text-primary-foreground rounded-md">
              <Plus size={16} /> Add Judge Model
            </button>
          </div>
              {judgeList.length === 0 ? <p className="text-sm text-muted-foreground">No judge models yet. Judge models are only required for scored evaluations, not for Basic Run.</p> : (
            <table className="w-full border-collapse text-sm">
              <thead><tr className="border-b text-left">
                <th className="p-2">Name</th><th className="p-2">Model</th><th className="p-2">Base URL</th>
                <th className="p-2">Temp</th><th className="p-2">Max Tokens</th><th className="p-2">Timeout</th>
                <th className="p-2">Status</th><th className="p-2">Actions</th>
              </tr></thead>
              <tbody>
                {judgeList.map(j => (
                  <tr key={j.id} className="border-b hover:bg-accent">
                    <td className="p-2">{j.name}</td><td className="p-2">{j.model_name}</td>
                    <td className="p-2 text-xs font-mono">{j.base_url}</td>
                    <td className="p-2">{j.temperature}</td><td className="p-2">{j.max_tokens}</td><td className="p-2">{j.timeout}</td>
                    <td className="p-2"><span className={`px-2 py-0.5 rounded text-xs ${j.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-600'}`}>{j.status}</span></td>
                    <td className="p-2 whitespace-nowrap">
                      <button onClick={() => openEditJudge(j)} className="inline-flex items-center gap-1 px-2 py-1 text-xs border rounded-md mr-1"><Pencil size={12}/> Edit</button>
                      {j.status === 'active' ? (
                        <button onClick={() => handleDisableJudge(j.id)} className="inline-flex items-center gap-1 px-2 py-1 text-xs border rounded-md text-red-600"><Trash2 size={12}/> Disable</button>
                      ) : (
                        <button onClick={() => handleEnableJudge(j.id)} className="inline-flex items-center gap-1 px-2 py-1 text-xs border rounded-md text-green-600"><ShieldCheck size={12}/> Enable</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Tabs.Content>

        {/* USERS TAB */}
        <Tabs.Content value="users">
          <div className="flex justify-between items-center mb-3">
            <h3 className="text-lg font-semibold">Users</h3>
            <button onClick={openCreateUser} className="inline-flex items-center gap-1 px-3 py-2 text-sm bg-primary text-primary-foreground rounded-md">
              <UserPlus size={16} /> Create User
            </button>
          </div>
          {userList.length === 0 ? <p className="text-sm text-muted-foreground">No users found.</p> : (
            <table className="w-full border-collapse text-sm">
              <thead><tr className="border-b text-left">
                <th className="p-2">Email</th><th className="p-2">Role</th><th className="p-2">Tenant</th>
                <th className="p-2">Status</th><th className="p-2">Actions</th>
              </tr></thead>
              <tbody>
                {userList.map(u => (
                  <tr key={u.id} className="border-b hover:bg-accent">
                    <td className="p-2">{u.email}</td>
                    <td className="p-2"><span className={`px-2 py-0.5 rounded text-xs ${u.role === 'platform_admin' ? 'bg-purple-100 text-purple-800' : 'bg-blue-100 text-blue-800'}`}>{u.role}</span></td>
                    <td className="p-2 text-xs font-mono">{u.tenant_id || '-'}</td>
                    <td className="p-2"><span className={`px-2 py-0.5 rounded text-xs ${u.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>{u.status}</span></td>
                    <td className="p-2 whitespace-nowrap">
                      {u.id !== currentUser.id && (
                        <>
                          <button onClick={() => handleChangeRole(u.id, u.role)} className="px-2 py-1 text-xs border rounded-md mr-1">
                            {u.role === 'platform_admin' ? 'Demote' : 'Promote'}
                          </button>
                          <button onClick={() => handleToggleStatus(u)} className={`px-2 py-1 text-xs border rounded-md ${u.status === 'active' ? 'text-red-600' : 'text-green-600'}`}>
                            {u.status === 'active' ? <><ShieldOff size={12} className="inline"/> Disable</> : <><ShieldCheck size={12} className="inline"/> Enable</>}
                          </button>
                        </>
                      )}
                      {u.id === currentUser.id && <span className="text-xs text-muted-foreground">(you)</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Tabs.Content>

        {/* SETTINGS TAB */}
        <Tabs.Content value="settings">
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

          <section className="mt-8">
            <h3 className="text-lg font-semibold mb-2">Tenants</h3>
            <table className="w-full border-collapse text-sm">
              <thead><tr className="border-b text-left"><th className="p-2">Name</th><th className="p-2">Status</th></tr></thead>
              <tbody>
                {tenantList.map(t => <tr key={t.id} className="border-b"><td className="p-2">{t.name}</td><td className="p-2">{t.status}</td></tr>)}
              </tbody>
            </table>
          </section>
        </Tabs.Content>
      </Tabs.Root>

      {/* MODEL CREATE/EDIT DIALOG */}
      <FormDialog open={modelOpen} onOpenChange={setModelOpen} title={editingModel ? 'Edit Model Endpoint' : 'Add Model Endpoint'} error={modelError} saving={modelSaving} onSave={handleSaveModel}>
        <Field label="Name"><input className="w-full px-3 py-2 border rounded-md" value={modelForm.name} onChange={e => setModelForm({ ...modelForm, name: e.target.value })} /></Field>
              <Field label="Base URL"><input className="w-full px-3 py-2 border rounded-md" placeholder="https://api.openai.com/v1 (use the /v1 base, not /chat/completions)" value={modelForm.base_url} onChange={e => setModelForm({ ...modelForm, base_url: e.target.value })} /></Field>
        <Field label="Model Name"><input className="w-full px-3 py-2 border rounded-md" placeholder="gpt-4" value={modelForm.model_name} onChange={e => setModelForm({ ...modelForm, model_name: e.target.value })} /></Field>
        <Field label="API Key"><input type="password" className="w-full px-3 py-2 border rounded-md" placeholder={editingModel ? 'Enter to update' : 'sk-...'} value={modelForm.api_key} onChange={e => setModelForm({ ...modelForm, api_key: e.target.value })} /></Field>
        <Field label="Provider Type">
          <select className="w-full px-3 py-2 border rounded-md" value={modelForm.provider_type} onChange={e => setModelForm({ ...modelForm, provider_type: e.target.value })}>
            {PROVIDER_TYPES.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
        </Field>
        <Field label="Description"><textarea className="w-full px-3 py-2 border rounded-md" rows={2} value={modelForm.description} onChange={e => setModelForm({ ...modelForm, description: e.target.value })} /></Field>
      </FormDialog>

      {/* JUDGE CREATE/EDIT DIALOG */}
      <FormDialog open={judgeOpen} onOpenChange={setJudgeOpen} title={editingJudge ? 'Edit Judge Model' : 'Add Judge Model'} error={judgeError} saving={judgeSaving} onSave={handleSaveJudge}>
        <Field label="Name"><input className="w-full px-3 py-2 border rounded-md" value={judgeForm.name} onChange={e => setJudgeForm({ ...judgeForm, name: e.target.value })} /></Field>
              <Field label="Base URL"><input className="w-full px-3 py-2 border rounded-md" placeholder="https://api.openai.com/v1 (use the /v1 base, not /chat/completions)" value={judgeForm.base_url} onChange={e => setJudgeForm({ ...judgeForm, base_url: e.target.value })} /></Field>
        <Field label="Model Name"><input className="w-full px-3 py-2 border rounded-md" value={judgeForm.model_name} onChange={e => setJudgeForm({ ...judgeForm, model_name: e.target.value })} /></Field>
        <Field label="API Key"><input type="password" className="w-full px-3 py-2 border rounded-md" placeholder={editingJudge ? 'Enter to update' : ''} value={judgeForm.api_key} onChange={e => setJudgeForm({ ...judgeForm, api_key: e.target.value })} /></Field>
        <Field label="Provider Type">
          <select className="w-full px-3 py-2 border rounded-md" value={judgeForm.provider_type} onChange={e => setJudgeForm({ ...judgeForm, provider_type: e.target.value })}>
            {PROVIDER_TYPES.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
        </Field>
        <div className="grid grid-cols-3 gap-2">
          <Field label="Temperature"><input type="number" step="0.1" className="w-full px-3 py-2 border rounded-md" value={judgeForm.temperature} onChange={e => setJudgeForm({ ...judgeForm, temperature: Number(e.target.value) })} /></Field>
          <Field label="Max Tokens"><input type="number" className="w-full px-3 py-2 border rounded-md" value={judgeForm.max_tokens} onChange={e => setJudgeForm({ ...judgeForm, max_tokens: Number(e.target.value) })} /></Field>
          <Field label="Timeout"><input type="number" className="w-full px-3 py-2 border rounded-md" value={judgeForm.timeout} onChange={e => setJudgeForm({ ...judgeForm, timeout: Number(e.target.value) })} /></Field>
        </div>
        <Field label="Description"><textarea className="w-full px-3 py-2 border rounded-md" rows={2} value={judgeForm.description} onChange={e => setJudgeForm({ ...judgeForm, description: e.target.value })} /></Field>
      </FormDialog>

      {/* USER CREATE DIALOG */}
      <FormDialog open={userOpen} onOpenChange={setUserOpen} title="Create User" error={userError} saving={userSaving} onSave={handleCreateUser}>
        <Field label="Email"><input className="w-full px-3 py-2 border rounded-md" value={userForm.email} onChange={e => setUserForm({ ...userForm, email: e.target.value })} /></Field>
        <Field label="Password"><input type="password" className="w-full px-3 py-2 border rounded-md" value={userForm.password} onChange={e => setUserForm({ ...userForm, password: e.target.value })} /></Field>
        <Field label="Role">
          <select className="w-full px-3 py-2 border rounded-md" value={userForm.role} onChange={e => setUserForm({ ...userForm, role: e.target.value })}>
            <option value="member">member</option>
            <option value="platform_admin">platform_admin</option>
          </select>
        </Field>
      </FormDialog>
    </div>
  )
}
