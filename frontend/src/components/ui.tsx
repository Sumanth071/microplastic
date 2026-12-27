import React from 'react'
import { AlertTriangle, ChevronLeft, ChevronRight, X } from 'lucide-react'
import { CLASS_COLORS } from '../types'

export function cn(...classes: Array<string | false | null | undefined>) {
  return classes.filter(Boolean).join(' ')
}

export function Card({
  className,
  children,
}: {
  className?: string
  children: React.ReactNode
}) {
  return (
    <div
      className={cn(
        'bg-white border border-slate-200 rounded-xl shadow-sm',
        className
      )}
    >
      {children}
    </div>
  )
}

export function Button({
  variant = 'primary',
  size = 'md',
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost' | 'teal' | 'amber'
  size?: 'sm' | 'md' | 'lg'
}) {
  const variants = {
    primary: 'bg-navy-900 text-white hover:bg-navy-800 border-transparent',
    teal: 'bg-teal-600 text-white hover:bg-teal-700 border-transparent',
    amber: 'bg-amber-500 text-slate-950 hover:bg-amber-600 border-transparent font-semibold',
    secondary: 'bg-white text-slate-700 hover:bg-slate-50 border-slate-300',
    danger: 'bg-rose-600 text-white hover:bg-rose-700 border-transparent',
    ghost: 'bg-transparent text-slate-600 hover:bg-slate-100 border-transparent',
  }
  const sizes = {
    sm: 'px-2.5 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-sm',
  }
  return (
    <button
      {...props}
      className={cn(
        'inline-flex items-center justify-center gap-1.5 rounded-lg border font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed',
        variants[variant],
        sizes[size],
        className
      )}
    />
  )
}

export function Badge({
  tone = 'slate',
  className,
  children,
}: {
  tone?: 'slate' | 'teal' | 'emerald' | 'amber' | 'rose' | 'navy' | 'blue' | 'purple'
  className?: string
  children: React.ReactNode
}) {
  const tones = {
    slate: 'bg-slate-100 text-slate-700 border-slate-200',
    teal: 'bg-teal-50 text-teal-800 border-teal-200',
    emerald: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    amber: 'bg-amber-50 text-amber-800 border-amber-300',
    rose: 'bg-rose-50 text-rose-800 border-rose-200',
    navy: 'bg-navy-900 text-white border-navy-900',
    blue: 'bg-blue-50 text-blue-800 border-blue-200',
    purple: 'bg-purple-50 text-purple-800 border-purple-200',
  }
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold border whitespace-nowrap',
        tones[tone],
        className
      )}
    >
      {children}
    </span>
  )
}

export function StatusBadge({ status }: { status: string }) {
  const s = (status || '').toLowerCase()
  if (s === 'completed' || s === 'active' || s === 'verified' || s === 'evaluated' || s === 'ready' || s === 'weights_found' || s === 'success') {
    return <Badge tone="emerald">{status.replace(/_/g, ' ').toUpperCase()}</Badge>
  }
  if (s === 'pending' || s === 'processing' || s === 'imaged' || s === 'registered' || s === 'demo data') {
    return <Badge tone="amber">{status.replace(/_/g, ' ').toUpperCase()}</Badge>
  }
  if (s === 'failed' || s === 'failure' || s === 'model_not_configured' || s === 'model not configured') {
    return <Badge tone="rose">{status.replace(/_/g, ' ').toUpperCase()}</Badge>
  }
  return <Badge tone="slate">{status.replace(/_/g, ' ').toUpperCase()}</Badge>
}

export function ClassLegend({ className }: { className?: string }) {
  const entries = [
    { name: 'Sphere', hex: CLASS_COLORS.Sphere },
    { name: 'Fragment', hex: CLASS_COLORS.Fragment },
    { name: 'Fibre', hex: CLASS_COLORS.Fibre },
    { name: 'Film', hex: CLASS_COLORS.Film },
    { name: 'Foam', hex: CLASS_COLORS.Foam },
    { name: 'Background', hex: CLASS_COLORS.Background },
  ]
  return (
    <div className={cn('flex flex-wrap items-center gap-3 text-xs text-slate-600', className)}>
      {entries.map((e) => (
        <span key={e.name} className="inline-flex items-center gap-1.5 font-medium">
          <span
            className="w-3 h-3 rounded-sm border border-slate-300 shrink-0"
            style={{ backgroundColor: e.hex }}
          />
          {e.name}
        </span>
      ))}
    </div>
  )
}

export function PageHeader({
  title,
  subtitle,
  badge,
  actions,
}: {
  title: string
  subtitle?: string
  badge?: React.ReactNode
  actions?: React.ReactNode
}) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-5">
      <div>
        <div className="flex items-center gap-2.5 flex-wrap">
          <h1 className="text-xl font-bold text-navy-900 tracking-tight">{title}</h1>
          {badge}
        </div>
        {subtitle && <p className="text-sm text-slate-500 mt-0.5">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-2 flex-wrap">{actions}</div>}
    </div>
  )
}

export function Modal({
  open,
  title,
  onClose,
  children,
  maxWidth = 'max-w-xl',
}: {
  open: boolean
  title: string
  onClose: () => void
  children: React.ReactNode
  maxWidth?: string
}) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-[1px]">
      <div
        className={cn(
          'w-full bg-white rounded-xl shadow-2xl border border-slate-200 max-h-[90vh] flex flex-col',
          maxWidth
        )}
      >
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-200">
          <h2 className="text-base font-bold text-navy-900">{title}</h2>
          <button
            onClick={onClose}
            className="p-1 rounded-md text-slate-400 hover:text-slate-700 hover:bg-slate-100"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto">{children}</div>
      </div>
    </div>
  )
}

export function ConfirmDeleteModal({
  open,
  itemLabel,
  onConfirm,
  onCancel,
  loading,
}: {
  open: boolean
  itemLabel: string
  onConfirm: () => void
  onCancel: () => void
  loading?: boolean
}) {
  return (
    <Modal open={open} title="Confirm Deletion" onClose={onCancel} maxWidth="max-w-md">
      <div className="flex items-start gap-3">
        <div className="p-2 rounded-full bg-rose-100 text-rose-600 shrink-0">
          <AlertTriangle className="w-5 h-5" />
        </div>
        <div className="text-sm text-slate-600">
          <p>
            Are you sure you want to delete <span className="font-semibold text-slate-900">{itemLabel}</span>?
          </p>
          <p className="mt-1.5 text-xs text-slate-500">
            This action will remove the record from active views and log the operation in audit history.
          </p>
        </div>
      </div>
      <div className="flex justify-end gap-2 mt-5">
        <Button variant="secondary" onClick={onCancel} disabled={loading}>
          Cancel
        </Button>
        <Button variant="danger" onClick={onConfirm} disabled={loading}>
          {loading ? 'Deleting…' : 'Delete Record'}
        </Button>
      </div>
    </Modal>
  )
}

export function Pagination({
  page,
  totalPages,
  total,
  onChange,
}: {
  page: number
  totalPages: number
  total: number
  onChange: (p: number) => void
}) {
  return (
    <div className="flex items-center justify-between px-4 py-3 border-t border-slate-200 bg-slate-50/60 text-xs text-slate-600">
      <span>
        Total <span className="font-semibold text-slate-900 tabular-nums">{total}</span> records — Page{' '}
        <span className="font-semibold text-slate-900 tabular-nums">{page}</span> of{' '}
        <span className="font-semibold text-slate-900 tabular-nums">{totalPages}</span>
      </span>
      <div className="flex items-center gap-1.5">
        <Button
          variant="secondary"
          size="sm"
          disabled={page <= 1}
          onClick={() => onChange(page - 1)}
        >
          <ChevronLeft className="w-3.5 h-3.5" /> Prev
        </Button>
        <Button
          variant="secondary"
          size="sm"
          disabled={page >= totalPages}
          onClick={() => onChange(page + 1)}
        >
          Next <ChevronRight className="w-3.5 h-3.5" />
        </Button>
      </div>
    </div>
  )
}

export function InputField({
  label,
  required,
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & {
  label: string
}) {
  return (
    <label className={cn('block', className)}>
      <span className="block text-xs font-semibold text-slate-700 mb-1">
        {label} {required && <span className="text-rose-500">*</span>}
      </span>
      <input
        {...props}
        required={required}
        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-500/40 focus:border-teal-600"
      />
    </label>
  )
}

export function SelectField({
  label,
  required,
  children,
  className,
  ...props
}: React.SelectHTMLAttributes<HTMLSelectElement> & {
  label: string
}) {
  return (
    <label className={cn('block', className)}>
      <span className="block text-xs font-semibold text-slate-700 mb-1">
        {label} {required && <span className="text-rose-500">*</span>}
      </span>
      <select
        {...props}
        required={required}
        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-500/40 focus:border-teal-600"
      >
        {children}
      </select>
    </label>
  )
}

export function TextAreaField({
  label,
  className,
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string
}) {
  return (
    <label className={cn('block', className)}>
      <span className="block text-xs font-semibold text-slate-700 mb-1">{label}</span>
      <textarea
        {...props}
        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-500/40 focus:border-teal-600"
      />
    </label>
  )
}
