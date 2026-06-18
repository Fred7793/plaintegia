import { useNavigate } from 'react-router-dom'
import { MapPin, Calendar, Radio } from 'lucide-react'
import { Complaint } from '../api'
import PriorityBadge from './PriorityBadge'
import ScoreGauge from './ScoreGauge'

const CHANNEL_ICON: Record<string, string> = {
  web: 'Web',
  email: 'Email',
  phone: 'Tel.',
  guichet: 'Guichet',
}

const STATUS_COLOR: Record<string, string> = {
  en_attente: 'text-amber-600',
  en_cours: 'text-blue-600',
  resolu: 'text-green-600',
  clos: 'text-slate-400',
}

export default function ComplaintCard({ c }: { c: Complaint }) {
  const navigate = useNavigate()

  return (
    <div
      className="bg-white rounded-xl border border-slate-200 hover:border-slate-300 hover:shadow-md transition-all cursor-pointer p-4 flex gap-4"
      onClick={() => navigate(`/complaints/${c.id}`)}
    >
      <div className="flex-shrink-0">
        <ScoreGauge score={c.final_score} />
      </div>

      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-2 mb-1">
          <div className="flex items-center gap-2 flex-wrap">
            <PriorityBadge priority={c.priority} />
            {c.officer_override && (
              <span className="text-xs text-purple-600 bg-purple-50 border border-purple-200 px-2 py-0.5 rounded-full">
                Corrigé manuellement
              </span>
            )}
            {c.category && (
              <span className="text-xs text-slate-500 bg-slate-50 border border-slate-200 px-2 py-0.5 rounded-full capitalize">
                {c.category.replace(/_/g, ' ')}
              </span>
            )}
          </div>
          <span className={`text-xs font-medium flex-shrink-0 ${STATUS_COLOR[c.status] ?? 'text-slate-500'}`}>
            {c.status.replace(/_/g, ' ')}
          </span>
        </div>

        <p className="text-sm font-semibold text-slate-800 mb-1 truncate">
          #{c.id} — {c.submitter_name}
        </p>

        {c.summary ? (
          <p className="text-sm text-slate-600 line-clamp-2">{c.summary}</p>
        ) : (
          <p className="text-sm text-slate-400 italic line-clamp-2">{c.text}</p>
        )}

        <div className="flex items-center gap-3 mt-2 text-xs text-slate-400">
          <span className="flex items-center gap-1">
            <Radio size={11} />
            {CHANNEL_ICON[c.channel] ?? c.channel}
          </span>
          {c.location && (
            <span className="flex items-center gap-1">
              <MapPin size={11} />
              {c.location}
            </span>
          )}
          <span className="flex items-center gap-1">
            <Calendar size={11} />
            {new Date(c.created_at).toLocaleDateString('fr-FR')}
          </span>
        </div>
      </div>
    </div>
  )
}
