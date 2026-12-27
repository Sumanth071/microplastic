import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ModeProvider } from './context/ModeContext'
import { ToastProvider } from './context/ToastContext'
import { AppLayout } from './layouts/AppLayout'
import { LoginPage } from './pages/LoginPage'
import { ForgotPasswordPage } from './pages/ForgotPasswordPage'
import { DashboardPage } from './pages/DashboardPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { SamplesPage } from './pages/SamplesPage'
import { ImageUploadPage } from './pages/ImageUploadPage'
import { DetectionPage } from './pages/DetectionPage'
import { SegmentationPage } from './pages/SegmentationPage'
import { CombinedAnalysisPage } from './pages/CombinedAnalysisPage'
import { HistoryPage } from './pages/HistoryPage'
import { EvaluationPage } from './pages/EvaluationPage'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { ReportsPage } from './pages/ReportsPage'
import { UsersPage } from './pages/UsersPage'
import { SettingsPage } from './pages/SettingsPage'
import { AuditLogsPage } from './pages/AuditLogsPage'
import { ProfilePage } from './pages/ProfilePage'

function ProtectedRoute({
  children,
  permission,
}: {
  children: React.ReactNode
  permission?: string
}) {
  const { user, loading, hasPermission } = useAuth()
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading MicroPlastic AI Laboratory Platform…
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  if (permission && !hasPermission(permission)) {
    return (
      <div className="p-8 text-center">
        <h2 className="text-lg font-bold text-navy-900">Access Denied</h2>
        <p className="text-sm text-slate-500 mt-1">Your role ({user.role_display_name}) does not have permission for this module.</p>
      </div>
    )
  }
  return <>{children}</>
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <ModeProvider>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <AppLayout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<DashboardPage />} />
                <Route path="projects" element={<ProtectedRoute permission="projects:read"><ProjectsPage /></ProtectedRoute>} />
                <Route path="samples" element={<ProtectedRoute permission="samples:read"><SamplesPage /></ProtectedRoute>} />
                <Route path="upload" element={<ProtectedRoute permission="images:upload"><ImageUploadPage /></ProtectedRoute>} />
                <Route path="detection" element={<ProtectedRoute permission="analysis:read"><DetectionPage /></ProtectedRoute>} />
                <Route path="segmentation" element={<ProtectedRoute permission="analysis:read"><SegmentationPage /></ProtectedRoute>} />
                <Route path="combined" element={<ProtectedRoute permission="analysis:read"><CombinedAnalysisPage /></ProtectedRoute>} />
                <Route path="history" element={<ProtectedRoute permission="analysis:read"><HistoryPage /></ProtectedRoute>} />
                <Route path="evaluation" element={<ProtectedRoute permission="models:read"><EvaluationPage /></ProtectedRoute>} />
                <Route path="analytics" element={<ProtectedRoute permission="analytics:read"><AnalyticsPage /></ProtectedRoute>} />
                <Route path="reports" element={<ProtectedRoute permission="reports:read"><ReportsPage /></ProtectedRoute>} />
                <Route path="users" element={<ProtectedRoute permission="users:read"><UsersPage /></ProtectedRoute>} />
                <Route path="settings" element={<ProtectedRoute permission="models:read"><SettingsPage /></ProtectedRoute>} />
                <Route path="audit-logs" element={<ProtectedRoute permission="audit:read"><AuditLogsPage /></ProtectedRoute>} />
                <Route path="profile" element={<ProfilePage />} />
              </Route>
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </ModeProvider>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  )
}
