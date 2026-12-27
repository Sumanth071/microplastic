import React, { useEffect, useState } from 'react'
import { Pencil, RotateCcw, Trash2 } from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, InputField, Modal, PageHeader, StatusBadge, TextAreaField } from '../components/ui'

export function SettingsPage() {
  const { hasPermission } = useAuth()
  const { notify } = useToast()
  const canWriteModels = hasPermission('models:write')
  const canManageDemo = hasPermission('demo:manage')

  const [models, setModels] = useState<any[]>([])
  const [demoDatasets, setDemoDatasets] = useState<any[]>([])
  const [editingModel, setEditingModel] = useState<any>(null)

  const load = async () => {
    const [mRes, dRes] = await Promise.all([api.get('/models'), api.get('/demo/datasets')])
    setModels(mRes.data.items || [])
    setDemoDatasets(dRes.data.items || [])
  }

  useEffect(() => {
    load()
  }, [])

  const saveModel = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingModel) return
    try {
      await api.put(`/models/${editingModel.id}`, {
        weights_path: editingModel.weights_path,
        version: editingModel.version,
        input_size: Number(editingModel.input_size),
        conf_threshold: editingModel.conf_threshold ? Number(editingModel.conf_threshold) : null,
        iou_threshold: editingModel.iou_threshold ? Number(editingModel.iou_threshold) : null,
        description: editingModel.description,
      })
      notify('success', 'Model configuration updated.')
      setEditingModel(null)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const resetDemo = async () => {
    try {
      const res = await api.post('/demo/reset')
      notify('success', res.data.message)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const removeDemo = async (id: number) => {
    try {
      await api.delete(`/demo/datasets/${id}`)
      notify('success', 'Demo dataset removed.')
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  return (
    <div>
      <PageHeader
        title="Model & System Settings"
        subtitle="Configure trained AI weight paths without modifying frontend code, and manage Quick Demo datasets."
      />

      <Card className="mb-6">
        <div className="p-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-navy-900">AI Model Configurations</h3>
            <p className="text-xs text-slate-500">Drop trained `.pt` or `.pth` files into `ml_models/` and update paths here.</p>
          </div>
        </div>
        <div className="divide-y divide-slate-100">
          {models.map((m) => (
            <div key={m.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-bold text-sm text-navy-900">{m.name}</span>
                  <Badge tone="blue">{m.task_type.toUpperCase()}</Badge>
                  <StatusBadge status={m.configuration_status} />
                </div>
                <div className="text-xs text-slate-500 mt-1">{m.architecture} • v{m.version} • Input {m.input_size}px</div>
                <div className="text-[11px] font-mono text-slate-600 mt-0.5">Path: {m.weights_path || 'Not configured'}</div>
              </div>
              {canWriteModels && (
                <Button variant="secondary" size="sm" onClick={() => setEditingModel({ ...m })}>
                  <Pencil className="w-3.5 h-3.5" /> Edit Config
                </Button>
              )}
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <div className="p-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-navy-900">Quick Demo Datasets ({demoDatasets.length})</h3>
            <p className="text-xs text-slate-500">Synthetic precomputed samples tagged DEMO DATA — strictly isolated from live predictions.</p>
          </div>
          {canManageDemo && (
            <Button variant="amber" size="sm" onClick={resetDemo}>
              <RotateCcw className="w-3.5 h-3.5" /> Reset &amp; Reload Demo Data
            </Button>
          )}
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-500 uppercase border-b">
              <tr>
                <th className="px-4 py-2.5">Code</th>
                <th className="px-4 py-2.5">Title</th>
                <th className="px-4 py-2.5">Category</th>
                <th className="px-4 py-2.5">Particles</th>
                <th className="px-4 py-2.5">Scale</th>
                <th className="px-4 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {demoDatasets.map((d) => (
                <tr key={d.id}>
                  <td className="px-4 py-2.5 font-mono font-semibold">{d.sample_code}</td>
                  <td className="px-4 py-2.5 font-medium">{d.title}</td>
                  <td className="px-4 py-2.5"><Badge tone="amber">{d.category_focus}</Badge></td>
                  <td className="px-4 py-2.5 tabular-nums">{d.total_particles}</td>
                  <td className="px-4 py-2.5 tabular-nums">{d.scale_um_per_px} µm/px</td>
                  <td className="px-4 py-2.5 text-right">
                    {canManageDemo && (
                      <button onClick={() => removeDemo(d.id)} className="p-1 text-rose-600 hover:bg-rose-50 rounded"><Trash2 className="w-3.5 h-3.5" /></button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal open={Boolean(editingModel)} title="Update AI Model Configuration" onClose={() => setEditingModel(null)}>
        {editingModel && (
          <form onSubmit={saveModel} className="space-y-3">
            <InputField label="Weights File Path (.pt or .pth)" value={editingModel.weights_path || ''} onChange={(e) => setEditingModel({ ...editingModel, weights_path: e.target.value })} />
            <div className="grid grid-cols-2 gap-3">
              <InputField label="Version" value={editingModel.version} onChange={(e) => setEditingModel({ ...editingModel, version: e.target.value })} />
              <InputField label="Input Resolution (px)" type="number" value={editingModel.input_size} onChange={(e) => setEditingModel({ ...editingModel, input_size: e.target.value })} />
            </div>
            {editingModel.task_type === 'detection' && (
              <div className="grid grid-cols-2 gap-3">
                <InputField label="Default Conf Threshold" type="number" step="0.01" value={editingModel.conf_threshold ?? 0.25} onChange={(e) => setEditingModel({ ...editingModel, conf_threshold: e.target.value })} />
                <InputField label="Default IoU Threshold" type="number" step="0.01" value={editingModel.iou_threshold ?? 0.45} onChange={(e) => setEditingModel({ ...editingModel, iou_threshold: e.target.value })} />
              </div>
            )}
            <TextAreaField label="Description" rows={2} value={editingModel.description || ''} onChange={(e) => setEditingModel({ ...editingModel, description: e.target.value })} />
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" type="button" onClick={() => setEditingModel(null)}>Cancel</Button>
              <Button variant="teal" type="submit">Save Configuration</Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}
