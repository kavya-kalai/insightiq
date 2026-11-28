import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import AppLayout from './components/AppLayout'
import LoginPage from './pages/LoginPage'
import ProjectsPage from './pages/ProjectsPage'
import DatasetsPage from './pages/DatasetsPage'
import HealthPage from './pages/HealthPage'
import CleanPage from './pages/CleanPage'
import EDAPage from './pages/EDAPage'
import AnalystPage from './pages/AnalystPage'
import VersionsPage from './pages/VersionsPage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30_000,
    },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route element={<ProtectedRoute />}>
              <Route element={<AppLayout />}>
                <Route path="/" element={<Navigate to="/datasets" replace />} />
                <Route path="/projects" element={<ProjectsPage />} />
                <Route path="/datasets" element={<DatasetsPage />} />
                <Route path="/health" element={<HealthPage />} />
                <Route path="/clean" element={<CleanPage />} />
                <Route path="/eda" element={<EDAPage />} />
                <Route path="/analyst" element={<AnalystPage />} />
                <Route path="/versions" element={<VersionsPage />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  )
}
