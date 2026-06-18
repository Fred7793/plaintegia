import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { RefreshCw, Cpu, AlertTriangle, ChevronLeft, ChevronRight, Layers, Tag } from 'lucide-react'
import { fetchComplaints, fetchStats, trainModel, fetchTrainingStatus, fetchClusters, Complaint, Stats, ClusterResult, ClusterGroup } from '../api'
import ComplaintCard from '../components/ComplaintCard'

const PAGE_SIZE = 20

const PRIORITY_LABELS: Record<string, string> = {
  P1_CRITIQUE: 'P1 Critique',
  P2_URGENT: 'P2 Urgent',
  P3_NORMAL: 'P3 Normal',
  P4_FAIBLE: 'P4 Faible',
}

const PRIORITY_COLORS: Record<string, string> = {
  P1_CRITIQUE: '#ef4444',
  P2_URGENT: '#f97316',
  P3_NORMAL: '#22c55e',
  P4_FAIBLE: '#64748b',
}

const PRIORITY_COLORS_HEX: Record<string, string> = {
  P1_CRITIQUE: '#ef4444',
  P2_URGENT: '#f97316',
  P3_NORMAL: '#22c55e',
  P4_FAIBLE: '#64748b',
}

function ClusterCard({ cluster, onViewComplaints }: { cluster: ClusterGroup; onViewComplaints: (ids: number[]) => void }) {
  const color = PRIORITY_COLORS_HEX[cluster.dominant_priority ?? ''] ?? '#94a3b8'
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <span className="text-xs font-mono text-slate-400 mb-1 block">Cluster {cluster.id + 1}</span>
          <div className="flex items-center gap-2 flex-wrap">
            {cluster.dominant_priority && (
              <span
                className="text-xs font-semibold px-2 py-0.5 rounded-full border"
                style={{ color, borderColor: color, backgroundColor: color + '18' }}
              >
                {cluster.dominant_priority.replace('_', ' ')}
              </span>
            )}
            {cluster.dominant_category && (
              <span className="text-xs text-slate-500 bg-slate-100 px-2 py-0.5 rounded-full capitalize">
                {cluster.dominant_category.replace('_', ' ')}
              </span>
            )}
          </div>
        </div>
        <div className="text-right flex-shrink-0">
          <div className="text-2xl font-bold" style={{ color }}>{cluster.size}</div>
          <div className="text-xs text-slate-400">plaintes</div>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <div className="h-1.5 flex-1 bg-slate-100 rounded-full overflow-hidden">
          <div className="h-full rounded-full" style={{ width: `${cluster.avg_score}%`, backgroundColor: color }} />
        </div>
        <span className="text-xs font-semibold text-slate-600 w-14 text-right">
          moy. {cluster.avg_score}/100
        </span>
      </div>

      {cluster.top_keywords.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {cluster.top_keywords.map(kw => (
            <span key={kw} className="flex items-center gap-1 text-xs bg-slate-50 border border-slate-200 text-slate-600 px-2 py-0.5 rounded-full">
              <Tag size={9} />
              {kw}
            </span>
          ))}
        </div>
      )}

      <button
        onClick={() => onViewComplaints(cluster.complaint_ids)}
        className="w-full text-xs text-blue-600 hover:text-blue-700 font-medium py-1.5 border border-blue-100 hover:border-blue-200 rounded-lg bg-blue-50 hover:bg-blue-100 transition-colors"
      >
        Voir les {cluster.size} plaintes →
      </button>
    </div>
  )
}

export default function Dashboard() {
  const navigate = useNavigate()
  const [complaints, setComplaints] = useState<Complaint[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [filter, setFilter] = useState('')
  const [page, setPage] = useState(0)
  const [loading, setLoading] = useState(true)
  const [trainStatus, setTrainStatus] = useState<any>(null)
  const [training, setTraining] = useState(false)
  const [clusterResult, setClusterResult] = useState<ClusterResult | null>(null)
  const [clustering, setClustering] = useState(false)
  const [clusterError, setClusterError] = useState('')
  const [clusterIdFilter, setClusterIdFilter] = useState<number[] | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      if (clusterIdFilter) {
        // Fetch all scored complaints and filter to the cluster's IDs client-side
        const all = await fetchComplaints({ limit: '1000' })
        const idSet = new Set(clusterIdFilter)
        setComplaints(all.filter(c => idSet.has(c.id)))
        const st = await fetchStats()
        setStats(st)
      } else {
        const [cs, st] = await Promise.all([
          fetchComplaints({
            ...(filter ? { priority: filter } : {}),
            skip: String(page * PAGE_SIZE),
            limit: String(PAGE_SIZE),
          }),
          fetchStats(),
        ])
        setComplaints(cs)
        setStats(st)
      }
    } catch {}
    setLoading(false)
  }, [filter, page, clusterIdFilter])

  // Reset to page 0 when filter or cluster filter changes
  useEffect(() => { setPage(0) }, [filter, clusterIdFilter])
  useEffect(() => { load() }, [load])

  useEffect(() => {
    fetchTrainingStatus().then(setTrainStatus).catch(() => {})
  }, [])

  const handleTrain = async () => {
    setTraining(true)
    await trainModel()
    setTimeout(async () => {
      const s = await fetchTrainingStatus()
      setTrainStatus(s)
      setTraining(false)
    }, 3000)
  }

  const handleCluster = async () => {
    setClustering(true)
    setClusterError('')
    try {
      const result = await fetchClusters()
      setClusterResult(result)
    } catch (err: any) {
      setClusterError(err?.response?.data?.detail ?? 'Erreur lors du clustering.')
    }
    setClustering(false)
  }

  const handleViewCluster = (ids: number[]) => {
    if (ids.length === 1) {
      navigate(`/complaints/${ids[0]}`)
    } else {
      setClusterIdFilter(ids)
      setFilter('')
      // Scroll to the complaints list
      setTimeout(() => {
        document.getElementById('complaints-list')?.scrollIntoView({ behavior: 'smooth' })
      }, 100)
    }
  }

  const chartData = stats
    ? Object.entries(stats.by_priority).map(([k, v]) => ({
        name: PRIORITY_LABELS[k] ?? k,
        value: v,
        color: PRIORITY_COLORS[k] ?? '#94a3b8',
        key: k,
      }))
    : []

  const statCards = [
    { label: 'Total', value: stats?.total ?? 0, color: 'text-slate-800' },
    { label: 'P1 Critique', value: stats?.by_priority['P1_CRITIQUE'] ?? 0, color: 'text-red-600' },
    { label: 'P2 Urgent', value: stats?.by_priority['P2_URGENT'] ?? 0, color: 'text-orange-600' },
    { label: 'En attente', value: stats?.by_status['en_attente'] ?? 0, color: 'text-amber-600' },
  ]

  const hasNextPage = complaints.length === PAGE_SIZE
  const hasPrevPage = page > 0
  const rangeStart = page * PAGE_SIZE + 1
  const rangeEnd = page * PAGE_SIZE + complaints.length

  return (
    <div className="space-y-6">
      {/* Stat cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {statCards.map(s => (
          <div key={s.label} className="bg-white rounded-xl border border-slate-200 p-4">
            <p className="text-xs text-slate-500 mb-1">{s.label}</p>
            <p className={`text-3xl font-bold ${s.color}`}>{s.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Chart */}
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="text-sm font-semibold text-slate-700 mb-3">Répartition par priorité</h2>
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={chartData} barCategoryGap="30%">
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                {chartData.map((entry, i) => (
                  <Cell key={i} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Model panel */}
        <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-col gap-3">
          <h2 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
            <Cpu size={14} /> Modèle ML
          </h2>
          {trainStatus && (
            <div className="space-y-1 text-xs text-slate-600">
              <p>
                Modèle chargé :{' '}
                <span className={trainStatus.model_loaded ? 'text-green-600 font-semibold' : 'text-red-500 font-semibold'}>
                  {trainStatus.model_loaded ? 'Oui' : 'Non — utilise LLM seul'}
                </span>
              </p>
              {trainStatus.last_result?.model_version && (
                <p className="text-slate-400 font-mono">v{trainStatus.last_result.model_version}</p>
              )}
              {trainStatus.last_result && (
                <p className={trainStatus.last_result.success ? 'text-green-600' : 'text-red-500'}>
                  Dernier entraînement : {trainStatus.last_result.success ? 'Succès' : 'Erreur'}
                </p>
              )}
            </div>
          )}
          {!trainStatus?.model_loaded && (
            <div className="flex items-start gap-2 p-2 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
              <AlertTriangle size={12} className="mt-0.5 flex-shrink-0" />
              Génère les données synthétiques et entraîne le modèle pour activer le scoring hybride.
            </div>
          )}
          <button
            onClick={handleTrain}
            disabled={training}
            className="mt-auto flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-300 text-white text-xs font-semibold px-3 py-2 rounded-lg transition-colors"
          >
            <Cpu size={12} />
            {training ? 'Entraînement...' : 'Lancer l\'entraînement'}
          </button>
        </div>

        {/* Status breakdown */}
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="text-sm font-semibold text-slate-700 mb-3">Statuts</h2>
          <div className="space-y-2">
            {stats &&
              Object.entries(stats.by_status).map(([k, v]) => (
                <div key={k} className="flex items-center justify-between text-sm">
                  <span className="text-slate-600 capitalize">{k.replace(/_/g, ' ')}</span>
                  <span className="font-semibold text-slate-800">{v}</span>
                </div>
              ))}
          </div>
        </div>
      </div>

      {/* Complaints list */}
      <div id="complaints-list">
        {clusterIdFilter && (
          <div className="flex items-center justify-between mb-3 px-3 py-2 bg-blue-50 border border-blue-200 rounded-lg text-xs text-blue-800">
            <span>
              Affichage du cluster — <strong>{clusterIdFilter.length} plaintes</strong>
            </span>
            <button
              onClick={() => setClusterIdFilter(null)}
              className="font-semibold hover:text-blue-600"
            >
              ✕ Retour à la liste complète
            </button>
          </div>
        )}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-semibold text-slate-700">
              {clusterIdFilter
                ? `Cluster sélectionné (${complaints.length} plaintes)`
                : `File de plaintes${filter ? ` — ${PRIORITY_LABELS[filter]}` : ''}`}
            </h2>
            {!loading && complaints.length > 0 && (
              <span className="text-xs text-slate-400">
                {rangeStart}–{rangeEnd}
                {stats && !filter ? ` sur ${stats.total}` : ''}
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <div className="flex gap-1">
              {['', 'P1_CRITIQUE', 'P2_URGENT', 'P3_NORMAL', 'P4_FAIBLE'].map(p => (
                <button
                  key={p}
                  onClick={() => { setClusterIdFilter(null); setFilter(p) }}
                  className={`text-xs px-2 py-1 rounded-lg border transition-colors ${
                    filter === p
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-white text-slate-600 border-slate-200 hover:border-slate-300'
                  }`}
                >
                  {p ? PRIORITY_LABELS[p].split(' ')[0] : 'Tout'}
                </button>
              ))}
            </div>
            <button
              onClick={load}
              className="p-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 transition-colors"
            >
              <RefreshCw size={14} className={loading ? 'animate-spin text-blue-500' : 'text-slate-500'} />
            </button>
          </div>
        </div>

        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map(i => (
              <div key={i} className="h-24 bg-white rounded-xl border border-slate-200 animate-pulse" />
            ))}
          </div>
        ) : complaints.length === 0 ? (
          <div className="text-center py-16 text-slate-400 text-sm">
            {page > 0 ? 'Aucune plainte sur cette page.' : 'Aucune plainte pour l\'instant. Soumettez-en une pour commencer.'}
          </div>
        ) : (
          <div className="space-y-3">
            {complaints.map(c => (
              <ComplaintCard key={c.id} c={c} />
            ))}
          </div>
        )}

        {/* Pagination controls — hidden in cluster-filter mode (all IDs loaded at once) */}
        {!clusterIdFilter && (hasPrevPage || hasNextPage) && (
          <div className="flex items-center justify-center gap-3 mt-4">
            <button
              onClick={() => setPage(p => p - 1)}
              disabled={!hasPrevPage || loading}
              className="flex items-center gap-1 text-sm px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft size={14} /> Précédent
            </button>
            <span className="text-xs text-slate-500">Page {page + 1}</span>
            <button
              onClick={() => setPage(p => p + 1)}
              disabled={!hasNextPage || loading}
              className="flex items-center gap-1 text-sm px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              Suivant <ChevronRight size={14} />
            </button>
          </div>
        )}
      </div>

      {/* Clustering panel */}
      <div className="bg-white rounded-xl border border-slate-200 p-5">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
              <Layers size={14} />
              Clustering automatique
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Regroupe les plaintes similaires en thématiques par K-Means (TF-IDF + scores LLM)
            </p>
          </div>
          <button
            onClick={handleCluster}
            disabled={clustering}
            className="flex items-center gap-2 bg-slate-800 hover:bg-slate-900 disabled:bg-slate-400 text-white text-xs font-semibold px-3 py-2 rounded-lg transition-colors"
          >
            <Layers size={12} className={clustering ? 'animate-pulse' : ''} />
            {clustering ? 'Analyse en cours...' : clusterResult ? 'Recalculer' : 'Lancer le clustering'}
          </button>
        </div>

        {clusterError && (
          <div className="flex items-center gap-2 p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800 mb-3">
            <AlertTriangle size={12} />
            {clusterError}
          </div>
        )}

        {clustering && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {[1, 2, 3].map(i => (
              <div key={i} className="h-40 bg-slate-50 rounded-xl border border-slate-200 animate-pulse" />
            ))}
          </div>
        )}

        {clusterResult && !clustering && (
          <>
            <div className="flex items-center gap-4 mb-3 text-xs text-slate-500">
              <span><strong className="text-slate-700">{clusterResult.n_clusters}</strong> groupes détectés</span>
              <span><strong className="text-slate-700">{clusterResult.n_complaints}</strong> plaintes analysées</span>
              <span>Silhouette : <strong className="text-slate-700">{clusterResult.silhouette}</strong></span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {clusterResult.clusters.map(cluster => (
                <ClusterCard
                  key={cluster.id}
                  cluster={cluster}
                  onViewComplaints={handleViewCluster}
                />
              ))}
            </div>
          </>
        )}

        {!clusterResult && !clustering && !clusterError && (
          <div className="text-center py-8 text-slate-400 text-xs">
            Cliquez sur "Lancer le clustering" pour identifier des patterns dans les plaintes.
          </div>
        )}
      </div>
    </div>
  )
}
