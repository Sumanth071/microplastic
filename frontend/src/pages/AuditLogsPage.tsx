import { useEffect, useState } from 'react'
import { Search, ShieldCheck } from 'lucide-react'
import { api } from '../services/api'
import { Card, PageHeader, Pagination, StatusBadge } from '../components/ui'

export function AuditLogsPage() {
  const [items, setItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [search, setSearch] = useState('')

  useEffect(() => {
    api
      .get('/audit-logs', { params: { page, page_size: 20, search: search || undefined } })
      .then((r) => {
        setItems(r.data.items || [])
        setTotal(r.data.total || 0)
        setTotalPages(r.data.total_pages || 1)
      })
  }, [page, search])

  return (
    <div>
      <PageHeader
        title="Audit Logs"
        subtitle="Immutable security and operational activity log (Super Admin access only)."
      />
      <Card>
        <div className="p-4 border-b border-slate-200 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-600">
            <ShieldCheck className="w-4 h-4 text-teal-600" /> Tracked System Events
          </div>
          <div className="relative w-72">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2" />
            <input
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1) }}
              placeholder="Search user email, action, resource…"
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-xs"
            />
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-500 uppercase border-b">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((a) => (
                <tr key={a.id}>
                  <td className="px-4 py-2.5 text-slate-500 whitespace-nowrap">{a.created_at ? new Date(a.created_at).toLocaleString() : '—'}</td>
                  <td className="px-4 py-2.5 font-medium">{a.user_email || 'system'}</td>
                  <td className="px-4 py-2.5 font-mono font-semibold text-navy-900">{a.action}</td>
                  <td className="px-4 py-2.5 text-slate-600">{a.resource_type} {a.resource_id ? `#${a.resource_id}` : ''}</td>
                  <td className="px-4 py-2.5"><StatusBadge status={a.status} /></td>
                  <td className="px-4 py-2.5 font-mono text-slate-500">{a.ip_address || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination page={page} totalPages={totalPages} total={total} onChange={setPage} />
      </Card>
    </div>
  )
}
