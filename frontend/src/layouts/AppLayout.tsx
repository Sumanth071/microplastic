import React, { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard,
  FolderKanban,
  FlaskConical,
  UploadCloud,
  ScanSearch,
  Layers,
  Microscope,
  History,
  Gauge,
  BarChart3,
  FileText,
  Users,
  Settings,
  ShieldCheck,
  LogOut,
  Menu,
  X,
  Zap,
  Cpu,
  UserCircle,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useMode } from '../context/ModeContext'
import { cn } from '../components/ui'

interface NavItem {
  to: string
  label: string
  icon: React.ElementType
  permission?: string
}

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, permission: 'analytics:read' },
  { to: '/projects', label: 'Research Projects', icon: FolderKanban, permission: 'projects:read' },
  { to: '/samples', label: 'Laboratory Samples', icon: FlaskConical, permission: 'samples:read' },
  { to: '/upload', label: 'Image Upload', icon: UploadCloud, permission: 'images:upload' },
  { to: '/detection', label: 'Object Detection', icon: ScanSearch, permission: 'analysis:read' },
  { to: '/segmentation', label: 'Semantic Segmentation', icon: Layers, permission: 'analysis:read' },
  { to: '/combined', label: 'Combined Analysis', icon: Microscope, permission: 'analysis:read' },
  { to: '/history', label: 'Analysis History', icon: History, permission: 'analysis:read' },
  { to: '/evaluation', label: 'AI Model Evaluation', icon: Gauge, permission: 'models:read' },
  { to: '/analytics', label: 'Analytics', icon: BarChart3, permission: 'analytics:read' },
  { to: '/reports', label: 'Reports', icon: FileText, permission: 'reports:read' },
  { to: '/users', label: 'User Management', icon: Users, permission: 'users:read' },
  { to: '/settings', label: 'Settings', icon: Settings, permission: 'models:read' },
  { to: '/audit-logs', label: 'Audit Logs', icon: ShieldCheck, permission: 'audit:read' },
]

export function AppLayout() {
  const { user, logout, hasPermission } = useAuth()
  const { mode, setMode, isDemo } = useMode()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const visibleNav = NAV_ITEMS.filter((item) => !item.permission || hasPermission(item.permission))

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-slate-950/50 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Deep Navy Sidebar */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 w-64 bg-navy-900 text-slate-200 flex flex-col transition-transform duration-200 lg:translate-x-0 lg:static lg:inset-auto shrink-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-white/10">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-teal-500 to-emerald-500 flex items-center justify-center shadow">
              <Microscope className="w-5 h-5 text-white" />
            </div>
            <div className="leading-tight">
              <div className="text-sm font-bold text-white tracking-tight">MicroPlastic AI</div>
              <div className="text-[10px] text-teal-300 font-medium tracking-wide uppercase">
                YOLO + MNv4-FPN
              </div>
            </div>
          </div>
          <button
            className="lg:hidden text-slate-400 hover:text-white"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-0.5">
          {visibleNav.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-2.5 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors',
                    isActive
                      ? 'bg-teal-600 text-white shadow-sm'
                      : 'text-slate-300 hover:bg-white/10 hover:text-white'
                  )
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="p-3 border-t border-white/10">
          <NavLink
            to="/profile"
            onClick={() => setSidebarOpen(false)}
            className="flex items-center gap-2.5 px-2.5 py-2 rounded-lg hover:bg-white/10 transition-colors"
          >
            <UserCircle className="w-8 h-8 text-teal-400 shrink-0" />
            <div className="min-w-0 flex-1">
              <div className="text-xs font-semibold text-white truncate">{user?.full_name}</div>
              <div className="text-[10px] text-slate-400 truncate">
                {user?.role_display_name}
              </div>
            </div>
          </NavLink>
          <button
            onClick={handleLogout}
            className="mt-1 w-full flex items-center justify-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium text-slate-300 hover:text-white hover:bg-rose-600/80 transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main content area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top bar with prominent Mode Switcher */}
        <header className="h-16 bg-white border-b border-slate-200 px-4 lg:px-6 flex items-center justify-between gap-3 sticky top-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-slate-100 text-slate-600"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden md:block truncate">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                {user?.laboratory_name || 'Global Administration'}
              </span>
            </div>
          </div>

          {/* Prominent Mode Selector: LIVE AI ANALYSIS vs QUICK DEMO */}
          <div className="flex items-center gap-2 bg-slate-100 p-1 rounded-xl border border-slate-200">
            <button
              type="button"
              onClick={() => setMode('live')}
              className={cn(
                'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all',
                mode === 'live'
                  ? 'bg-teal-600 text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              )}
            >
              <Cpu className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">LIVE AI ANALYSIS</span>
              <span className="sm:hidden">LIVE</span>
            </button>
            <button
              type="button"
              onClick={() => setMode('demo')}
              className={cn(
                'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all',
                mode === 'demo'
                  ? 'bg-amber-400 text-slate-950 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              )}
            >
              <Zap className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">QUICK DEMO</span>
              <span className="sm:hidden">DEMO</span>
            </button>
          </div>
        </header>

        {/* Persistent contextual mode banner */}
        {isDemo ? (
          <div className="bg-amber-50 border-b border-amber-200 px-4 lg:px-6 py-1.5 text-xs text-amber-900 flex items-center justify-between gap-2">
            <span className="font-semibold">
              QUICK DEMO MODE ACTIVE — Displaying precomputed synthetic DEMO DATA for academic presentation. Not live AI inference.
            </span>
            <button
              onClick={() => setMode('live')}
              className="underline font-bold hover:text-amber-950 shrink-0"
            >
              Switch to Live Mode
            </button>
          </div>
        ) : (
          <div className="bg-teal-50/70 border-b border-teal-200 px-4 lg:px-6 py-1.5 text-xs text-teal-900 flex items-center justify-between gap-2">
            <span className="font-medium">
              LIVE AI ANALYSIS MODE — Uploads invoke configured YOLO &amp; MNv4-Conv-M-FPN models. Never falls back silently to demo data.
            </span>
            <button
              onClick={() => setMode('demo')}
              className="underline font-bold hover:text-teal-950 shrink-0"
            >
              Use Quick Demo
            </button>
          </div>
        )}

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
