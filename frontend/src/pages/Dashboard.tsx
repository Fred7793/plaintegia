import { useState, useEffect, useCallback } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { RefreshCw, Cpu, AlertTriangle } from 'lucide-react'
import { fetchComplaints, fetchStats, trainModel, fetchTrainingStatus, Complaint, Stats } from '../api'
import ComplaintCard from '../components/ComplaintCard'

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

export default function Dashboard() {
  const [complaints, setComplaints] = useState<Complaint[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [trainStatus, setTrainStatus] = useState<any>(null)
  const [training, setTraining] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [cs, st] = await Promise.all([
        fetchComplaints(filter ? { priority: filter } : undefined),
        fetchStats(),
      ])
      setComplaints(cs)
      setStats(st)
    } catch {}
    setLoading(false)
  }, [filter])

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
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-slate-700">
            File de plaintes{filter ? ` — ${PRIORITY_LABELS[filter]}` : ''}
          </h2>
          <div className="flex items-center gap-2">
            <div className="flex gap-1">
              {['', 'P1_CRITIQUE', 'P2_URGENT', 'P3_NORMAL', 'P4_FAIBLE'].map(p => (
                <button
                  key={p}
                  onClick={() => setFilter(p)}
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
            Aucune plainte pour l'instant. Soumettez-en une pour commencer.
          </div>
        ) : (
          <div className="space-y-3">
            {complaints.map(c => (
              <ComplaintCard key={c.id} c={c} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
