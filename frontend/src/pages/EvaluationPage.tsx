import { useEffect, useState } from 'react'
import { AlertCircle, CheckCircle2 } from 'lucide-react'
import { api } from '../services/api'
import { Badge, Card, PageHeader, StatusBadge } from '../components/ui'

export function EvaluationPage() {
  const [data, setData] = useState<any>(null)

  useEffect(() => {
    api.get('/evaluation').then((r) => setData(r.data))
  }, [])

  const items = data?.items || []
  const models = data?.models || []

  return (
    <div>
      <PageHeader
        title="AI Model Evaluation"
        subtitle="Genuine ground-truth evaluation metrics for YOLO Object Detection and MNv4-Conv-M-FPN Semantic Segmentation."
        badge={
          data?.has_evaluated_records ? <Badge tone="emerald">EVALUATED</Badge> : <Badge tone="slate">NOT EVALUATED</Badge>
        }
      />

      <Card className={`p-4 mb-5 border ${data?.has_evaluated_records ? 'border-emerald-200 bg-emerald-50/50' : 'border-slate-300 bg-slate-50'}`}>
        <div className="flex items-start gap-2.5 text-sm">
          {data?.has_evaluated_records ? (
            <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
          ) : (
            <AlertCircle className="w-5 h-5 text-slate-600 shrink-0 mt-0.5" />
          )}
          <div>
            <div className="font-bold text-navy-900">
              {data?.has_evaluated_records ? 'Ground-Truth Evaluation Records Available' : 'Evaluation Status: NOT EVALUATED'}
            </div>
            <p className="text-xs text-slate-600 mt-0.5">
              {data?.message || 'Evaluation metrics are strictly calculated from ground-truth annotations and model predictions. No artificial accuracy percentages are displayed.'}
            </p>
          </div>
        </div>
      </Card>

      {/* Configured Models Summary */}
      <div className="grid md:grid-cols-2 gap-4 mb-5">
        {models.map((m: any) => (
          <Card key={m.id} className="p-5">
            <div className="flex items-start justify-between gap-2">
              <div>
                <Badge tone={m.task_type === 'detection' ? 'blue' : 'purple'}>{m.task_type.toUpperCase()}</Badge>
                <h3 className="text-base font-bold text-navy-900 mt-2">{m.name}</h3>
                <p className="text-xs text-slate-500 mt-0.5">{m.architecture} • v{m.version}</p>
              </div>
              <StatusBadge status={m.configuration_status} />
            </div>
            <div className="mt-4 grid grid-cols-2 gap-2.5 text-xs">
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-400">Input Size</div>
                <div className="font-semibold text-slate-800">{m.input_size}×{m.input_size}</div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-400">Weights Path</div>
                <div className="font-mono text-[10px] truncate text-slate-700" title={m.weights_path}>{m.weights_path || 'Not set'}</div>
              </div>
            </div>
          </Card>
        ))}
      </div>

      {/* Metrics Specification Table */}
      <Card className="mb-5">
        <div className="p-4 border-b border-slate-200 font-bold text-sm text-navy-900">
          Evaluation Records ({items.length})
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-500 uppercase border-b">
              <tr>
                <th className="px-4 py-3">Model</th>
                <th className="px-4 py-3">Scope</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Prec / Rec / F1</th>
                <th className="px-4 py-3">mAP@0.5 / 0.5:0.95</th>
                <th className="px-4 py-3">mIoU / Dice / BF1</th>
                <th className="px-4 py-3">Dataset</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((ev: any) => (
                <tr key={ev.id}>
                  <td className="px-4 py-3 font-semibold">{ev.model_name} v{ev.model_version}</td>
                  <td className="px-4 py-3 uppercase font-semibold text-slate-600">{ev.metric_scope}</td>
                  <td className="px-4 py-3"><StatusBadge status={ev.evaluation_status} /></td>
                  <td className="px-4 py-3 tabular-nums">
                    {ev.precision != null ? `${ev.precision} / ${ev.recall} / ${ev.f1_score}` : 'NOT EVALUATED'}
                  </td>
                  <td className="px-4 py-3 tabular-nums">
                    {ev.map_50 != null ? `${ev.map_50} / ${ev.map_50_95}` : 'NOT EVALUATED'}
                  </td>
                  <td className="px-4 py-3 tabular-nums">
                    {ev.miou != null ? `${ev.miou} / ${ev.dice_score} / ${ev.boundary_f1 ?? '—'}` : 'NOT EVALUATED'}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{ev.dataset_name}</td>
                </tr>
              ))}
              {items.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-500">
                    <div className="font-semibold text-slate-700 mb-1">NOT EVALUATED</div>
                    Run validation against ground-truth annotated images (Detection boxes or Segmentation masks) to populate Precision, Recall, F1, mAP@0.5, mAP@0.5:0.95, mIoU, Dice, Boundary F1, and the Confusion Matrix.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
