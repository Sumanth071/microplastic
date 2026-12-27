import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Microscope, Lock, Mail, ArrowRight, Sparkles } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { getErrorMessage } from '../services/api'
import { Button } from '../components/ui'

const QUICK_ACCOUNTS = [
  { role: 'Super Admin', email: 'admin@microplastic.lab', pass: 'AdminLab@2026!' },
  { role: 'Lab Admin', email: 'labadmin@microplastic.lab', pass: 'LabAdmin@2026!' },
  { role: 'Researcher', email: 'researcher@microplastic.lab', pass: 'Research@2026!' },
  { role: 'Technician', email: 'technician@microplastic.lab', pass: 'TechLab@2026!' },
  { role: 'Viewer', email: 'viewer@microplastic.lab', pass: 'Viewer@2026!' },
]

export function LoginPage() {
  const { login, register } = useAuth()
  const { notify } = useToast()
  const navigate = useNavigate()
  const [isRegister, setIsRegister] = useState(false)
  const [email, setEmail] = useState('admin@microplastic.lab')
  const [password, setPassword] = useState('AdminLab@2026!')
  const [fullName, setFullName] = useState('')
  const [department, setDepartment] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      if (isRegister) {
        await register({ email, full_name: fullName, password, department })
        notify('success', 'Account created with Viewer permissions.')
      } else {
        await login(email, password)
        notify('success', 'Welcome to MicroPlastic AI Laboratory Platform.')
      }
      navigate('/')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-slate-50">
      {/* Left Hero Panel */}
      <div className="hidden lg:flex flex-col justify-between p-12 bg-gradient-to-br from-navy-950 via-navy-900 to-teal-900 text-white relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-teal-500/10 blur-3xl" />
        <div className="absolute -left-24 bottom-0 w-96 h-96 rounded-full bg-emerald-500/10 blur-3xl" />

        <div className="relative z-10 flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-teal-500 flex items-center justify-center shadow-lg">
            <Microscope className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight">MicroPlastic AI Framework</h1>
            <p className="text-xs text-teal-300 font-medium">Final-Year Academic Research Platform</p>
          </div>
        </div>

        <div className="relative z-10 max-w-lg">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-medium text-teal-200 mb-5">
            <Sparkles className="w-3.5 h-3.5" /> Multi-Scale Boundary-Aware Microscopy Analysis
          </div>
          <h2 className="text-3xl font-extrabold leading-tight tracking-tight">
            Enhanced Object Detection &amp; MNv4-Conv-M-FPN Segmentation
          </h2>
          <p className="mt-4 text-sm text-slate-300 leading-relaxed">
            Automated identification, localization, pixel-level semantic segmentation, and morphometric analysis of{' '}
            <strong className="text-white">Spheres, Fragments, Fibres, Films, and Foams</strong> with P2 high-resolution
            feature fusion and boundary-aware learning.
          </p>

          <div className="mt-8 grid grid-cols-2 gap-3 text-xs">
            {[
              { label: 'Detection Pipeline', val: 'Ultralytics YOLO (5-Class)' },
              { label: 'Segmentation Network', val: 'MNv4-Conv-M-FPN + P2' },
              { label: 'Operating Modes', val: 'Live AI & Quick Demo' },
              { label: 'Scientific Export', val: 'PDF Reports & CSV Data' },
            ].map((item) => (
              <div key={item.label} className="p-3 rounded-lg bg-white/5 border border-white/10">
                <div className="text-slate-400 text-[11px]">{item.label}</div>
                <div className="text-white font-semibold mt-0.5">{item.val}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 text-xs text-slate-400">
          Supports PostgreSQL, JWT Role-Based Access Control (5 Roles), Celery/Redis Jobs &amp; ReportLab Exports.
        </div>
      </div>

      {/* Right Auth Card */}
      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md">
          <div className="lg:hidden flex items-center gap-2.5 mb-6">
            <div className="w-9 h-9 rounded-lg bg-teal-600 flex items-center justify-center">
              <Microscope className="w-5 h-5 text-white" />
            </div>
            <span className="font-bold text-navy-900">MicroPlastic AI</span>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl shadow-sm p-7">
            <h2 className="text-xl font-bold text-navy-900">
              {isRegister ? 'Create Researcher Account' : 'Sign in to Laboratory Portal'}
            </h2>
            <p className="text-xs text-slate-500 mt-1">
              {isRegister
                ? 'New self-registered accounts receive read-only Viewer access until upgraded.'
                : 'Enter your laboratory credentials to access the analysis workspace.'}
            </p>

            {error && (
              <div className="mt-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs font-medium text-rose-800">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
              {isRegister && (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Dr. Jane Doe"
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500/40"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Department</label>
                    <input
                      type="text"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      placeholder="Environmental Engineering"
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500/40"
                    />
                  </div>
                </>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Email Address</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500/40"
                  />
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-slate-700">Password</label>
                  {!isRegister && (
                    <Link to="/forgot-password" className="text-[11px] font-semibold text-teal-700 hover:underline">
                      Forgot password?
                    </Link>
                  )}
                </div>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500/40"
                  />
                </div>
              </div>

              <Button type="submit" variant="teal" className="w-full py-2.5" disabled={submitting}>
                {submitting ? 'Authenticating…' : isRegister ? 'Create Account' : 'Sign In'}
                <ArrowRight className="w-4 h-4" />
              </Button>
            </form>

            <div className="mt-4 text-center text-xs text-slate-500">
              {isRegister ? 'Already have an account?' : 'Need a viewer account?'}{' '}
              <button
                type="button"
                onClick={() => {
                  setIsRegister(!isRegister)
                  setError(null)
                }}
                className="font-semibold text-teal-700 hover:underline"
              >
                {isRegister ? 'Sign in' : 'Register'}
              </button>
            </div>
          </div>

          {!isRegister && (
            <div className="mt-5 bg-white border border-slate-200 rounded-xl p-4">
              <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wider mb-2.5">
                Quick-Fill Development Accounts (RBAC Demo)
              </div>
              <div className="flex flex-wrap gap-1.5">
                {QUICK_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.role}
                    type="button"
                    onClick={() => {
                      setEmail(acc.email)
                      setPassword(acc.pass)
                    }}
                    className="px-2.5 py-1 rounded-md bg-slate-100 hover:bg-teal-50 hover:text-teal-800 hover:border-teal-200 border border-slate-200 text-[11px] font-semibold text-slate-700 transition-colors"
                  >
                    {acc.role}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
