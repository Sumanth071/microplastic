import { useAuth } from '../context/AuthContext'
import { Badge, Card, PageHeader } from '../components/ui'
import { Building2, Mail, Shield, User } from 'lucide-react'

export function ProfilePage() {
  const { user } = useAuth()
  if (!user) return null

  return (
    <div>
      <PageHeader title="User Profile" subtitle="Your laboratory identity, assigned role, and active permission grants." />
      <div className="grid lg:grid-cols-3 gap-5">
        <Card className="p-6">
          <div className="w-16 h-16 rounded-2xl bg-navy-900 text-white flex items-center justify-center mb-4">
            <User className="w-8 h-8" />
          </div>
          <h2 className="text-lg font-bold text-navy-900">{user.full_name}</h2>
          <div className="mt-1"><Badge tone="teal">{user.role_display_name}</Badge></div>
          <div className="mt-5 space-y-3 text-sm text-slate-600">
            <div className="flex items-center gap-2"><Mail className="w-4 h-4 text-slate-400" /> {user.email}</div>
            <div className="flex items-center gap-2"><Building2 className="w-4 h-4 text-slate-400" /> {user.laboratory_name || 'Global System Access'}</div>
            <div className="flex items-center gap-2"><Shield className="w-4 h-4 text-slate-400" /> Role code: <code className="text-xs bg-slate-100 px-1.5 py-0.5 rounded">{user.role}</code></div>
          </div>
        </Card>

        <Card className="p-6 lg:col-span-2">
          <h3 className="text-sm font-bold text-navy-900 mb-3">Granted RBAC Permissions ({user.permissions.length})</h3>
          <div className="flex flex-wrap gap-2">
            {user.permissions.map((perm) => (
              <span
                key={perm}
                className="px-2.5 py-1 rounded-md bg-slate-100 border border-slate-200 text-xs font-mono text-slate-700"
              >
                {perm}
              </span>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
