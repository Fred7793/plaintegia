import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export interface LLMFeatures {
  gravity_score: number
  vulnerability_score: number
  urgency_score: number
  credibility_score: number
  category: string
  keywords: string[]
  summary: string
  explanation: string
}

export interface ScoreDetail {
  llm_features: LLMFeatures | null
  ml_score: number | null
  final_score: number
  priority: string
  shap_explanation: Record<string, number> | null
}

export interface Complaint {
  id: number
  text: string
  submitter_name: string
  channel: string
  location: string | null
  incident_date: string | null
  created_at: string
  status: string
  priority: string
  final_score: number
  category: string | null
  summary: string | null
  officer_override: boolean
  officer_note: string | null
  score_detail: ScoreDetail | null
}

export interface Stats {
  total: number
  by_priority: Record<string, number>
  by_status: Record<string, number>
}

export const fetchComplaints = (params?: Record<string, string>) =>
  api.get<Complaint[]>('/complaints/', { params }).then(r => r.data)

export const fetchComplaint = (id: number) =>
  api.get<Complaint>(`/complaints/${id}`).then(r => r.data)

export const submitComplaint = (payload: {
  text: string
  submitter_name: string
  submitter_email: string
  channel: string
  location?: string
  incident_date?: string
}) => api.post('/complaints/', payload).then(r => r.data)

export const overridePriority = (id: number, priority: string, note: string) =>
  api.put(`/complaints/${id}/priority`, { priority, note }).then(r => r.data)

export const updateStatus = (id: number, status: string) =>
  api.put(`/complaints/${id}/status`, null, { params: { status } }).then(r => r.data)

export const rescoreComplaint = (id: number) =>
  api.post(`/complaints/${id}/rescore`).then(r => r.data)

export const fetchStats = () =>
  api.get<Stats>('/dashboard/stats').then(r => r.data)

export const trainModel = () =>
  api.post('/training/train').then(r => r.data)

export const fetchTrainingStatus = () =>
  api.get('/training/status').then(r => r.data)
