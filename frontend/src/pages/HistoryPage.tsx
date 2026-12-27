import { useEffect, useState } from 'react'
import { Eye, FileText, RefreshCw, Trash2 } from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, Modal, PageHeader, StatusBadge } from '../components/ui'

export function HistoryPage() {
  const { hasPermission } = useAuth()
  const { notify } = useToast()
  const [tab, setTab] = useState<'live' | 'demo'>('demo')
  const [liveJobs, setLiveJobs] = useState<any[]>([])
  const [demoRuns, setDemoRuns] = useState<any[]>([])
  const [selectedLogs, setSelectedLogs] = useState<any>(null)

  const load = async () => {
    const [lRes, dRes] = await Promise.all([
      api.get('/analysis/history', { params: { page_size: 50 } }),
      api.get('/demo/results', { params: { page_size: 50 } }),
    ])
    setLiveJobs(lRes.data.items || [])
    setDemoRuns(dRes.data.items || [])
  }

  useEffect(() => {
    load()
    const timer = setInterval(load, 8000)
    return () => clearInterval(timer)
  }, [])

  const generateReport = async (item: any, mode: 'live' | 'demo') => {
    try {
      const res = await api.post('/reports/generate', {
        title: `Analysis Report — ${mode === 'demo' ? item.sample_code : item.job_code}`,
        report_type: 'pdf',
        data_mode: mode,
        analysis_job_id: mode === 'live' ? item.id : undefined,
        demo_result_id: mode === 'demo' ? item.id : undefined,
      })
      notify('success', 'PDF Report generated.')
      window.open(res.data.download_url, '_blank')
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const remove = async (id: number, mode: 'live' | 'demo') => {
    try {
      await api.delete(mode === 'demo' ? `/demo/results/${id}` : `/analysis/${id}`)
      notify('success', 'Record deleted.')
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  return (
    <div>
      <PageHeader
        title="Analysis History"
        subtitle="Live AI inference jobs and Quick Demo execution records are strictly separated."
        actions={<Button variant="secondary" size="sm" onClick={load}><RefreshCw className="w-3.5 h-3.5" /> Refresh</Button>}
      />

      <div className="flex gap-2 mb-4">
        <button
          onClick={() => setTab('live')}
          className={`px-4 py-2 rounded-lg text-xs font-bold border ${tab === 'live' ? 'bg-teal-600 text-white border-teal-600' : 'bg-white text-slate-600 border-slate-200'}`}
        >
          Live AI Jobs ({liveJobs.length})
        </button>
        <button
          onClick={() => setTab('demo')}
          className={`px-4 py-2 rounded-lg text-xs font-bold border ${tab === 'demo' ? 'bg-amber-400 text-slate-950 border-amber-400' : 'bg-white text-slate-600 border-slate-200'}`}
        >
          Quick Demo Records — DEMO DATA ({demoRuns.length})
        </button>
      </div>

      <Card>
        <div className="overflow-x-auto">
          {tab === 'live' ? (
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b">
                <tr>
                  <th className="px-4 py-3">Job ID</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Image</th>
                  <th className="px-4 py-3">Progress</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Particles</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {liveJobs.map((j) => (
                  <tr key={j.id}>
                    <td className="px-4 py-3 font-mono text-xs">{j.job_code}</td>
                    <td className="px-4 py-3 uppercase text-xs font-semibold">{j.analysis_type}</td>
                    <td className="px-4 py-3 text-xs">{j.image_filename || '—'}</td>
                    <td className="px-4 py-3 w-32">
                      <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
                        <div className="h-full bg-teal-600" style={{ width: `${j.progress_percent}%` }} />
                      </div>
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={j.status} /></td>
                    <td className="px-4 py-3 tabular-nums">{j.total_particles}</td>
                    <td className="px-4 py-3 text-right space-x-1">
                      <button onClick={() => setSelectedLogs(j)} className="p-1.5 rounded hover:bg-slate-100 text-slate-600"><Eye className="w-4 h-4" /></button>
                      {j.status === 'completed' && hasPermission('reports:generate') && (
                        <button onClick={() => generateReport(j, 'live')} className="p-1.5 rounded hover:bg-teal-50 text-teal-700"><FileText className="w-4 h-4" /></button>
                      )}
                      {hasPermission('analysis:delete') && (
                        <button onClick={() => remove(j.id, 'live')} className="p-1.5 rounded hover:bg-rose-50 text-rose-600"><Trash2 className="w-4 h-4" /></button>
                      )}
                    </td>
                  </tr>
                ))}
                {liveJobs.length === 0 && (
                  <tr><td colSpan={7} className="px-4 py-10 text-center text-slate-500 text-sm">No live AI jobs executed yet.</td></tr>
                )}
              </tbody>
            </table>
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="bg-amber-50/70 text-xs uppercase text-amber-900 border-b border-amber-200">
                <tr>
                  <th className="px-4 py-3">Result ID</th>
                  <th className="px-4 py-3">Demo Sample</th>
                  <th className="px-4 py-3">Data Source</th>
                  <th className="px-4 py-3">Particles</th>
                  <th className="px-4 py-3">Duration</th>
                  <th className="px-4 py-3">Executed By</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {demoRuns.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-mono text-xs">{r.result_code}</td>
                    <td className="px-4 py-3 font-semibold text-navy-900">{r.sample_code} — {r.sample_title}</td>
                    <td className="px-4 py-3"><Badge tone="amber">DEMO DATA</Badge></td>
                    <td className="px-4 py-3 tabular-nums font-semibold">{r.total_particles}</td>
                    <td className="px-4 py-3 tabular-nums text-xs">{r.processing_time_ms} ms</td>
                    <td className="px-4 py-3 text-xs text-slate-600">{r.executed_by_name}</td>
                    <td className="px-4 py-3 text-right space-x-1">
                      {hasPermission('reports:generate') && (
                        <button onClick={() => generateReport(r, 'demo')} className="p-1.5 rounded hover:bg-teal-50 text-teal-700" title="PDF Report"><FileText className="w-4 h-4" /></button>
                      )}
                      {hasPermission('analysis:delete') && (
                        <button onClick={() => remove(r.id, 'demo')} className="p-1.5 rounded hover:bg-rose-50 text-rose-600"><Trash2 className="w-4 h-4" /></button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </Card>

      <Modal open={Boolean(selectedLogs)} title={`Job Details — ${selectedLogs?.job_code || ''}`} onClose={() => setSelectedLogs(null)}>
        {selectedLogs && (
          <div className="space-y-3 text-xs">
            <div className="flex items-center justify-between"><StatusBadge status={selectedLogs.status} /><span>Step: {selectedLogs.current_step}</span></div>
            {selectedLogs.error_message && <div className="p-3 rounded bg-rose-50 border border-rose-200 text-rose-800">{selectedLogs.error_message}</div>}
            <pre className="p-3 rounded-lg bg-slate-950 text-slate-100 overflow-x-auto whitespace-pre-wrap text-[11px] leading-relaxed">
              {selectedLogs.processing_logs || 'No logs recorded.'}
            </pre>
          </div>
        )}
      </Modal>
    </div>
  )
}
