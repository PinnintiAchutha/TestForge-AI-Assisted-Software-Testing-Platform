import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { UIProvider } from './context/UIContext'
import { Layout } from './components/Layout'
import { LoadingState } from './components/States'
import { LoginPage } from './pages/LoginPage'
import { DashboardPage } from './pages/DashboardPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { TestCasesPage } from './pages/TestCasesPage'
import { DataDrivenPage } from './pages/DataDrivenPage'
import { AIGeneratorPage } from './pages/AIGeneratorPage'
import { ExecutionPage } from './pages/ExecutionPage'
import { BrowserAutomationPage } from './pages/BrowserAutomationPage'
import { CIPipelinePage } from './pages/CIPipelinePage'
import { APITestingPage } from './pages/APITestingPage'
import { BugsPage } from './pages/BugsPage'
import { CoveragePriorityPage } from './pages/CoveragePriorityPage'
import { QualityGatesPage } from './pages/QualityGatesPage'
import { ReportsPage } from './pages/ReportsPage'
import { NotificationsPage } from './pages/NotificationsPage'
import { AdminPage } from './pages/AdminPage'
import { GovernancePage } from './pages/GovernancePage'
import { ProfilePage } from './pages/ProfilePage'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <LoadingState text="Authenticating session..." />
  if (!user) return <Navigate to="/login" replace />
  return <>{children}</>
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="test-cases" element={<TestCasesPage />} />
        <Route path="data-driven" element={<DataDrivenPage />} />
        <Route path="ai-generator" element={<AIGeneratorPage />} />
        <Route path="execution" element={<ExecutionPage />} />
        <Route path="browser-automation" element={<BrowserAutomationPage />} />
        <Route path="ci-pipelines" element={<CIPipelinePage />} />
        <Route path="api-testing" element={<APITestingPage />} />
        <Route path="bugs" element={<BugsPage />} />
        <Route path="coverage" element={<CoveragePriorityPage />} />
        <Route path="quality-gates" element={<QualityGatesPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="admin" element={<AdminPage />} />
        <Route path="governance" element={<GovernancePage />} />
        <Route path="profile" element={<ProfilePage />} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <UIProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </UIProvider>
    </BrowserRouter>
  )
}
