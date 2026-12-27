import { useEffect, useState } from 'react'
import { AlertTriangle, FileText, Play, Trash2, Zap } from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useMode } from '../context/ModeContext'
import { useToast } from '../context/ToastContext'
import { CLASS_COLORS, PARTICLE_CLASSES, type DemoDataset, type DemoResult } from '../types'
import { Badge, Button, Card, ClassLegend, PageHeader, StatusBadge } from '../components/ui'

export function DetectionPage() {
  const { isDemo, setMode } = useMode()
  const { hasPermission } = useAuth()
  const { notify } = useToast()

  const [modelStatus, setModelStatus] = useState<any>(null)
  const [images, setImages] = useState<any[]>([])
  const [selectedImageId, setSelectedImageId] = useState('')
  const [conf, setConf] = useState(0.25)
  const [iou, setIou] = useState(0.45)
  const [engine, setEngine] = useState<'auto' | 'classical_cv' | 'trained'>('auto')
  const [running, setRunning] = useState(false)
  const [liveJob, setLiveJob] = useState<any>(null)
  const [detRecords, setDetRecords] = useState<any[]>([])

  // Quick demo state
  const [demoSamples, setDemoSamples] = useState<DemoDataset[]>([])
  const [selectedDemoId, setSelectedDemoId] = useState<number | null>(null)
  const [demoResult, setDemoResult] = useState<DemoResult | null>(null)

  const load = async () => {
    const [statusRes, imgRes, demoRes, detRes] = await Promise.all([
      api.get('/analysis/models/status'),
      api.get('/images', { params: { page_size: 50 } }),
      api.get('/demo/samples'),
      api.get('/analysis/detections'),
    ])
    setModelStatus(statusRes.data?.detection)
    setImages(imgRes.data.items || [])
    if (!selectedImageId && imgRes.data.items?.length) setSelectedImageId(String(imgRes.data.items[0].id))
    setDemoSamples(demoRes.data.items || [])
    if (!selectedDemoId && demoRes.data.items?.length) setSelectedDemoId(demoRes.data.items[0].id)
    setDetRecords(detRes.data.items || [])
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const runLiveDetection = async () => {
    if (!selectedImageId) return notify('error', 'Upload and select a microscopic image first.')
    setRunning(true)
    try {
      const res = await api.post('/analysis/detect', {
        image_id: Number(selectedImageId),
        conf_threshold: conf,
        iou_threshold: iou,
        engine,
        run_inline: true,
      })
      setLiveJob(res.data)
      if (res.data.status === 'model_not_configured') {
        notify('info', 'MODEL NOT CONFIGURED — switch engine to Auto or Classical CV, or add trained YOLO weights.')
      } else if (res.data.status === 'completed') {
        notify('success', `Detection completed (${res.data.total_particles} particles).`)
      } else {
        notify('error', res.data.error_message || 'Detection failed.')
      }
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setRunning(false)
    }
  }

  const runDemo = async () => {
    if (!selectedDemoId) return
    setRunning(true)
    try {
      const res = await api.post<DemoResult>('/demo/run', { demo_dataset_id: selectedDemoId })
      setDemoResult(res.data)
      notify('success', `Quick Demo executed — ${res.data.total_particles} precomputed detections (DEMO DATA).`)
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setRunning(false)
    }
  }

  const generateDemoPdf = async () => {
    if (!demoResult) return
    try {
      const res = await api.post('/reports/generate', {
        title: `Detection Report — ${demoResult.sample_code}`,
        report_type: 'pdf',
        data_mode: 'demo',
        demo_result_id: demoResult.id,
      })
      notify('success', 'PDF report generated.')
      window.open(res.data.download_url, '_blank')
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const deleteJob = async (jobId: number) => {
    try {
      await api.delete(`/analysis/${jobId}`)
      notify('success', 'Detection record removed.')
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const selectedDemo = demoSamples.find((s) => s.id === selectedDemoId)

  return (
    <div>
      <PageHeader
        title="Object Detection (YOLO)"
        subtitle="Five-class microplastic localization: Spheres, Fragments, Fibres, Films, and Foams."
        badge={
          isDemo ? <Badge tone="amber">QUICK DEMO — DEMO DATA</Badge> : <StatusBadge status={modelStatus?.status || 'loading'} />
        }
      />

      {isDemo ? (
        <div className="space-y-5">
          <Card className="p-5 border-amber-200 bg-amber-50/40">
            <div className="flex flex-col md:flex-row gap-4 md:items-end justify-between">
              <div className="flex-1">
                <label className="block text-xs font-bold text-amber-900 mb-1.5">
                  Select Quick Demo Microscopic Sample (Precomputed DEMO DATA)
                </label>
                <select
                  value={selectedDemoId || ''}
                  onChange={(e) => { setSelectedDemoId(Number(e.target.value)); setDemoResult(null) }}
                  className="w-full max-w-lg rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm"
                >
                  {demoSamples.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.sample_code} — {s.title} ({s.category_focus}, {s.total_particles} particles)
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex gap-2">
                <Button variant="amber" onClick={runDemo} disabled={running}>
                  <Zap className="w-4 h-4" /> {running ? 'Loading…' : 'RUN DEMO ANALYSIS'}
                </Button>
                {demoResult && hasPermission('reports:generate') && (
                  <Button variant="primary" onClick={generateDemoPdf}>
                    <FileText className="w-4 h-4" /> Download PDF
                  </Button>
                )}
              </div>
            </div>
          </Card>

          {(demoResult || selectedDemo) && (
            <div className="grid lg:grid-cols-2 gap-4">
              <Card className="p-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-navy-900 uppercase">Original Image</span>
                  <Badge tone="amber">DEMO DATA</Badge>
                </div>
                <img
                  src={demoResult?.original_url || selectedDemo?.original_url}
                  alt="Original"
                  className="w-full rounded-lg border border-slate-200 bg-slate-900"
                />
              </Card>
              <Card className="p-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-navy-900 uppercase">Precomputed Bounding Boxes</span>
                  <Badge tone="amber">DEMO DATA</Badge>
                </div>
                {demoResult ? (
                  <img
                    src={demoResult.detection_url}
                    alt="Detection"
                    className="w-full rounded-lg border border-slate-200 bg-slate-900"
                  />
                ) : (
                  <div className="h-[340px] flex items-center justify-center rounded-lg border border-dashed border-slate-300 text-sm text-slate-500">
                    Click <strong>&nbsp;RUN DEMO ANALYSIS&nbsp;</strong> to reveal precomputed detections.
                  </div>
                )}
              </Card>
            </div>
          )}

          {demoResult && (
            <Card className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div>
                  <h3 className="text-sm font-bold text-navy-900">
                    Detection Summary — {demoResult.total_particles} particles ({demoResult.processing_time_ms} ms)
                  </h3>
                  <p className="text-xs text-slate-500">Average Confidence: {demoResult.avg_confidence ? (demoResult.avg_confidence * 100).toFixed(1) + '%' : '—'}</p>
                </div>
                <ClassLegend />
              </div>
              <div className="grid grid-cols-5 gap-2.5 mb-4">
                {PARTICLE_CLASSES.map((cls) => (
                  <div key={cls} className="p-3 rounded-lg border border-slate-200 text-center">
                    <div className="flex items-center justify-center gap-1.5 text-xs font-semibold text-slate-600">
                      <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: CLASS_COLORS[cls] }} />
                      {cls}
                    </div>
                    <div className="text-xl font-extrabold text-navy-900 mt-1 tabular-nums">
                      {demoResult.class_counts?.[cls] ?? 0}
                    </div>
                  </div>
                ))}
              </div>
              <div className="overflow-x-auto max-h-72 overflow-y-auto border border-slate-200 rounded-lg">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-50 text-slate-500 uppercase sticky top-0">
                    <tr>
                      <th className="px-3 py-2">#</th>
                      <th className="px-3 py-2">Category</th>
                      <th className="px-3 py-2">Confidence</th>
                      <th className="px-3 py-2">Bounding Box [x1, y1, x2, y2]</th>
                      <th className="px-3 py-2 text-right">BBox Area (px²)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {demoResult.boxes.map((b) => (
                      <tr key={b.particle_index}>
                        <td className="px-3 py-2">{b.particle_index}</td>
                        <td className="px-3 py-2 font-semibold">{b.class_name}</td>
                        <td className="px-3 py-2 tabular-nums">{(b.confidence * 100).toFixed(1)}%</td>
                        <td className="px-3 py-2 font-mono text-slate-600">[{b.x1.toFixed(0)}, {b.y1.toFixed(0)}, {b.x2.toFixed(0)}, {b.y2.toFixed(0)}]</td>
                        <td className="px-3 py-2 text-right tabular-nums">{b.bbox_area_px.toFixed(0)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      ) : (
        <div className="space-y-5">
          {!modelStatus?.configured && (
            <div className="p-4 rounded-xl bg-teal-50/80 border border-teal-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-start gap-3">
                <AlertTriangle className="w-5 h-5 text-teal-700 shrink-0 mt-0.5" />
                <div>
                  <div className="text-sm font-bold text-navy-900">
                    YOLO Weights Not Found — Classical CV (OpenCV) Engine READY
                  </div>
                  <p className="text-xs text-slate-700 mt-0.5">
                    Trained YOLO weights (<code className="font-mono text-[11px]">{modelStatus?.weights_path || 'ml_models/detection/best.pt'}</code>) are not configured yet. In <strong>Auto</strong> mode, live uploads are analyzed using the built-in <strong>OpenCV Classical CV Morphometric Engine</strong> (clearly labeled, not claimed as YOLO).
                  </p>
                </div>
              </div>
              <Button variant="amber" size="sm" onClick={() => setMode('demo')} className="shrink-0">
                <Zap className="w-3.5 h-3.5" /> Quick Demo
              </Button>
            </div>
          )}

          <Card className="p-5">
            <h3 className="text-sm font-bold text-navy-900 mb-3">Execute Live Object Detection</h3>
            <div className="grid md:grid-cols-5 gap-4 items-end">
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-slate-700 mb-1">Uploaded Microscopic Image</label>
                <select
                  value={selectedImageId}
                  onChange={(e) => setSelectedImageId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                >
                  <option value="">Select image…</option>
                  {images.map((i) => (
                    <option key={i.id} value={i.id}>{i.image_code} — {i.original_filename}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Analysis Engine</label>
                <select
                  value={engine}
                  onChange={(e) => setEngine(e.target.value as 'auto' | 'classical_cv' | 'trained')}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white font-medium"
                >
                  <option value="auto">Auto (AI → OpenCV CV)</option>
                  <option value="classical_cv">Classical CV (OpenCV)</option>
                  <option value="trained">Trained YOLO Only</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Confidence Threshold: <span className="font-mono text-teal-700">{conf.toFixed(2)}</span>
                </label>
                <input type="range" min="0.05" max="0.95" step="0.05" value={conf} onChange={(e) => setConf(Number(e.target.value))} className="w-full accent-teal-600" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  IoU Threshold: <span className="font-mono text-teal-700">{iou.toFixed(2)}</span>
                </label>
                <input type="range" min="0.1" max="0.9" step="0.05" value={iou} onChange={(e) => setIou(Number(e.target.value))} className="w-full accent-teal-600" />
              </div>
            </div>
            <div className="mt-4 flex justify-end">
              <Button variant="teal" onClick={runLiveDetection} disabled={running || !hasPermission('analysis:run')}>
                <Play className="w-4 h-4" /> {running ? 'Running Inference…' : 'Run Live Detection'}
              </Button>
            </div>
          </Card>

          {liveJob && (
            <Card className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-navy-900">Job {liveJob.job_code}</span>
                  {liveJob.detection?.weights_path === 'builtin:opencv-morphometrics' && (
                    <Badge tone="blue">CLASSICAL CV — OpenCV</Badge>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={liveJob.status} />
                  {liveJob.status === 'completed' && hasPermission('reports:generate') && (
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={async () => {
                        const r = await api.post('/reports/generate', {
                          title: `Detection Report — ${liveJob.job_code}`,
                          report_type: 'pdf',
                          data_mode: 'live',
                          analysis_job_id: liveJob.id,
                        })
                        notify('success', 'PDF report generated.')
                        window.open(r.data.download_url, '_blank')
                      }}
                    >
                      <FileText className="w-3.5 h-3.5" /> PDF Report
                    </Button>
                  )}
                </div>
              </div>
              {liveJob.error_message && (
                <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800 mb-3">
                  {liveJob.error_message}
                </div>
              )}
              {liveJob.detection && (
                <div className="space-y-4">
                  <div className="grid md:grid-cols-2 gap-4">
                    <img src={liveJob.image_url} alt="Original" className="w-full rounded-lg border" />
                    <img src={liveJob.detection.annotated_image_url} alt="Detected" className="w-full rounded-lg border" />
                  </div>
                  <div className="grid grid-cols-5 gap-2">
                    {PARTICLE_CLASSES.map((cls) => (
                      <div key={cls} className="p-2.5 rounded-lg border border-slate-200 text-center">
                        <div className="flex items-center justify-center gap-1 text-xs font-semibold text-slate-600">
                          <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: CLASS_COLORS[cls] }} />
                          {cls}
                        </div>
                        <div className="text-lg font-extrabold text-navy-900 tabular-nums mt-0.5">
                          {liveJob.detection.class_counts?.[cls] ?? 0}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </Card>
          )}

          <Card>
            <div className="p-4 border-b border-slate-200 font-bold text-sm text-navy-900">
              Live Detection Records ({detRecords.length})
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-500 uppercase">
                  <tr>
                    <th className="px-4 py-2.5">Model</th>
                    <th className="px-4 py-2.5">Particles</th>
                    <th className="px-4 py-2.5">Avg Conf</th>
                    <th className="px-4 py-2.5">Thresholds</th>
                    <th className="px-4 py-2.5">Duration</th>
                    <th className="px-4 py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {detRecords.map((r) => (
                    <tr key={r.id}>
                      <td className="px-4 py-2.5 font-semibold">{r.model_name} v{r.model_version}</td>
                      <td className="px-4 py-2.5 tabular-nums">{r.total_particles}</td>
                      <td className="px-4 py-2.5 tabular-nums">{r.avg_confidence ? `${(r.avg_confidence * 100).toFixed(1)}%` : '—'}</td>
                      <td className="px-4 py-2.5 font-mono">conf={r.conf_threshold} iou={r.iou_threshold}</td>
                      <td className="px-4 py-2.5 tabular-nums">{r.processing_time_ms} ms</td>
                      <td className="px-4 py-2.5 text-right">
                        {hasPermission('analysis:delete') && (
                          <button onClick={() => deleteJob(r.job_id)} className="p-1 text-rose-600 hover:bg-rose-50 rounded"><Trash2 className="w-3.5 h-3.5" /></button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {detRecords.length === 0 && (
                    <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-500">No live YOLO detection records yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}
    </div>
  )
}
