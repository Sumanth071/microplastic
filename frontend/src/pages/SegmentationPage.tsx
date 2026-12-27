import { useEffect, useState } from 'react'
import { AlertTriangle, Play, Zap } from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useMode } from '../context/ModeContext'
import { useToast } from '../context/ToastContext'
import { CLASS_COLORS, PARTICLE_CLASSES, type DemoDataset, type DemoResult } from '../types'
import { Badge, Button, Card, ClassLegend, PageHeader, StatusBadge } from '../components/ui'

export function SegmentationPage() {
  const { isDemo, setMode } = useMode()
  const { hasPermission } = useAuth()
  const { notify } = useToast()

  const [modelStatus, setModelStatus] = useState<any>(null)
  const [images, setImages] = useState<any[]>([])
  const [selectedImageId, setSelectedImageId] = useState('')
  const [opacity, setOpacity] = useState(0.55)
  const [engine, setEngine] = useState<'auto' | 'classical_cv' | 'trained'>('auto')
  const [running, setRunning] = useState(false)
  const [liveJob, setLiveJob] = useState<any>(null)

  const [demoSamples, setDemoSamples] = useState<DemoDataset[]>([])
  const [selectedDemoId, setSelectedDemoId] = useState<number | null>(null)
  const [demoResult, setDemoResult] = useState<DemoResult | null>(null)

  useEffect(() => {
    const load = async () => {
      const [st, imgs, demos] = await Promise.all([
        api.get('/analysis/models/status'),
        api.get('/images', { params: { page_size: 50 } }),
        api.get('/demo/samples'),
      ])
      setModelStatus(st.data?.segmentation)
      setImages(imgs.data.items || [])
      if (imgs.data.items?.length) setSelectedImageId(String(imgs.data.items[0].id))
      setDemoSamples(demos.data.items || [])
      if (demos.data.items?.length) setSelectedDemoId(demos.data.items[0].id)
    }
    load()
  }, [])

  const runLiveSeg = async () => {
    if (!selectedImageId) return notify('error', 'Select an uploaded microscopic image.')
    setRunning(true)
    try {
      const res = await api.post('/analysis/segment', {
        image_id: Number(selectedImageId),
        engine,
        run_inline: true,
      })
      setLiveJob(res.data)
      if (res.data.status === 'model_not_configured') {
        notify('info', 'MODEL NOT CONFIGURED — switch engine to Auto or Classical CV, or configure MNv4-FPN weights.')
      } else if (res.data.status === 'completed') {
        notify('success', 'Semantic segmentation completed.')
      } else {
        notify('error', res.data.error_message || 'Segmentation failed.')
      }
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setRunning(false)
    }
  }

  const runDemoSeg = async () => {
    if (!selectedDemoId) return
    setRunning(true)
    try {
      const res = await api.post<DemoResult>('/demo/run', { demo_dataset_id: selectedDemoId })
      setDemoResult(res.data)
      notify('success', 'Quick Demo segmentation loaded (DEMO DATA).')
    } catch (err) {
      notify('error', getErrorMessage(err))
    } finally {
      setRunning(false)
    }
  }

  const activeDemo = demoResult || null
  const totalPx = activeDemo
    ? Object.values(activeDemo.pixel_counts || {}).reduce((a, b) => a + Number(b), 0)
    : 0

  return (
    <div>
      <PageHeader
        title="Semantic Segmentation"
        subtitle="MNv4-Conv-M-FPN architecture with P2 high-resolution feature fusion, boundary-aware auxiliary head, and class-aware augmentation."
        badge={
          isDemo ? <Badge tone="amber">QUICK DEMO — DEMO DATA</Badge> : <StatusBadge status={modelStatus?.status || 'loading'} />
        }
      />

      <Card className="p-4 mb-5 flex flex-wrap items-center justify-between gap-3">
        <ClassLegend />
        <div className="flex items-center gap-3 text-xs">
          <span className="font-semibold text-slate-700">Overlay Opacity:</span>
          <input
            type="range"
            min="0"
            max="1"
            step="0.05"
            value={opacity}
            onChange={(e) => setOpacity(Number(e.target.value))}
            className="w-32 accent-teal-600"
          />
          <span className="font-mono font-bold text-teal-700 w-10">{Math.round(opacity * 100)}%</span>
        </div>
      </Card>

      {isDemo ? (
        <div className="space-y-5">
          <Card className="p-5 border-amber-200 bg-amber-50/40 flex flex-col md:flex-row gap-4 md:items-end justify-between">
            <div className="flex-1">
              <label className="block text-xs font-bold text-amber-900 mb-1.5">Select Demo Sample</label>
              <select
                value={selectedDemoId || ''}
                onChange={(e) => { setSelectedDemoId(Number(e.target.value)); setDemoResult(null) }}
                className="w-full max-w-lg rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm"
              >
                {demoSamples.map((s) => (
                  <option key={s.id} value={s.id}>{s.sample_code} — {s.title} ({s.category_focus})</option>
                ))}
              </select>
            </div>
            <Button variant="amber" onClick={runDemoSeg} disabled={running}>
              <Zap className="w-4 h-4" /> {running ? 'Loading…' : 'RUN DEMO ANALYSIS'}
            </Button>
          </Card>

          {activeDemo && (
            <>
              <div className="grid lg:grid-cols-3 gap-4">
                <Card className="p-3.5">
                  <div className="flex justify-between mb-2"><span className="text-xs font-bold">Original Image</span><Badge tone="amber">DEMO DATA</Badge></div>
                  <img src={activeDemo.original_url} alt="Original" className="w-full rounded-lg border" />
                </Card>
                <Card className="p-3.5">
                  <div className="flex justify-between mb-2"><span className="text-xs font-bold">Segmentation Mask</span><Badge tone="amber">DEMO DATA</Badge></div>
                  <img src={activeDemo.mask_url} alt="Mask" className="w-full rounded-lg border bg-black" />
                </Card>
                <Card className="p-3.5">
                  <div className="flex justify-between mb-2"><span className="text-xs font-bold">Interactive Overlay ({Math.round(opacity * 100)}%)</span><Badge tone="amber">DEMO DATA</Badge></div>
                  <div className="relative rounded-lg overflow-hidden border">
                    <img src={activeDemo.original_url} alt="Base" className="w-full block" />
                    <img
                      src={activeDemo.mask_url}
                      alt="Overlay Mask"
                      style={{ opacity, mixBlendMode: 'screen' }}
                      className="absolute inset-0 w-full h-full object-cover pointer-events-none"
                    />
                  </div>
                </Card>
              </div>

              <Card className="p-5">
                <h3 className="text-sm font-bold text-navy-900 mb-3">
                  Class-Wise Pixel &amp; Area Distribution ({activeDemo.scale_um_per_px ? `Calibrated: ${activeDemo.scale_um_per_px} µm/px` : 'Uncalibrated'})
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 text-slate-500 uppercase">
                      <tr>
                        <th className="px-4 py-2.5">Class</th>
                        <th className="px-4 py-2.5 text-right">Pixels</th>
                        <th className="px-4 py-2.5 text-right">Image Share (%)</th>
                        <th className="px-4 py-2.5 text-right">Physical Area (µm²)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {[...PARTICLE_CLASSES, 'Background'].map((cls) => {
                        const px = Number(activeDemo.pixel_counts?.[cls] ?? 0)
                        const pct = totalPx > 0 ? ((px / totalPx) * 100).toFixed(2) : '0.00'
                        const phys = cls !== 'Background' && activeDemo.area_um2 ? activeDemo.area_um2[cls] : null
                        return (
                          <tr key={cls}>
                            <td className="px-4 py-2 font-semibold flex items-center gap-2">
                              <span className="w-3 h-3 rounded-sm border border-slate-300" style={{ backgroundColor: CLASS_COLORS[cls] }} />
                              {cls}
                            </td>
                            <td className="px-4 py-2 text-right tabular-nums">{px.toLocaleString()}</td>
                            <td className="px-4 py-2 text-right tabular-nums">{pct}%</td>
                            <td className="px-4 py-2 text-right tabular-nums">{phys != null ? phys.toLocaleString() : '—'}</td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              </Card>
            </>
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
                    MNv4-Conv-M-FPN Unavailable — Classical CV (OpenCV) Segmenter READY
                  </div>
                  <p className="text-xs text-slate-700 mt-0.5">
                    {modelStatus?.reason} In <strong>Auto</strong> mode, live uploads are segmented pixel-by-pixel with the built-in <strong>OpenCV Adaptive + Morphometric Engine</strong> (clearly labeled, not substituted as MNv4-Conv-M-FPN).
                  </p>
                </div>
              </div>
              <Button variant="amber" size="sm" onClick={() => setMode('demo')} className="shrink-0">
                <Zap className="w-3.5 h-3.5" /> Quick Demo
              </Button>
            </div>
          )}

          <Card className="p-5">
            <h3 className="text-sm font-bold text-navy-900 mb-3">Execute Live Semantic Segmentation</h3>
            <div className="flex flex-col md:flex-row gap-3 items-end">
              <div className="flex-1 w-full">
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
              <div className="w-full md:w-56">
                <label className="block text-xs font-semibold text-slate-700 mb-1">Engine</label>
                <select
                  value={engine}
                  onChange={(e) => setEngine(e.target.value as 'auto' | 'classical_cv' | 'trained')}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                >
                  <option value="auto">Auto (AI → OpenCV CV)</option>
                  <option value="classical_cv">Classical CV (OpenCV)</option>
                  <option value="trained">MNv4-FPN Only</option>
                </select>
              </div>
              <Button variant="teal" onClick={runLiveSeg} disabled={running || !hasPermission('analysis:run')}>
                <Play className="w-4 h-4" /> {running ? 'Running…' : 'Run Segmentation'}
              </Button>
            </div>
          </Card>

          {liveJob && (
            <Card className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-sm text-navy-900">Job {liveJob.job_code}</span>
                  {liveJob.segmentation?.weights_path === 'builtin:opencv-morphometrics' && (
                    <Badge tone="blue">CLASSICAL CV — OpenCV</Badge>
                  )}
                </div>
                <StatusBadge status={liveJob.status} />
              </div>
              {liveJob.error_message && (
                <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800">{liveJob.error_message}</div>
              )}
              {liveJob.segmentation && (
                <div className="space-y-4 mt-3">
                  <div className="grid md:grid-cols-3 gap-4">
                    <img src={liveJob.image_url} alt="Original" className="w-full rounded-lg border" />
                    <img src={liveJob.segmentation.mask_url} alt="Mask" className="w-full rounded-lg border bg-black" />
                    <div className="relative rounded-lg overflow-hidden border">
                      <img src={liveJob.image_url} alt="Base" className="w-full block" />
                      <img src={liveJob.segmentation.mask_url} alt="Mask Overlay" style={{ opacity, mixBlendMode: 'screen' }} className="absolute inset-0 w-full h-full object-cover" />
                    </div>
                  </div>
                  <div className="text-xs text-slate-600 grid grid-cols-3 sm:grid-cols-6 gap-2">
                    {[...PARTICLE_CLASSES, 'Background'].map((cls) => (
                      <div key={cls} className="p-2 rounded border border-slate-200 text-center">
                        <div className="font-semibold flex items-center justify-center gap-1">
                          <span className="w-2 h-2 rounded-sm" style={{ backgroundColor: CLASS_COLORS[cls] }} />
                          {cls}
                        </div>
                        <div className="font-mono text-navy-900 mt-0.5">
                          {liveJob.segmentation.class_area_percentages?.[cls] ?? 0}%
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
