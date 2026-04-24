import { useEffect, useState } from 'react'
import { projects as projectsApi } from '../api/client'
import * as Dialog from '@radix-ui/react-dialog'
import { Plus, FolderKanban } from 'lucide-react'

interface ProjectOut { id: string; tenant_id: string; name: string; key: string; description: string | null }
interface ProjectFormData { name: string; key: string; description: string }

const emptyForm: ProjectFormData = { name: '', key: '', description: '' }

function FormDialog({ open, onOpenChange, title, error, saving, onSave, children }: {
  open: boolean; onOpenChange: (open: boolean) => void; title: string; error: string; saving: boolean; onSave: () => void; children: ReactNode
}) {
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
              {saving ? 'Creating...' : 'Create'}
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

import { ReactNode } from 'react'

export default function ProjectsPage() {
  const [items, setItems] = useState<ProjectOut[]>([])
  const [form, setForm] = useState<ProjectFormData>(emptyForm)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const refresh = () => projectsApi.list().then(setItems).catch(() => {})

  useEffect(() => { refresh() }, [])

  const handleCreate = async () => {
    setError('')
    if (!form.name.trim() || !form.key.trim()) {
      setError('Name and Key are required')
      return
    }
    setSaving(true)
    try {
      await projectsApi.create({ name: form.name, key: form.key, description: form.description || undefined })
      setForm(emptyForm)
      setDialogOpen(false)
      refresh()
    } catch (e: any) {
      setError(e.message || 'Failed to create project')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-2xl font-bold">Projects</h2>
        <button onClick={() => { setForm(emptyForm); setError(''); setDialogOpen(true) }}
          className="flex items-center gap-1 px-3 py-2 text-sm bg-primary text-primary-foreground rounded-md">
          <Plus className="h-4 w-4" /> New Project
        </button>
      </div>

      <p className="text-sm text-muted-foreground mb-6">
        Projects group your datasets and evaluation configs. Create a project before setting up datasets or running evaluations.
      </p>

      {items.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-center">
          <FolderKanban className="h-12 w-12 text-muted-foreground mb-4" />
          <h3 className="text-lg font-medium mb-2">No projects yet</h3>
          <p className="text-sm text-muted-foreground mb-4">
            Create a project to start organizing your datasets and evaluation configs.
          </p>
          <button onClick={() => { setForm(emptyForm); setError(''); setDialogOpen(true) }}
            className="flex items-center gap-1 px-4 py-2 text-sm bg-primary text-primary-foreground rounded-md">
            <Plus className="h-4 w-4" /> Create Your First Project
          </button>
        </div>
      ) : (
        <table className="w-full border-collapse">
          <thead>
            <tr className="border-b text-left">
              <th className="p-2">Name</th>
              <th className="p-2">Key</th>
              <th className="p-2">Description</th>
            </tr>
          </thead>
          <tbody>
            {items.map(p => (
              <tr key={p.id} className="border-b hover:bg-accent">
                <td className="p-2 font-medium">{p.name}</td>
                <td className="p-2"><span className="px-2 py-0.5 bg-secondary rounded text-xs font-mono">{p.key}</span></td>
                <td className="p-2 text-sm text-muted-foreground">{p.description || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <FormDialog open={dialogOpen} onOpenChange={setDialogOpen} title="New Project" error={error} saving={saving} onSave={handleCreate}>
        <Field label="Name">
          <input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
            className="w-full px-3 py-2 border rounded-md" placeholder="My Project" />
        </Field>
        <Field label="Key">
          <input value={form.key} onChange={e => setForm(f => ({ ...f, key: e.target.value.replace(/[^a-z0-9_-]/gi, '_') }))}
            className="w-full px-3 py-2 border rounded-md font-mono" placeholder="my-project" />
        </Field>
        <Field label="Description">
          <textarea value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
            className="w-full px-3 py-2 border rounded-md" placeholder="Optional description" rows={3} />
        </Field>
      </FormDialog>
    </div>
  )
}
