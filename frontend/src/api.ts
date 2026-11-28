// InsightIQ API Client — typed Axios wrapper for the FastAPI backend
import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT token from localStorage to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('insightiq_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Auto-redirect to login on 401
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('insightiq_token')
      localStorage.removeItem('insightiq_user')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// ─── Auth ─────────────────────────────────────────────────────────────────────
export interface UserProfile {
  id: string
  email: string
  full_name: string | null
  avatar_url: string | null
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: UserProfile
}

export const authApi = {
  register: (data: { email: string; password: string; full_name: string }) =>
    api.post<TokenResponse>('/api/auth/register', data),
  login: (data: { email: string; password: string }) =>
    api.post<TokenResponse>('/api/auth/login', data),
  me: () => api.get<UserProfile>('/api/auth/me'),
  logout: () => api.post('/api/auth/logout'),
  exportData: () => api.post('/api/auth/data-export'),
  deleteAccount: () => api.delete('/api/auth/account'),
}

// ─── Datasets ─────────────────────────────────────────────────────────────────
export interface DatasetSummary {
  dataset_id: string
  name: string
  row_count: number
  col_count: number
  active_version: string
  health_score: number | null
  created_at: string
}

export interface VersionInfo {
  version_id: string
  name: string
  rows: number
  cols: number
  created_at: string
  health_score: number | null
  parent: string | null
}

export const datasetsApi = {
  list: () => api.get<DatasetSummary[]>('/api/datasets'),
  upload: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api.post<DatasetSummary>('/api/datasets/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  versions: (id: string) => api.get<VersionInfo[]>(`/api/datasets/${id}/versions`),
  switchVersion: (id: string, version_id: string) =>
    api.post(`/api/datasets/${id}/versions/switch`, { version_id }),
}

// ─── Profiling ────────────────────────────────────────────────────────────────
export interface ScoreBreakdown {
  completeness_score: number
  uniqueness_score: number
  validity_score: number
  outlier_score: number
  overall_health_score: number
  grade: string
  deductions: { dimension: string; penalty: number; reason: string }[]
}

export interface DataHealthReport {
  dataset_name: string
  version_id: string
  total_rows: number
  total_columns: number
  total_cells: number
  total_missing_cells: number
  total_duplicate_rows: number
  score: ScoreBreakdown
  top_issues: string[]
  columns: Record<string, ColumnProfile>
}

export interface ColumnProfile {
  name: string
  semantic_type: string
  physical_dtype: string
  total_count: number
  null_count: number
  null_percentage: number
  unique_count: number
  unique_percentage: number
  outlier_count: number
  outlier_percentage: number
  invalid_count: number
  invalid_samples: string[]
  mean: number | null
  median: number | null
  std: number | null
  min_value: number | null
  max_value: number | null
}

export const profilingApi = {
  profile: (id: string) => api.get<DataHealthReport>(`/api/datasets/${id}/profile`),
}

// ─── Cleaning ─────────────────────────────────────────────────────────────────
export interface CleaningRecipe {
  recipe_id: string
  action_type: string
  column: string | null
  description: string
  parameters: Record<string, unknown>
  estimated_impact: string
  is_approved: boolean
}

export interface CleaningResult {
  new_version_id: string
  previous_health_score: number | null
  new_health_score: number | null
  rows_before: number
  rows_after: number
  diffs: CleaningDiff[]
}

export interface CleaningDiff {
  action_type: string
  column: string | null
  rows_before: number
  rows_after: number
  affected_rows_count: number
  nulls_before: number
  nulls_after: number
  details: string
}

export const cleaningApi = {
  recipes: (id: string) => api.get<CleaningRecipe[]>(`/api/datasets/${id}/cleaning/recipes`),
  execute: (id: string, approved_recipe_ids: string[]) =>
    api.post<CleaningResult>(`/api/datasets/${id}/cleaning/execute`, { approved_recipe_ids }),
}

// ─── EDA ──────────────────────────────────────────────────────────────────────
export interface EdaSummary {
  numeric: Record<string, Record<string, number>>
  categorical: Record<string, { top_values: Record<string, number>; unique_count: number }>
  row_count: number
  column_count: number
}

export const edaApi = {
  summary: (id: string) => api.get<EdaSummary>(`/api/datasets/${id}/eda/summary`),
  correlations: (id: string) => api.get(`/api/datasets/${id}/eda/correlations`),
  recommendChart: (id: string, col_x: string, col_y?: string) =>
    api.post(`/api/datasets/${id}/eda/recommend-chart`, { col_x, col_y }),
}

// ─── AI Analyst ───────────────────────────────────────────────────────────────
export interface AnalystResponse {
  question: string
  is_success: boolean
  operation: string
  conclusion: string
  calculation_performed: string
  computed_data: unknown
  columns_used: string[]
  limitations: string
  suggested_next_question: string
  figure_json: Record<string, unknown> | null
  used_fallback: boolean
  error_message: string | null
}

export const analystApi = {
  ask: (id: string, question: string) =>
    api.post<AnalystResponse>(`/api/datasets/${id}/analyst/ask`, { question }),
}

// ─── Projects ─────────────────────────────────────────────────────────────────
export interface Project {
  project_id: string
  id?: string          // alias some backends return
  name: string
  description: string
  user_id: string
  dataset_count: number
  created_at: string
  updated_at: string
}

export const projectsApi = {
  list: () => api.get<Project[]>('/api/projects'),
  create: (payload: { name: string; description: string }) =>
    api.post<Project>('/api/projects', payload),
  get: (id: string) => api.get<Project>(`/api/projects/${id}`),
}
