import React, { useEffect, useState } from 'react'
import { Plus, Search, Pencil, Trash2, Eye } from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import {
  Button,
  Card,
  ConfirmDeleteModal,
  InputField,
  Modal,
  PageHeader,
  Pagination,
  SelectField,
  StatusBadge,
  TextAreaField,
} from '../components/ui'

interface Project {
  id: number
  project_code: string
  title: string
  description?: string
  study_area?: string
  water_body_type?: string
  status: string
  start_date?: string
  end_date?: string
  laboratory_id?: number
  laboratory_name?: string
  owner_name?: string
  sample_count: number
  image_count: number
}

export function ProjectsPage() {
  const { hasPermission } = useAuth()
  const { notify } = useToast()
  const canWrite = hasPermission('projects:write')
  const canDelete = hasPermission('projects:delete')

  const [items, setItems] = useState<Project[]>([])
  const [labs, setLabs] = useState<Array<{ id: number; name: string }>>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [loading, setLoading] = useState(false)

  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<Project | null>(null)
  const [viewing, setViewing] = useState<Project | null>(null)
  const [deleting, setDeleting] = useState<Project | null>(null)
  const [saving, setSaving] = useState(false)

  const [form, setForm] = useState({
    title: '',
    project_code: '',
    description: '',
    study_area: '',
    water_body_type: 'Marine Water',
    status: 'active',
    start_date: '',
    laboratory_id: '',
  })

  const load = async () => {
    setLoading(true)
    try {
      const [pRes, lRes] = await Promise.all([
        api.get('/projects', {
          params: { page, page_size: 10, search: search || undefined, status: statusFilter || undefined },
        }),
        api.get('/laboratories'),
      ])
      setItems(pRes.data.items)
      setTotal(pRes.data.total)
      setTotalPages(pRes.data.total_pages)
      setLabs(lRes.data.items || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, search, statusFilter])

  const openCreate = () => {
    setEditing(null)
    setForm({
      title: '',
      project_code: '',
      description: '',
      study_area: '',
      water_body_type: 'Marine Water',
      status: 'active',
      start_date: '',
      laboratory_id: labs[0]?.id ? String(labs[0].id) : '',
    })
    setModalOpen(true)
  }

  const openEdit = (p: Project) => {
    setEditing(p)
    setForm({
      title: p.title,
      project_code: p.project_code,
      description: p.description || '',
      study_area: p.study_area || '',
      water_body_type: p.water_body_type || 'Marine Water',
      status: p.status,
      start_date: p.start_date || '',
      laboratory_id: p.laboratory_id ? String(p.laboratory_id) : '',
    })
    setModalOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        ...form,
        project_code: form.project_code || undefined,
        start_date: form.start_date || null,
        laboratory_id: form.laboratory_id ? Number(form.laboratory_id) : null,
      }
      if (editing) {
        await api.put(`/projects/${editing.id}`, payload)
        notify('success', 'Research project updated.')
      } else {
        await api.post('/projects', payload)
        notify('success', 'Research project created.')
      }
      setModalOpen(false)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!deleting) return
    setSaving(true)
    try {
      await api.delete(`/projects/${deleting.id}`)
      notify('success', 'Research project deleted.')
      setDeleting(null)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Research Projects"
        subtitle="Manage laboratory research campaigns, study areas, and sampling metadata."
        actions={
          canWrite && (
            <Button variant="teal" onClick={openCreate}>
              <Plus className="w-4 h-4" /> New Project
            </Button>
          )
        }
      />

      <Card>
        <div className="p-4 border-b border-slate-200 flex flex-wrap gap-2.5 items-center justify-between">
          <div className="relative flex-1 min-w-[220px] max-w-sm">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1) }}
              placeholder="Search title, code, study area…"
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-sm"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => { setStatusFilter(e.target.value); setPage(1) }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm bg-white"
          >
            <option value="">All Statuses</option>
            <option value="active">Active</option>
            <option value="completed">Completed</option>
            <option value="archived">Archived</option>
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Water Body</th>
                <th className="px-4 py-3">Laboratory</th>
                <th className="px-4 py-3 text-center">Samples</th>
                <th className="px-4 py-3 text-center">Images</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50/80">
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">{p.project_code}</td>
                  <td className="px-4 py-3 font-semibold text-navy-900">{p.title}</td>
                  <td className="px-4 py-3 text-slate-600">{p.water_body_type || '—'}</td>
                  <td className="px-4 py-3 text-slate-600 text-xs">{p.laboratory_name || '—'}</td>
                  <td className="px-4 py-3 text-center tabular-nums font-semibold">{p.sample_count}</td>
                  <td className="px-4 py-3 text-center tabular-nums">{p.image_count}</td>
                  <td className="px-4 py-3"><StatusBadge status={p.status} /></td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-1">
                      <button onClick={() => setViewing(p)} className="p-1.5 rounded hover:bg-slate-100 text-slate-600" title="View details">
                        <Eye className="w-4 h-4" />
                      </button>
                      {canWrite && (
                        <button onClick={() => openEdit(p)} className="p-1.5 rounded hover:bg-teal-50 text-teal-700" title="Edit">
                          <Pencil className="w-4 h-4" />
                        </button>
                      )}
                      {canDelete && (
                        <button onClick={() => setDeleting(p)} className="p-1.5 rounded hover:bg-rose-50 text-rose-600" title="Delete">
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {!loading && items.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500 text-sm">
                    No research projects found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} totalPages={totalPages} total={total} onChange={setPage} />
      </Card>

      <Modal open={modalOpen} title={editing ? 'Edit Research Project' : 'Create Research Project'} onClose={() => setModalOpen(false)}>
        <form onSubmit={handleSave} className="space-y-3.5">
          <InputField label="Project Title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <InputField label="Project Code (auto if blank)" value={form.project_code} onChange={(e) => setForm({ ...form, project_code: e.target.value })} disabled={Boolean(editing)} />
            <SelectField label="Status" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option value="active">Active</option>
              <option value="completed">Completed</option>
              <option value="archived">Archived</option>
            </SelectField>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <SelectField label="Water Body / Matrix" value={form.water_body_type} onChange={(e) => setForm({ ...form, water_body_type: e.target.value })}>
              <option>Marine Water</option>
              <option>Freshwater</option>
              <option>Wastewater Effluent</option>
              <option>Sediment</option>
              <option>Tap Water</option>
              <option>Soil</option>
            </SelectField>
            <InputField label="Start Date" type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
          </div>
          <InputField label="Study Area" value={form.study_area} onChange={(e) => setForm({ ...form, study_area: e.target.value })} />
          <SelectField label="Laboratory" value={form.laboratory_id} onChange={(e) => setForm({ ...form, laboratory_id: e.target.value })}>
            {labs.map((l) => (
              <option key={l.id} value={l.id}>{l.name}</option>
            ))}
          </SelectField>
          <TextAreaField label="Description" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" type="button" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button variant="teal" type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save Project'}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(viewing)} title="Project Details" onClose={() => setViewing(null)}>
        {viewing && (
          <div className="space-y-3 text-sm">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs bg-slate-100 px-2 py-0.5 rounded">{viewing.project_code}</span>
              <StatusBadge status={viewing.status} />
            </div>
            <h3 className="text-lg font-bold text-navy-900">{viewing.title}</h3>
            <p className="text-slate-600">{viewing.description || 'No description recorded.'}</p>
            <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-200 text-xs">
              <div><span className="text-slate-400">Study Area</span><div className="font-semibold text-slate-800">{viewing.study_area || '—'}</div></div>
              <div><span className="text-slate-400">Matrix Type</span><div className="font-semibold text-slate-800">{viewing.water_body_type || '—'}</div></div>
              <div><span className="text-slate-400">Laboratory</span><div className="font-semibold text-slate-800">{viewing.laboratory_name || '—'}</div></div>
              <div><span className="text-slate-400">Owner</span><div className="font-semibold text-slate-800">{viewing.owner_name || '—'}</div></div>
              <div><span className="text-slate-400">Samples</span><div className="font-semibold text-slate-800">{viewing.sample_count}</div></div>
              <div><span className="text-slate-400">Uploaded Images</span><div className="font-semibold text-slate-800">{viewing.image_count}</div></div>
            </div>
          </div>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={Boolean(deleting)}
        itemLabel={deleting?.title || ''}
        loading={saving}
        onCancel={() => setDeleting(null)}
        onConfirm={handleDelete}
      />
    </div>
  )
}
