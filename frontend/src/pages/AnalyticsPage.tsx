import { useEffect, useState } from 'react'
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { api } from '../services/api'
import { useMode } from '../context/ModeContext'
import { CLASS_COLORS, PARTICLE_CLASSES } from '../types'
import { Badge, Card, PageHeader } from '../components/ui'

export function AnalyticsPage() {
  const { mode, isDemo } = useMode()
  const [data, setData] = useState<any>(null)

  useEffect(() => {
    api.get('/analytics/dashboard', { params: { mode } }).then((r) => setData(r.data))
  }, [mode])

  const c = data?.charts
  const dist = c?.category_distribution || []
  const totalParticles = dist.reduce((acc: number, x: any) => acc + Number(x.count || 0), 0)

  return (
    <div>
      <PageHeader
        title="Morphological Analytics"
        subtitle="Comprehensive statistical distributions computed from persisted database records."
        badge={<Badge tone={isDemo ? 'amber' : 'teal'}>{data?.data_label || (isDemo ? 'DEMO DATA' : 'LIVE AI ANALYSIS')}</Badge>}
      />

      <div className="grid sm:grid-cols-5 gap-3 mb-5">
        {dist.map((item: any) => (
          <Card key={item.category} className="p-4 text-center">
            <div className="flex items-center justify-center gap-1.5 text-xs font-semibold text-slate-600">
              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
              {item.category}
            </div>
            <div className="text-2xl font-extrabold text-navy-900 mt-1 tabular-nums">{item.count}</div>
            <div className="text-[11px] font-semibold text-slate-500">{item.percentage}% share</div>
          </Card>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-4 mb-4">
        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">Morphological Distribution (Pie) — Total: {totalParticles}</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={dist.filter((d: any) => d.count > 0)} dataKey="count" nameKey="category" outerRadius={90} label>
                  {dist.filter((d: any) => d.count > 0).map((d: any) => (
                    <Cell key={d.category} fill={d.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">Category Counts (Bar)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dist}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                  {dist.map((d: any) => <Cell key={d.category} fill={d.color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">Analysis Trends (Line)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={c?.trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="particles" stroke="#0D9488" strokeWidth={2.5} />
                <Line type="monotone" dataKey="analyses" stroke="#0B1E3B" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-3">Particle Area Distribution (px²)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={c?.area_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="range" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0B1E3B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <Card className="p-5">
        <h3 className="text-sm font-bold text-navy-900 mb-3">Stacked Sample Comparison</h3>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={c?.sample_comparison || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="sample" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              {PARTICLE_CLASSES.map((cls) => (
                <Bar key={cls} dataKey={cls} stackId="x" fill={CLASS_COLORS[cls]} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>
    </div>
  )
}
