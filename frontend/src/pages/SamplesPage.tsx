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

interface Sample {
  id: number
  sample_code: string
  name: string
  description?: string
  source_type?: string
  collection_location?: string
  collection_date?: string
  depth_meters?: number
  volume_liters?: number
  filter_pore_size_um?: number
  preservation_method?: string
  status: string
  project_id: number
  project_title?: string
  laboratory_name?: string
  image_count: number
}

export function SamplesPage() {
  const { hasPermission } = useAuth()
  const { notify } = useToast()
  const canWrite = hasPermission('samples:write')
  const canDelete = hasPermission('samples:delete')

  const [items, setItems] = useState<Sample[]>([])
  const [projects, setProjects] = useState<Array<{ id: number; title: string }>>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [search, setSearch] = useState('')
  const [projectFilter, setProjectFilter] = useState('')

  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<Sample | null>(null)
  const [viewing, setViewing] = useState<Sample | null>(null)
  const [deleting, setDeleting] = useState<Sample | null>(null)
  const [saving, setSaving] = useState(false)

  const [form, setForm] = useState({
    name: '',
    sample_code: '',
    project_id: '',
    source_type: 'Marine Water',
    collection_location: '',
    collection_date: '',
    depth_meters: '',
    volume_liters: '',
    filter_pore_size_um: '0.45',
    preservation_method: '',
    description: '',
    status: 'registered',
  })

  const load = async () => {
    const [sRes, pRes] = await Promise.all([
      api.get('/samples', {
        params: { page, page_size: 10, search: search || undefined, project_id: projectFilter || undefined },
      }),
      api.get('/projects', { params: { page_size: 100 } }),
    ])
    setItems(sRes.data.items)
    setTotal(sRes.data.total)
    setTotalPages(sRes.data.total_pages)
    setProjects(pRes.data.items || [])
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, search, projectFilter])

  const openCreate = () => {
    setEditing(null)
    setForm({
      name: '',
      sample_code: '',
      project_id: projects[0]?.id ? String(projects[0].id) : '',
      source_type: 'Marine Water',
      collection_location: '',
      collection_date: '',
      depth_meters: '',
      volume_liters: '',
      filter_pore_size_um: '0.45',
      preservation_method: '',
      description: '',
      status: 'registered',
    })
    setModalOpen(true)
  }

  const openEdit = (s: Sample) => {
    setEditing(s)
    setForm({
      name: s.name,
      sample_code: s.sample_code,
      project_id: String(s.project_id),
      source_type: s.source_type || 'Marine Water',
      collection_location: s.collection_location || '',
      collection_date: s.collection_date || '',
      depth_meters: s.depth_meters?.toString() || '',
      volume_liters: s.volume_liters?.toString() || '',
      filter_pore_size_um: s.filter_pore_size_um?.toString() || '',
      preservation_method: s.preservation_method || '',
      description: s.description || '',
      status: s.status,
    })
    setModalOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        ...form,
        project_id: Number(form.project_id),
        sample_code: form.sample_code || undefined,
        collection_date: form.collection_date || null,
        depth_meters: form.depth_meters ? Number(form.depth_meters) : null,
        volume_liters: form.volume_liters ? Number(form.volume_liters) : null,
        filter_pore_size_um: form.filter_pore_size_um ? Number(form.filter_pore_size_um) : null,
      }
      if (editing) {
        await api.put(`/samples/${editing.id}`, payload)
        notify('success', 'Sample updated.')
      } else {
        await api.post('/samples', payload)
        notify('success', 'Microscopic sample registered.')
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
      await api.delete(`/samples/${deleting.id}`)
      notify('success', 'Sample deleted.')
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
        title="Laboratory Samples"
        subtitle="Register field samples with collection coordinates, filter pore size, and preservation protocols."
        actions={
          canWrite && (
            <Button variant="teal" onClick={openCreate}>
              <Plus className="w-4 h-4" /> Register Sample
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
              placeholder="Search sample name, ID, location…"
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-sm"
            />
          </div>
          <select
            value={projectFilter}
            onChange={(e) => { setProjectFilter(e.target.value); setPage(1) }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm bg-white"
          >
            <option value="">All Research Projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.title}</option>
            ))}
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Sample ID</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Project</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Collection Date</th>
                <th className="px-4 py-3 text-center">Images</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((s) => (
                <tr key={s.id} className="hover:bg-slate-50/80">
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">{s.sample_code}</td>
                  <td className="px-4 py-3 font-semibold text-navy-900">{s.name}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">{s.project_title || '—'}</td>
                  <td className="px-4 py-3 text-slate-600">{s.source_type || '—'}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">{s.collection_date || '—'}</td>
                  <td className="px-4 py-3 text-center tabular-nums font-semibold">{s.image_count}</td>
                  <td className="px-4 py-3"><StatusBadge status={s.status} /></td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-1">
                      <button onClick={() => setViewing(s)} className="p-1.5 rounded hover:bg-slate-100 text-slate-600"><Eye className="w-4 h-4" /></button>
                      {canWrite && (
                        <button onClick={() => openEdit(s)} className="p-1.5 rounded hover:bg-teal-50 text-teal-700"><Pencil className="w-4 h-4" /></button>
                      )}
                      {canDelete && (
                        <button onClick={() => setDeleting(s)} className="p-1.5 rounded hover:bg-rose-50 text-rose-600"><Trash2 className="w-4 h-4" /></button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {items.length === 0 && (
                <tr><td colSpan={8} className="px-4 py-10 text-center text-slate-500">No samples found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} totalPages={totalPages} total={total} onChange={setPage} />
      </Card>

      <Modal open={modalOpen} title={editing ? 'Edit Laboratory Sample' : 'Register Microscopic Sample'} onClose={() => setModalOpen(false)} maxWidth="max-w-2xl">
        <form onSubmit={handleSave} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <InputField label="Sample Name" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            <InputField label="Sample Code (auto if blank)" value={form.sample_code} onChange={(e) => setForm({ ...form, sample_code: e.target.value })} disabled={Boolean(editing)} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <SelectField label="Research Project" required value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })}>
              {projects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
            </SelectField>
            <SelectField label="Source Type" value={form.source_type} onChange={(e) => setForm({ ...form, source_type: e.target.value })}>
              <option>Marine Water</option>
              <option>Freshwater</option>
              <option>Wastewater Effluent</option>
              <option>Sediment</option>
              <option>Tap Water</option>
              <option>Soil</option>
            </SelectField>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <InputField label="Collection Location / GPS" value={form.collection_location} onChange={(e) => setForm({ ...form, collection_location: e.target.value })} />
            <InputField label="Collection Date" type="date" value={form.collection_date} onChange={(e) => setForm({ ...form, collection_date: e.target.value })} />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <InputField label="Depth (m)" type="number" step="0.01" value={form.depth_meters} onChange={(e) => setForm({ ...form, depth_meters: e.target.value })} />
            <InputField label="Volume (L)" type="number" step="0.01" value={form.volume_liters} onChange={(e) => setForm({ ...form, volume_liters: e.target.value })} />
            <InputField label="Filter Pore (µm)" type="number" step="0.01" value={form.filter_pore_size_um} onChange={(e) => setForm({ ...form, filter_pore_size_um: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <InputField label="Preservation / Digestion Method" value={form.preservation_method} onChange={(e) => setForm({ ...form, preservation_method: e.target.value })} />
            <SelectField label="Status" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option value="registered">Registered</option>
              <option value="imaged">Imaged</option>
              <option value="analyzed">Analyzed</option>
              <option value="verified">Verified</option>
            </SelectField>
          </div>
          <TextAreaField label="Description" rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" type="button" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button variant="teal" type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save Sample'}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(viewing)} title="Sample Metadata" onClose={() => setViewing(null)}>
        {viewing && (
          <div className="space-y-3 text-sm">
            <div className="flex justify-between"><span className="font-mono text-xs bg-slate-100 px-2 py-0.5 rounded">{viewing.sample_code}</span><StatusBadge status={viewing.status} /></div>
            <h3 className="text-lg font-bold text-navy-900">{viewing.name}</h3>
            <p className="text-slate-600">{viewing.description || 'No description.'}</p>
            <div className="grid grid-cols-2 gap-3 pt-2 border-t text-xs">
              <div><span className="text-slate-400">Project</span><div className="font-semibold">{viewing.project_title}</div></div>
              <div><span className="text-slate-400">Location</span><div className="font-semibold">{viewing.collection_location || '—'}</div></div>
              <div><span className="text-slate-400">Depth / Volume</span><div className="font-semibold">{viewing.depth_meters ?? '—'} m / {viewing.volume_liters ?? '—'} L</div></div>
              <div><span className="text-slate-400">Filter Pore Size</span><div className="font-semibold">{viewing.filter_pore_size_um ?? '—'} µm</div></div>
              <div><span className="text-slate-400">Preservation</span><div className="font-semibold">{viewing.preservation_method || '—'}</div></div>
              <div><span className="text-slate-400">Images</span><div className="font-semibold">{viewing.image_count}</div></div>
            </div>
          </div>
        )}
      </Modal>

      <ConfirmDeleteModal open={Boolean(deleting)} itemLabel={deleting?.name || ''} loading={saving} onCancel={() => setDeleting(null)} onConfirm={handleDelete} />
    </div>
  )
}
