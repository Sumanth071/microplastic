import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  FolderKanban,
  FlaskConical,
  Image as ImageIcon,
  Crosshair,
  CheckCircle2,
  Clock,
  AlertOctagon,
  Users,
  Filter,
  Zap,
  RefreshCw,
} from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { api } from '../services/api'
import { useMode } from '../context/ModeContext'
import { CLASS_COLORS, PARTICLE_CLASSES } from '../types'
import { Badge, Button, Card, ClassLegend, PageHeader } from '../components/ui'

interface DashboardPayload {
  mode: string
  data_label: string
  kpis: {
    total_projects: number
    total_samples: number
    total_images: number
    total_detected_particles: number
    completed_analyses: number
    pending_analyses: number
    failed_analyses: number
    total_users: number
    demo_datasets_available: number
    live_particles: number
    demo_particles: number
  }
  charts: {
    category_distribution: Array<{ category: string; count: number; color: string; percentage: number }>
    trends: Array<{ date: string; analyses: number; particles: number }>
    project_comparison: Array<Record<string, string | number>>
    sample_comparison: Array<Record<string, string | number>>
    confidence_distribution: Array<{ range: string; count: number }>
    area_distribution: Array<{ range: string; count: number }>
    segmentation_accuracy: {
      evaluation_status: string
      miou: number | null
      dice_score: number | null
      evaluated_count: number
    }
  }
}

export function DashboardPage() {
  const { mode, isDemo } = useMode()
  const navigate = useNavigate()
  const [data, setData] = useState<DashboardPayload | null>(null)
  const [projects, setProjects] = useState<Array<{ id: number; title: string }>>([])
  const [samples, setSamples] = useState<Array<{ id: number; name: string; sample_code: string }>>([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({
    project_id: '',
    sample_id: '',
    category: '',
    status: '',
    date_from: '',
    date_to: '',
  })

  const loadData = async () => {
    setLoading(true)
    try {
      const params: Record<string, string> = { mode }
      Object.entries(filters).forEach(([k, v]) => {
        if (v) params[k] = v
      })
      const [dashRes, projRes, sampRes] = await Promise.all([
        api.get<DashboardPayload>('/analytics/dashboard', { params }),
        api.get('/projects', { params: { page_size: 100 } }),
        api.get('/samples', { params: { page_size: 100 } }),
      ])
      setData(dashRes.data)
      setProjects(projRes.data.items || [])
      setSamples(sampRes.data.items || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, filters.project_id, filters.sample_id, filters.category, filters.status, filters.date_from, filters.date_to])

  const k = data?.kpis
  const c = data?.charts

  const statCards = [
    { label: 'Research Projects', val: k?.total_projects ?? 0, icon: FolderKanban, tone: 'text-navy-900 bg-slate-100' },
    { label: 'Microscopic Samples', val: k?.total_samples ?? 0, icon: FlaskConical, tone: 'text-teal-700 bg-teal-50' },
    { label: 'Uploaded Images', val: k?.total_images ?? 0, icon: ImageIcon, tone: 'text-blue-700 bg-blue-50' },
    { label: 'Detected Particles', val: k?.total_detected_particles ?? 0, icon: Crosshair, tone: 'text-emerald-700 bg-emerald-50' },
    { label: 'Completed Analyses', val: k?.completed_analyses ?? 0, icon: CheckCircle2, tone: 'text-emerald-700 bg-emerald-50' },
    { label: 'Pending Analyses', val: k?.pending_analyses ?? 0, icon: Clock, tone: 'text-amber-700 bg-amber-50' },
    { label: 'Failed / Unconfigured', val: k?.failed_analyses ?? 0, icon: AlertOctagon, tone: 'text-rose-700 bg-rose-50' },
    { label: 'Registered Users', val: k?.total_users ?? 0, icon: Users, tone: 'text-purple-700 bg-purple-50' },
  ]

  return (
    <div>
      <PageHeader
        title="Laboratory Dashboard"
        subtitle="Live database-driven overview of microplastic detection, segmentation, and project activity."
        badge={
          <Badge tone={isDemo ? 'amber' : 'teal'}>
            {data?.data_label || (isDemo ? 'DEMO DATA' : 'LIVE AI ANALYSIS')}
          </Badge>
        }
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={loadData}>
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
            </Button>
            <Button variant="teal" size="sm" onClick={() => navigate(isDemo ? '/combined' : '/upload')}>
              <Zap className="w-3.5 h-3.5" /> {isDemo ? 'Run Demo Analysis' : 'Upload Images'}
            </Button>
          </>
        }
      />

      {/* Interactive Filters Bar */}
      <Card className="p-3.5 mb-5">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-600 mb-2.5">
          <Filter className="w-3.5 h-3.5 text-teal-600" /> Dashboard Filters
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
          <select
            value={filters.project_id}
            onChange={(e) => setFilters({ ...filters, project_id: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="">All Projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.title}</option>
            ))}
          </select>
          <select
            value={filters.sample_id}
            onChange={(e) => setFilters({ ...filters, sample_id: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="">All Samples</option>
            {samples.map((s) => (
              <option key={s.id} value={s.id}>{s.sample_code} — {s.name}</option>
            ))}
          </select>
          <select
            value={filters.category}
            onChange={(e) => setFilters({ ...filters, category: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="">All Categories</option>
            {PARTICLE_CLASSES.map((cls) => (
              <option key={cls} value={cls}>{cls}</option>
            ))}
          </select>
          <select
            value={filters.status}
            onChange={(e) => setFilters({ ...filters, status: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs bg-white"
          >
            <option value="">All Statuses</option>
            <option value="completed">Completed</option>
            <option value="pending">Pending</option>
            <option value="processing">Processing</option>
            <option value="failed">Failed</option>
            <option value="model_not_configured">Model Not Configured</option>
          </select>
          <input
            type="date"
            value={filters.date_from}
            onChange={(e) => setFilters({ ...filters, date_from: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs bg-white"
          />
          <input
            type="date"
            value={filters.date_to}
            onChange={(e) => setFilters({ ...filters, date_to: e.target.value })}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs bg-white"
          />
        </div>
      </Card>

      {/* 8 Live KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5 mb-5">
        {statCards.map((s) => {
          const Icon = s.icon
          return (
            <Card key={s.label} className="p-4 flex items-center justify-between hover:shadow-md transition-shadow">
              <div>
                <div className="text-xs font-medium text-slate-500">{s.label}</div>
                <div className="text-2xl font-extrabold text-navy-900 tabular-nums mt-1">
                  {loading && !data ? '—' : s.val}
                </div>
              </div>
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${s.tone}`}>
                <Icon className="w-5 h-5" />
              </div>
            </Card>
          )
        })}
      </div>

      {/* Color Legend Strip */}
      <div className="mb-4 px-1 flex items-center justify-between flex-wrap gap-2">
        <ClassLegend />
        {!isDemo && (k?.live_particles ?? 0) === 0 && (
          <span className="text-xs text-slate-500">
            No live AI detections yet — configure trained weights or switch to <strong>QUICK DEMO</strong> mode above.
          </span>
        )}
      </div>

      {/* Charts Grid */}
      <div className="grid lg:grid-cols-2 gap-4 mb-4">
        {/* 1. Microplastic Category Distribution */}
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-navy-900">1. Microplastic Category Distribution</h3>
            <Badge tone={isDemo ? 'amber' : 'slate'}>{isDemo ? 'DEMO DATA' : 'LIVE'}</Badge>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={(c?.category_distribution || []).filter((x) => x.count > 0)}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={88}
                  paddingAngle={3}
                  label={({ category, percentage }) => `${category} ${percentage}%`}
                >
                  {(c?.category_distribution || [])
                    .filter((x) => x.count > 0)
                    .map((entry) => (
                      <Cell key={entry.category} fill={entry.color} />
                    ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>

        {/* 2. Particle Detection Trends */}
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-navy-900">2. Particle Detection Trends</h3>
            <Badge tone={isDemo ? 'amber' : 'slate'}>{isDemo ? 'DEMO DATA' : 'LIVE'}</Badge>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={c?.trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="particles" stroke="#0D9488" strokeWidth={2.5} name="Particles" />
                <Line type="monotone" dataKey="analyses" stroke="#0B1E3B" strokeWidth={2} name="Analyses" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        {/* 3. Project-wise Particle Comparison */}
        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">3. Project-Wise Particle Comparison</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={c?.project_comparison || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="project" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                {PARTICLE_CLASSES.map((cls) => (
                  <Bar key={cls} dataKey={cls} stackId="a" fill={CLASS_COLORS[cls]} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        {/* 4. Sample-wise Particle Distribution */}
        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">4. Sample-Wise Particle Distribution</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={c?.sample_comparison || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="sample" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                {PARTICLE_CLASSES.map((cls) => (
                  <Bar key={cls} dataKey={cls} stackId="b" fill={CLASS_COLORS[cls]} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Bottom row: 5, 6, 7 */}
      <div className="grid lg:grid-cols-3 gap-4">
        {/* 5. Segmentation Accuracy (HONEST — never invented!) */}
        <Card className="p-5 flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-navy-900 mb-2">5. Segmentation Accuracy</h3>
            <p className="text-xs text-slate-500">MNv4-Conv-M-FPN (P2 + Boundary-Aware)</p>
          </div>
          {c?.segmentation_accuracy.evaluation_status === 'EVALUATED' ? (
            <div className="my-5 grid grid-cols-2 gap-3">
              <div className="p-3 rounded-lg bg-teal-50 border border-teal-200 text-center">
                <div className="text-xs text-teal-800 font-semibold">Mean IoU</div>
                <div className="text-2xl font-extrabold text-teal-900 tabular-nums">
                  {((c.segmentation_accuracy.miou ?? 0) * 100).toFixed(1)}%
                </div>
              </div>
              <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-center">
                <div className="text-xs text-emerald-800 font-semibold">Dice Score</div>
                <div className="text-2xl font-extrabold text-emerald-900 tabular-nums">
                  {((c.segmentation_accuracy.dice_score ?? 0) * 100).toFixed(1)}%
                </div>
              </div>
            </div>
          ) : (
            <div className="my-5 p-4 rounded-xl bg-slate-50 border border-dashed border-slate-300 text-center">
              <Badge tone="slate">NOT EVALUATED</Badge>
              <p className="text-xs text-slate-500 mt-2">
                Accuracy percentages are never fabricated. Upload ground-truth masks and run evaluation with trained weights.
              </p>
            </div>
          )}
          <Button variant="secondary" size="sm" onClick={() => navigate('/evaluation')}>
            View Model Evaluation
          </Button>
        </Card>

        {/* 6. Detection Confidence Distribution */}
        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">6. Detection Confidence Distribution</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={c?.confidence_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="range" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0D9488" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        {/* 7. Analysis Activity Over Time */}
        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">7. Analysis Activity Over Time</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={c?.trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area type="monotone" dataKey="analyses" stroke="#0B1E3B" fill="#0D9488" fillOpacity={0.2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  )
}
