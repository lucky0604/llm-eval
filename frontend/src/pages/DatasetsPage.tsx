import { useEffect, useState, useRef } from 'react'
import { datasets as datasetsApi, projects as projectsApi } from '../api/client'
import * as Dialog from '@radix-ui/react-dialog'
import { Plus, Upload, Database, ChevronDown, ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'

interface DatasetOut { id: string; tenant_id: string; project_id: string; name: string; schema_type: string; latest_version_id: string | null }
interface VersionOut { id: string; dataset_id: string; version_label: string; row_count: number; schema_snapshot: Record<string, string>; validation_errors: string[] | null; created_by: string }
interface ProjectOut { id: string; name: string; key: string }
interface DatasetFormData { project_id: string; name: string; schema_type: string }

const emptyForm: DatasetFormData = { project_id: '', name: '', schema_type: 'prompt' }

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

export default function DatasetsPage() {
  const [items, setItems] = useState<DatasetOut[]>([])
  const [projects, setProjects] = useState<ProjectOut[]>([])
  const [versions, setVersions] = useState<Record<string, VersionOut[]>>({})
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})
  const [form, setForm] = useState<DatasetFormData>(emptyForm)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [uploading, setUploading] = useState<string | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [activeUploadDatasetId, setActiveUploadDatasetId] = useState<string | null>(null)

  const refresh = () => datasetsApi.list().then(setItems).catch(() => {})
  const refreshProjects = () => projectsApi.list().then(setProjects).catch(() => {})

  useEffect(() => { refresh(); refreshProjects() }, [])

  const toggleVersions = async (datasetId: string) => {
    if (expanded[datasetId]) {
      setExpanded(e => ({ ...e, [datasetId]: false }))
      return
    }
    setExpanded(e => ({ ...e, [datasetId]: true }))
    if (!versions[datasetId]) {
      try {
        const v = await datasetsApi.listVersions(datasetId)
        setVersions(prev => ({ ...prev, [datasetId]: v }))
      } catch {}
    }
  }

  const handleCreate = async () => {
    setError('')
    if (!form.project_id || !form.name.trim()) {
      setError('Project and Name are required')
      return
    }
    setSaving(true)
    try {
      await datasetsApi.create({ project_id: form.project_id, name: form.name, schema_type: form.schema_type })
      setForm(emptyForm)
      setDialogOpen(false)
      refresh()
    } catch (e: any) {
      setError(e.message || 'Failed to create dataset')
    } finally {
      setSaving(false)
    }
  }

  const handleUploadClick = (datasetId: string) => {
    setActiveUploadDatasetId(datasetId)
    setUploadError(null)
    fileInputRef.current?.click()
  }

  const handleFileSelected = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !activeUploadDatasetId) return

    setUploading(activeUploadDatasetId)
    setUploadError(null)
    try {
      await datasetsApi.uploadVersion(activeUploadDatasetId, file)
      await toggleVersions(activeUploadDatasetId)
      const v = await datasetsApi.listVersions(activeUploadDatasetId)
      setVersions(prev => ({ ...prev, [activeUploadDatasetId]: v }))
      refresh()
    } catch (e: any) {
      setUploadError(e.message || 'Upload failed')
    } finally {
      setUploading(null)
      setActiveUploadDatasetId(null)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-2xl font-bold">Datasets</h2>
        <button onClick={() => { setForm(emptyForm); setError(''); setDialogOpen(true) }}
          className="flex items-center gap-1 px-3 py-2 text-sm bg-primary text-primary-foreground rounded-md">
          <Plus className="h-4 w-4" /> New Dataset
        </button>
      </div>

      <input type="file" ref={fileInputRef} onChange={handleFileSelected} accept=".jsonl,.csv" className="hidden" />
      {uploadError && <p className="text-sm text-red-500 mb-3">{uploadError}</p>}

      {items.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-center">
          <Database className="h-12 w-12 text-muted-foreground mb-4" />
          <h3 className="text-lg font-medium mb-2">No datasets yet</h3>
          <p className="text-sm text-muted-foreground mb-2">
            Create a dataset to upload evaluation data. You need a project first.
          </p>
          {projects.length === 0 && (
            <Link to="/projects" className="text-sm text-primary underline mb-4">Create a project first</Link>
          )}
          <button onClick={() => { setForm(emptyForm); setError(''); setDialogOpen(true) }}
            className="flex items-center gap-1 px-4 py-2 text-sm bg-primary text-primary-foreground rounded-md mt-2">
            <Plus className="h-4 w-4" /> Create Your First Dataset
          </button>
        </div>
      ) : (
        <table className="w-full border-collapse">
          <thead>
            <tr className="border-b text-left">
              <th className="p-2 w-8"></th>
              <th className="p-2">Name</th>
              <th className="p-2">Schema</th>
              <th className="p-2">Versions</th>
              <th className="p-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.map(d => (
              <>
                <tr key={d.id} className="border-b hover:bg-accent">
                  <td className="p-2">
                    <button onClick={() => toggleVersions(d.id)} className="text-muted-foreground hover:text-foreground">
                      {expanded[d.id] ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
                    </button>
                  </td>
                  <td className="p-2 font-medium">{d.name}</td>
                  <td className="p-2"><span className="px-2 py-0.5 bg-secondary rounded text-xs">{d.schema_type}</span></td>
                  <td className="p-2">{d.latest_version_id ? 'Yes' : 'None'}</td>
                  <td className="p-2">
                    <button onClick={() => handleUploadClick(d.id)} disabled={uploading === d.id}
                      className="flex items-center gap-1 px-2 py-1 text-xs border rounded-md hover:bg-accent disabled:opacity-50">
                      <Upload className="h-3 w-3" /> {uploading === d.id ? 'Uploading...' : 'Upload'}
                    </button>
                  </td>
                </tr>
                {expanded[d.id] && versions[d.id] && (
                  <tr key={`${d.id}-versions`} className="border-b bg-muted/20">
                    <td colSpan={5} className="p-2 pl-10">
                      {versions[d.id].length === 0 ? (
                        <p className="text-sm text-muted-foreground">No versions yet. Upload a file to create one.</p>
                      ) : (
                        <div className="space-y-1">
                          {versions[d.id].map(v => (
                            <div key={v.id} className="flex items-center gap-3 text-sm py-1">
                              <span className="font-mono text-xs bg-secondary px-2 py-0.5 rounded">{v.version_label}</span>
                              <span>{v.row_count} rows</span>
                              {v.validation_errors && v.validation_errors.length > 0 && (
                                <span className="text-yellow-600 text-xs">{v.validation_errors.length} validation warnings</span>
                              )}
                              {d.latest_version_id === v.id && (
                                <span className="text-xs bg-green-100 text-green-800 px-2 py-0.5 rounded">latest</span>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </td>
                  </tr>
                )}
              </>
            ))}
          </tbody>
        </table>
      )}

      <FormDialog open={dialogOpen} onOpenChange={setDialogOpen} title="New Dataset" error={error} saving={saving} onSave={handleCreate}>
        <Field label="Project">
          {projects.length === 0 ? (
            <div className="text-sm text-muted-foreground">
              No projects yet. <Link to="/projects" className="text-primary underline">Create one first</Link>.
            </div>
          ) : (
            <select value={form.project_id} onChange={e => setForm(f => ({ ...f, project_id: e.target.value }))}
              className="w-full px-3 py-2 border rounded-md">
              <option value="">Select project...</option>
              {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          )}
        </Field>
        <Field label="Name">
          <input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
            className="w-full px-3 py-2 border rounded-md" placeholder="My Dataset" />
        </Field>
        <Field label="Schema Type">
          <select value={form.schema_type} onChange={e => setForm(f => ({ ...f, schema_type: e.target.value }))}
            className="w-full px-3 py-2 border rounded-md">
            <option value="prompt">Prompt (input/output)</option>
            <option value="rag">RAG (input/retrieval_context/output)</option>
          </select>
        </Field>
      </FormDialog>
    </div>
  )
}
