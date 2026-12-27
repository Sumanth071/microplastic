import React, { useEffect, useRef, useState } from 'react'
import { UploadCloud, Trash2, Pencil, Search, Image as ImageIcon, ScanSearch } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { api, getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import {
  Badge,
  Button,
  Card,
  ConfirmDeleteModal,
  InputField,
  Modal,
  PageHeader,
  SelectField,
  TextAreaField,
} from '../components/ui'

interface ImageRecord {
  id: number
  image_code: string
  original_filename: string
  width_px: number
  height_px: number
  file_size_bytes: number
  magnification?: string
  microscope_model?: string
  illumination_mode?: string
  scale_um_per_px?: number | null
  notes?: string
  sample_code?: string
  sample_name?: string
  project_title?: string
  file_url: string
  created_at: string
}

export function ImageUploadPage() {
  const { hasPermission } = useAuth()
  const { notify } = useToast()
  const navigate = useNavigate()
  const fileRef = useRef<HTMLInputElement>(null)
  const canDelete = hasPermission('images:delete')

  const [samples, setSamples] = useState<Array<{ id: number; sample_code: string; name: string; project_title: string }>>([])
  const [images, setImages] = useState<ImageRecord[]>([])
  const [search, setSearch] = useState('')
  const [dragActive, setDragActive] = useState(false)
  const [selectedFiles, setSelectedFiles] = useState<File[]>([])
  const [previews, setPreviews] = useState<string[]>([])
  const [uploading, setUploading] = useState(false)

  const [form, setForm] = useState({
    sample_id: '',
    magnification: '40x',
    microscope_model: 'Olympus CX43 Brightfield',
    illumination_mode: 'Brightfield',
    scale_um_per_px: '',
    notes: '',
  })

  const [editing, setEditing] = useState<ImageRecord | null>(null)
  const [deleting, setDeleting] = useState<ImageRecord | null>(null)

  const load = async () => {
    const [sRes, iRes] = await Promise.all([
      api.get('/samples', { params: { page_size: 100 } }),
      api.get('/images', { params: { page_size: 50, search: search || undefined } }),
    ])
    setSamples(sRes.data.items || [])
    if (!form.sample_id && sRes.data.items?.length) {
      setForm((prev) => ({ ...prev, sample_id: String(sRes.data.items[0].id) }))
    }
    setImages(iRes.data.items || [])
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search])

  const handleFiles = (fileList: FileList | null) => {
    if (!fileList) return
    const valid = Array.from(fileList).filter((f) => /\.(jpe?g|png|tiff?)$/i.test(f.name))
    if (valid.length !== fileList.length) {
      notify('error', 'Only JPG, JPEG, PNG, and TIFF microscopic images are accepted.')
    }
    setSelectedFiles((prev) => [...prev, ...valid])
    valid.forEach((f) => {
      if (/\.(jpe?g|png)$/i.test(f.name)) {
        const url = URL.createObjectURL(f)
        setPreviews((prev) => [...prev, url])
      } else {
        setPreviews((prev) => [...prev, ''])
      }
    })
  }

  const clearQueue = () => {
    previews.forEach((u) => u && URL.revokeObjectURL(u))
    setSelectedFiles([])
    setPreviews([])
  }

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedFiles.length) return notify('error', 'Select at least one image to upload.')
    if (!form.sample_id) return notify('error', 'Select a target laboratory sample.')
    setUploading(true)
    try {
      const fd = new FormData()
      selectedFiles.forEach((f) => fd.append('files', f))
      fd.append('sample_id', form.sample_id)
      if (form.magnification) fd.append('magnification', form.magnification)
      if (form.microscope_model) fd.append('microscope_model', form.microscope_model)
      if (form.illumination_mode) fd.append('illumination_mode', form.illumination_mode)
      if (form.scale_um_per_px) fd.append('scale_um_per_px', form.scale_um_per_px)
      if (form.notes) fd.append('notes', form.notes)
      const res = await api.post('/images/upload', fd)
      notify('success', `Uploaded ${res.data.uploaded} microscopic image(s).`)
      clearQueue()
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setUploading(false)
    }
  }

  const saveEdit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editing) return
    try {
      await api.put(`/images/${editing.id}`, {
        magnification: editing.magnification,
        microscope_model: editing.microscope_model,
        illumination_mode: editing.illumination_mode,
        scale_um_per_px: editing.scale_um_per_px || null,
        notes: editing.notes,
      })
      notify('success', 'Image metadata updated.')
      setEditing(null)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const confirmDelete = async () => {
    if (!deleting) return
    try {
      await api.delete(`/images/${deleting.id}`)
      notify('success', 'Image deleted.')
      setDeleting(null)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  return (
    <div>
      <PageHeader
        title="Microscopic Image Upload"
        subtitle="Drag-and-drop JPG, JPEG, PNG, or TIFF microscopy captures with optional scale calibration (µm/px)."
      />

      <div className="grid lg:grid-cols-3 gap-5 mb-6">
        {/* Dropzone */}
        <Card className="p-5 lg:col-span-2">
          <div
            onDragOver={(e) => { e.preventDefault(); setDragActive(true) }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => { e.preventDefault(); setDragActive(false); handleFiles(e.dataTransfer.files) }}
            onClick={() => fileRef.current?.click()}
            className={`cursor-pointer border-2 border-dashed rounded-xl p-10 text-center transition-colors ${
              dragActive ? 'border-teal-600 bg-teal-50' : 'border-slate-300 bg-slate-50/70 hover:border-teal-500'
            }`}
          >
            <input
              ref={fileRef}
              type="file"
              multiple
              accept=".jpg,.jpeg,.png,.tif,.tiff"
              className="hidden"
              onChange={(e) => handleFiles(e.target.files)}
            />
            <UploadCloud className="w-10 h-10 text-teal-600 mx-auto mb-3" />
            <div className="text-sm font-bold text-navy-900">Drop microscopic images here, or click to browse</div>
            <div className="text-xs text-slate-500 mt-1">Supports JPG, JPEG, PNG, TIFF — multiple files up to 50 MB each</div>
          </div>

          {selectedFiles.length > 0 && (
            <div className="mt-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold text-slate-700">Queued Files ({selectedFiles.length})</span>
                <button onClick={clearQueue} className="text-xs text-rose-600 hover:underline">Clear queue</button>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {selectedFiles.map((f, idx) => (
                  <div key={`${f.name}-${idx}`} className="border border-slate-200 rounded-lg overflow-hidden bg-slate-100">
                    {previews[idx] ? (
                      <img src={previews[idx]} alt={f.name} className="w-full h-24 object-cover" />
                    ) : (
                      <div className="h-24 flex items-center justify-center text-slate-400">
                        <ImageIcon className="w-7 h-7" />
                      </div>
                    )}
                    <div className="p-1.5 text-[10px] truncate bg-white text-slate-700">{f.name}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>

        {/* Metadata form */}
        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">Capture Metadata</h3>
          <form onSubmit={handleUpload} className="space-y-3">
            <SelectField label="Target Sample" required value={form.sample_id} onChange={(e) => setForm({ ...form, sample_id: e.target.value })}>
              {samples.map((s) => (
                <option key={s.id} value={s.id}>{s.sample_code} — {s.name}</option>
              ))}
            </SelectField>
            <div className="grid grid-cols-2 gap-2.5">
              <InputField label="Magnification" placeholder="40x" value={form.magnification} onChange={(e) => setForm({ ...form, magnification: e.target.value })} />
              <InputField label="Scale (µm/px)" type="number" step="0.001" placeholder="Optional" value={form.scale_um_per_px} onChange={(e) => setForm({ ...form, scale_um_per_px: e.target.value })} />
            </div>
            <InputField label="Microscope Model" value={form.microscope_model} onChange={(e) => setForm({ ...form, microscope_model: e.target.value })} />
            <SelectField label="Illumination" value={form.illumination_mode} onChange={(e) => setForm({ ...form, illumination_mode: e.target.value })}>
              <option>Brightfield</option>
              <option>Darkfield</option>
              <option>Polarized Light</option>
              <option>Fluorescence (Nile Red)</option>
              <option>Stereomicroscopy</option>
            </SelectField>
            <TextAreaField label="Notes" rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
            <p className="text-[11px] text-slate-500">
              Leave Scale blank if uncalibrated; analysis will strictly report pixel area (`px²`) rather than assuming µm².
            </p>
            <Button type="submit" variant="teal" className="w-full" disabled={uploading}>
              {uploading ? 'Uploading…' : `Upload ${selectedFiles.length || ''} Image(s)`}
            </Button>
          </form>
        </Card>
      </div>

      {/* Uploaded Images Gallery */}
      <Card>
        <div className="p-4 border-b border-slate-200 flex items-center justify-between gap-3">
          <h3 className="text-sm font-bold text-navy-900">Uploaded Microscopic Images ({images.length})</h3>
          <div className="relative w-64">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search image ID or filename…"
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-xs"
            />
          </div>
        </div>
        {images.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">No microscopic images uploaded yet.</div>
        ) : (
          <div className="p-4 grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {images.map((img) => (
              <div key={img.id} className="border border-slate-200 rounded-xl overflow-hidden bg-white flex flex-col">
                <img src={img.file_url} alt={img.original_filename} className="w-full h-36 object-cover bg-slate-100" />
                <div className="p-3 flex-1 flex flex-col">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-semibold text-navy-900">{img.image_code}</span>
                    {img.scale_um_per_px ? (
                      <Badge tone="emerald">{img.scale_um_per_px} µm/px</Badge>
                    ) : (
                      <Badge tone="slate">Uncalibrated</Badge>
                    )}
                  </div>
                  <div className="text-xs font-medium text-slate-700 truncate mt-1">{img.original_filename}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5">
                    {img.width_px}×{img.height_px} px • {img.magnification || '—'} • {img.sample_code}
                  </div>
                  <div className="mt-3 pt-2 border-t border-slate-100 flex items-center justify-between">
                    <Button size="sm" variant="teal" onClick={() => navigate('/detection')}>
                      <ScanSearch className="w-3.5 h-3.5" /> Analyze
                    </Button>
                    <div className="flex gap-1">
                      <button onClick={() => setEditing(img)} className="p-1.5 rounded hover:bg-slate-100 text-slate-600"><Pencil className="w-3.5 h-3.5" /></button>
                      {canDelete && (
                        <button onClick={() => setDeleting(img)} className="p-1.5 rounded hover:bg-rose-50 text-rose-600"><Trash2 className="w-3.5 h-3.5" /></button>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={Boolean(editing)} title="Edit Image Metadata" onClose={() => setEditing(null)}>
        {editing && (
          <form onSubmit={saveEdit} className="space-y-3">
            <InputField label="Magnification" value={editing.magnification || ''} onChange={(e) => setEditing({ ...editing, magnification: e.target.value })} />
            <InputField label="Microscope Model" value={editing.microscope_model || ''} onChange={(e) => setEditing({ ...editing, microscope_model: e.target.value })} />
            <InputField label="Scale Calibration (µm/px)" type="number" step="0.001" value={editing.scale_um_per_px ?? ''} onChange={(e) => setEditing({ ...editing, scale_um_per_px: e.target.value ? Number(e.target.value) : null })} />
            <TextAreaField label="Notes" rows={2} value={editing.notes || ''} onChange={(e) => setEditing({ ...editing, notes: e.target.value })} />
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" type="button" onClick={() => setEditing(null)}>Cancel</Button>
              <Button variant="teal" type="submit">Update Metadata</Button>
            </div>
          </form>
        )}
      </Modal>

      <ConfirmDeleteModal open={Boolean(deleting)} itemLabel={deleting?.original_filename || ''} onCancel={() => setDeleting(null)} onConfirm={confirmDelete} />
    </div>
  )
}
