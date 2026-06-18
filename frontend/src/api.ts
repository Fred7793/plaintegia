import axios from 'axios'
import { getToken } from './hooks/useAuth'

const api = axios.create({ baseURL: '/api' })

// Inject JWT on every request
api.interceptors.request.use(config => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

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

export interface SimilarComplaint {
  id: number
  similarity: number
  submitter_name: string
  priority: string
  category: string | null
  summary: string | null
  created_at: string
  final_score: number
}

export const fetchComplaints = (params?: Record<string, string | number>) =>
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

export const fetchSimilar = (id: number) =>
  api.get<SimilarComplaint[]>(`/complaints/${id}/similar`).then(r => r.data)

export const fetchStats = () =>
  api.get<Stats>('/dashboard/stats').then(r => r.data)

export const trainModel = () =>
  api.post('/training/train').then(r => r.data)

export const fetchTrainingStatus = () =>
  api.get('/training/status').then(r => r.data)

export const fetchAuditLog = (complaintId?: number) =>
  api.get('/audit/', { params: complaintId ? { complaint_id: complaintId } : {} }).then(r => r.data)

export const runBiasAudit = () =>
  api.post('/training/bias-audit').then(r => r.data)

export interface ClusterGroup {
  id: number
  size: number
  avg_score: number
  dominant_priority: string | null
  dominant_category: string | null
  top_keywords: string[]
  complaint_ids: number[]
}

export interface ClusterResult {
  n_clusters: number
  silhouette: number
  n_complaints: number
  clusters: ClusterGroup[]
  error?: string
}

export const fetchClusters = () =>
  api.get<ClusterResult>('/clusters/').then(r => r.data)

export interface Attachment {
  id: number
  filename: string
  file_type: string
  file_size: number
  ocr_text: string | null
  uploaded_at: string
  has_ocr: boolean
}

export const uploadAttachment = (complaintId: number, file: File) => {
  const form = new FormData()
  form.append('file', file)
  return api.post<Attachment & { message: string }>(
    `/complaints/${complaintId}/attachments`,
    form,
    { headers: { 'Content-Type': 'multipart/form-data' } }
  ).then(r => r.data)
}

export const fetchAttachments = (complaintId: number) =>
  api.get<Attachment[]>(`/complaints/${complaintId}/attachments`).then(r => r.data)
