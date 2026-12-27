import { useEffect, useState } from 'react'
import { AlertTriangle, Download, FileText, Play, RotateCcw, Zap } from 'lucide-react'
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell, CartesianGrid } from 'recharts'
import { api, getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useMode } from '../context/ModeContext'
import { useToast } from '../context/ToastContext'
import { CLASS_COLORS, PARTICLE_CLASSES, type DemoDataset, type DemoResult } from '../types'
import { Badge, Button, Card, ClassLegend, PageHeader, StatusBadge } from '../components/ui'

export function CombinedAnalysisPage() {
  const { isDemo, setMode } = useMode()
  const { hasPermission } = useAuth()
  const { notify } = useToast()

  const [demoSamples, setDemoSamples] = useState<DemoDataset[]>([])
  const [selectedDemoId, setSelectedDemoId] = useState<number | null>(null)
  const [demoResult, setDemoResult] = useState<DemoResult | null>(null)

  const [images, setImages] = useState<any[]>([])
  const [selectedImageId, setSelectedImageId] = useState('')
  const [modelStatus, setModelStatus] = useState<any>(null)
  const [liveJob, setLiveJob] = useState<any>(null)

  const [opacity, setOpacity] = useState(0.5)
  const [engine, setEngine] = useState<'auto' | 'classical_cv' | 'trained'>('auto')
  const [running, setRunning] = useState(false)

  const load = async () => {
    const [dRes, iRes, stRes] = await Promise.all([
      api.get('/demo/samples'),
      api.get('/images', { params: { page_size: 50 } }),
      api.get('/analysis/models/status'),
    ])
    setDemoSamples(dRes.data.items || [])
    if (!selectedDemoId && dRes.data.items?.length) setSelectedDemoId(dRes.data.items[0].id)
    setImages(iRes.data.items || [])
    if (!selectedImageId && iRes.data.items?.length) setSelectedImageId(String(iRes.data.items[0].id))
    setModelStatus(stRes.data)
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const runDemo = async (id?: number) => {
    const targetId = id ?? selectedDemoId
    if (!targetId) return
    setSelectedDemoId(targetId)
    setRunning(true)
    try {
      const res = await api.post<DemoResult>('/demo/run', { demo_dataset_id: targetId })
      setDemoResult(res.data)
      notify('success', `Demo combined analysis complete: ${res.data.total_particles} particles (DEMO DATA).`)
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setRunning(false)
    }
  }

  const resetDemo = async () => {
    try {
      await api.post('/demo/reset')
      notify('success', 'Demo dataset reset and reloaded.')
      setDemoResult(null)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const runLiveCombined = async () => {
    if (!selectedImageId) return notify('error', 'Select an uploaded microscopic image.')
    setRunning(true)
    try {
      const res = await api.post('/analysis/combined', { image_id: Number(selectedImageId), engine, run_inline: true })
      setLiveJob(res.data)
      if (res.data.status === 'model_not_configured') {
        notify('info', 'MODEL NOT CONFIGURED — switch engine to Auto or Classical CV, or configure trained weights.')
      } else if (res.data.status === 'completed') {
        notify('success', `Combined live analysis completed (${res.data.total_particles} particles).`)
      } else {
        notify('error', res.data.error_message || 'Combined analysis failed.')
      }
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setRunning(false)
    }
  }

  const exportReport = async (type: 'pdf' | 'csv') => {
    try {
      const payload = isDemo && demoResult
        ? { title: `Combined Analysis — ${demoResult.sample_code}`, report_type: type, data_mode: 'demo', demo_result_id: demoResult.id }
        : liveJob
        ? { title: `Combined Analysis — ${liveJob.job_code}`, report_type: type, data_mode: 'live', analysis_job_id: liveJob.id }
        : null
      if (!payload) return
      const res = await api.post('/reports/generate', payload)
      notify('success', `${type.toUpperCase()} report generated.`)
      window.open(res.data.download_url, '_blank')
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const activeCounts = isDemo ? demoResult?.class_counts : liveJob?.detection?.class_counts
  const chartData = PARTICLE_CLASSES.map((cls) => ({
    category: cls,
    count: Number(activeCounts?.[cls] ?? 0),
    color: CLASS_COLORS[cls],
  }))

  return (
    <div>
      <PageHeader
        title="Combined Particle Analysis"
        subtitle="Integrated YOLO detection + MNv4-Conv-M-FPN semantic segmentation with morphometric calibration."
        badge={isDemo ? <Badge tone="amber">QUICK DEMO — DEMO DATA</Badge> : <Badge tone="teal">LIVE AI ANALYSIS</Badge>}
        actions={
          isDemo && hasPermission('demo:manage') ? (
            <Button variant="secondary" size="sm" onClick={resetDemo}>
              <RotateCcw className="w-3.5 h-3.5" /> Reset Demo Dataset
            </Button>
          ) : undefined
        }
      />

      {isDemo ? (
        <div className="space-y-5">
          {/* Demo Gallery Selector */}
          <Card className="p-4">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div>
                <h3 className="text-sm font-bold text-navy-900">Quick Demo Sample Gallery ({demoSamples.length} precomputed samples)</h3>
                <p className="text-xs text-slate-500">Click any sample card and press RUN DEMO ANALYSIS for instant presentation results.</p>
              </div>
              <Button variant="amber" onClick={() => runDemo()} disabled={running}>
                <Zap className="w-4 h-4" /> {running ? 'Loading…' : 'RUN DEMO ANALYSIS'}
              </Button>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-2.5">
              {demoSamples.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => { setSelectedDemoId(s.id); runDemo(s.id) }}
                  className={`text-left rounded-lg overflow-hidden border transition-all ${
                    selectedDemoId === s.id
                      ? 'border-amber-500 ring-2 ring-amber-400/50 shadow-sm'
                      : 'border-slate-200 hover:border-teal-400'
                  }`}
                >
                  <img src={s.original_url} alt={s.title} className="w-full h-16 object-cover" />
                  <div className="p-1.5 bg-white">
                    <div className="text-[10px] font-bold text-navy-900 truncate">{s.sample_code}</div>
                    <div className="text-[9px] text-slate-500 truncate">{s.category_focus} • {s.total_particles} pcs</div>
                  </div>
                </button>
              ))}
            </div>
          </Card>

          {demoResult && (
            <>
              <Card className="p-4 flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3 flex-wrap">
                  <ClassLegend />
                  <Badge tone="amber">DEMO DATA</Badge>
                </div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-xs font-semibold text-slate-600">Mask Opacity:</span>
                  <input type="range" min="0" max="1" step="0.05" value={opacity} onChange={(e) => setOpacity(Number(e.target.value))} className="w-24 accent-teal-600" />
                  {hasPermission('reports:generate') && (
                    <>
                      <Button variant="primary" size="sm" onClick={() => exportReport('pdf')}>
                        <FileText className="w-3.5 h-3.5" /> PDF Report
                      </Button>
                      <Button variant="secondary" size="sm" onClick={() => exportReport('csv')}>
                        <Download className="w-3.5 h-3.5" /> CSV
                      </Button>
                    </>
                  )}
                </div>
              </Card>

              {/* 4-Panel Scientific Comparison Viewer */}
              <div className="grid md:grid-cols-2 xl:grid-cols-4 gap-3.5">
                <Card className="p-3">
                  <div className="text-xs font-bold text-navy-900 mb-1.5">1. Original Image</div>
                  <img src={demoResult.original_url} alt="Original" className="w-full rounded-lg border" />
                </Card>
                <Card className="p-3">
                  <div className="text-xs font-bold text-navy-900 mb-1.5">2. Detection Output</div>
                  <img src={demoResult.detection_url} alt="Detection" className="w-full rounded-lg border" />
                </Card>
                <Card className="p-3">
                  <div className="text-xs font-bold text-navy-900 mb-1.5">3. Segmentation Mask</div>
                  <img src={demoResult.mask_url} alt="Mask" className="w-full rounded-lg border bg-black" />
                </Card>
                <Card className="p-3">
                  <div className="text-xs font-bold text-navy-900 mb-1.5">4. Combined Overlay</div>
                  <div className="relative rounded-lg overflow-hidden border">
                    <img src={demoResult.original_url} alt="Base" className="w-full block" />
                    <img src={demoResult.mask_url} alt="Mask" style={{ opacity, mixBlendMode: 'screen' }} className="absolute inset-0 w-full h-full object-cover" />
                    <img src={demoResult.combined_url} alt="Combined" style={{ opacity: Math.min(1, opacity + 0.35) }} className="absolute inset-0 w-full h-full object-cover" />
                  </div>
                </Card>
              </div>

              <div className="grid lg:grid-cols-3 gap-4">
                <Card className="p-4">
                  <h3 className="text-sm font-bold text-navy-900 mb-2">Category Breakdown</h3>
                  <div className="h-52">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                        <YAxis tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Bar dataKey="count" radius={[5, 5, 0, 0]}>
                          {chartData.map((d) => <Cell key={d.category} fill={d.color} />)}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="mt-2 pt-2 border-t text-xs text-slate-600 grid grid-cols-2 gap-2">
                    <div>Total: <strong className="text-navy-900">{demoResult.total_particles}</strong></div>
                    <div>Duration: <strong>{demoResult.processing_time_ms} ms</strong></div>
                    <div>Calibration: <strong>{demoResult.scale_um_per_px ? `${demoResult.scale_um_per_px} µm/px` : 'None'}</strong></div>
                    <div>Avg Conf: <strong>{demoResult.avg_confidence ? `${(demoResult.avg_confidence * 100).toFixed(1)}%` : '—'}</strong></div>
                  </div>
                </Card>

                <Card className="p-4 lg:col-span-2">
                  <h3 className="text-sm font-bold text-navy-900 mb-2">Combined Particle Morphometrics (DEMO DATA)</h3>
                  <div className="overflow-x-auto max-h-64 overflow-y-auto border border-slate-200 rounded-lg">
                    <table className="w-full text-xs text-left">
                      <thead className="bg-slate-50 text-slate-500 uppercase sticky top-0">
                        <tr>
                          <th className="px-3 py-2">#</th>
                          <th className="px-3 py-2">Category</th>
                          <th className="px-3 py-2">Conf</th>
                          <th className="px-3 py-2 text-right">Mask (px²)</th>
                          <th className="px-3 py-2 text-right">Area (µm²)</th>
                          <th className="px-3 py-2 text-right">Eq. Ø (µm)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {demoResult.boxes.map((b) => (
                          <tr key={b.particle_index}>
                            <td className="px-3 py-1.5">{b.particle_index}</td>
                            <td className="px-3 py-1.5 font-semibold">{b.class_name}</td>
                            <td className="px-3 py-1.5 tabular-nums">{(b.confidence * 100).toFixed(1)}%</td>
                            <td className="px-3 py-1.5 text-right tabular-nums">{b.mask_area_px?.toFixed(0) ?? '—'}</td>
                            <td className="px-3 py-1.5 text-right tabular-nums">{b.physical_area_um2?.toFixed(1) ?? 'Uncal.'}</td>
                            <td className="px-3 py-1.5 text-right tabular-nums">{b.equivalent_diameter_um?.toFixed(1) ?? 'Uncal.'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              </div>
            </>
          )}
        </div>
      ) : (
        <div className="space-y-5">
          {!modelStatus?.live_ready && (
            <div className="p-4 rounded-xl bg-teal-50/80 border border-teal-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-start gap-3">
                <AlertTriangle className="w-5 h-5 text-teal-700 shrink-0 mt-0.5" />
                <div>
                  <div className="text-sm font-bold text-navy-900">
                    Classical CV (OpenCV) Combined Pipeline READY
                  </div>
                  <p className="text-xs text-slate-700 mt-0.5">
                    Trained weights status — YOLO: <strong>{modelStatus?.detection?.status}</strong> | MNv4-Conv-M-FPN: <strong>{modelStatus?.segmentation?.status}</strong>. In <strong>Auto</strong> mode, live uploads are processed end-to-end with the built-in <strong>OpenCV Morphometric Engine</strong> (clearly labeled, never claimed as trained neural models).
                  </p>
                </div>
              </div>
              <Button variant="amber" size="sm" onClick={() => setMode('demo')} className="shrink-0">
                <Zap className="w-3.5 h-3.5" /> Quick Demo
              </Button>
            </div>
          )}

          <Card className="p-5 flex flex-col md:flex-row gap-3 items-end">
            <div className="flex-1 w-full">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Uploaded Microscopic Image</label>
              <select
                value={selectedImageId}
                onChange={(e) => setSelectedImageId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                <option value="">Select image…</option>
                {images.map((i) => (
                  <option key={i.id} value={i.id}>{i.image_code} — {i.original_filename} {i.scale_um_per_px ? `(${i.scale_um_per_px} µm/px)` : '(uncalibrated)'}</option>
                ))}
              </select>
            </div>
            <div className="w-full md:w-56">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Engine</label>
              <select
                value={engine}
                onChange={(e) => setEngine(e.target.value as 'auto' | 'classical_cv' | 'trained')}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                <option value="auto">Auto (AI → OpenCV CV)</option>
                <option value="classical_cv">Classical CV (OpenCV)</option>
                <option value="trained">Trained AI Only</option>
              </select>
            </div>
            <Button variant="teal" onClick={runLiveCombined} disabled={running || !hasPermission('analysis:run')}>
              <Play className="w-4 h-4" /> {running ? 'Processing…' : 'Run Combined Live Analysis'}
            </Button>
          </Card>

          {liveJob && (
            <Card className="p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-navy-900">Job {liveJob.job_code}</span>
                  {liveJob.detection?.weights_path === 'builtin:opencv-morphometrics' && (
                    <Badge tone="blue">CLASSICAL CV — OpenCV</Badge>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={liveJob.status} />
                  {liveJob.status === 'completed' && hasPermission('reports:generate') && (
                    <>
                      <Button variant="primary" size="sm" onClick={() => exportReport('pdf')}>
                        <FileText className="w-3.5 h-3.5" /> PDF Report
                      </Button>
                      <Button variant="secondary" size="sm" onClick={() => exportReport('csv')}>
                        <Download className="w-3.5 h-3.5" /> CSV
                      </Button>
                    </>
                  )}
                </div>
              </div>
              {liveJob.error_message && (
                <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800">{liveJob.error_message}</div>
              )}
              {liveJob.detection && liveJob.segmentation && (
                <>
                  <div className="grid md:grid-cols-2 xl:grid-cols-4 gap-3">
                    <div>
                      <div className="text-[11px] font-bold text-slate-600 mb-1">1. Original</div>
                      <img src={liveJob.image_url} alt="Original" className="w-full rounded-lg border" />
                    </div>
                    <div>
                      <div className="text-[11px] font-bold text-slate-600 mb-1">2. Detection</div>
                      <img src={liveJob.detection.annotated_image_url} alt="Detection" className="w-full rounded-lg border" />
                    </div>
                    <div>
                      <div className="text-[11px] font-bold text-slate-600 mb-1">3. Segmentation Mask</div>
                      <img src={liveJob.segmentation.mask_url} alt="Mask" className="w-full rounded-lg border bg-black" />
                    </div>
                    <div>
                      <div className="text-[11px] font-bold text-slate-600 mb-1">4. Combined Overlay</div>
                      <img src={liveJob.segmentation.combined_overlay_url || liveJob.segmentation.overlay_url} alt="Combined" className="w-full rounded-lg border" />
                    </div>
                  </div>
                  <div className="grid lg:grid-cols-3 gap-4">
                    <div className="h-48">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={chartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                          <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                          <YAxis tick={{ fontSize: 10 }} />
                          <Tooltip />
                          <Bar dataKey="count" radius={[5, 5, 0, 0]}>
                            {chartData.map((d) => <Cell key={d.category} fill={d.color} />)}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="lg:col-span-2 overflow-x-auto max-h-52 overflow-y-auto border border-slate-200 rounded-lg">
                      <table className="w-full text-xs text-left">
                        <thead className="bg-slate-50 text-slate-500 uppercase sticky top-0">
                          <tr>
                            <th className="px-3 py-2">#</th>
                            <th className="px-3 py-2">Category</th>
                            <th className="px-3 py-2">Shape Score</th>
                            <th className="px-3 py-2 text-right">Mask (px²)</th>
                            <th className="px-3 py-2 text-right">Area (µm²)</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {(liveJob.detection.particles || []).map((p: any) => (
                            <tr key={p.particle_index}>
                              <td className="px-3 py-1.5">{p.particle_index}</td>
                              <td className="px-3 py-1.5 font-semibold">{p.class_name}</td>
                              <td className="px-3 py-1.5 tabular-nums">{(p.confidence * 100).toFixed(1)}%</td>
                              <td className="px-3 py-1.5 text-right tabular-nums">{p.mask_area_px?.toFixed(0) ?? '—'}</td>
                              <td className="px-3 py-1.5 text-right tabular-nums">{p.physical_area_um2?.toFixed(1) ?? 'Uncal.'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </>
              )}
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
