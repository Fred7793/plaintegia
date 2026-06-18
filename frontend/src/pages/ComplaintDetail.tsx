import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, UserCheck, RefreshCw, Tag, GitMerge, Paperclip, FileText, Image, ChevronDown, ChevronUp } from 'lucide-react'
import { fetchComplaint, overridePriority, updateStatus, rescoreComplaint, fetchSimilar, uploadAttachment, fetchAttachments, Complaint, SimilarComplaint, Attachment } from '../api'
import PriorityBadge from '../components/PriorityBadge'
import ScoreGauge from '../components/ScoreGauge'

const PRIORITIES = ['P1_CRITIQUE', 'P2_URGENT', 'P3_NORMAL', 'P4_FAIBLE']
const STATUSES = ['en_attente', 'en_cours', 'resolu', 'clos']

function ScoreBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-600 mb-1">
        <span>{label}</span>
        <span className="font-semibold">{Math.round(value)}/100</span>
      </div>
      <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${value}%`, backgroundColor: color }}
        />
      </div>
    </div>
  )
}

export default function ComplaintDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [complaint, setComplaint] = useState<Complaint | null>(null)
  const [loading, setLoading] = useState(true)
  const [overrideForm, setOverrideForm] = useState({ priority: '', note: '' })
  const [showOverride, setShowOverride] = useState(false)
  const [saving, setSaving] = useState(false)
  const [similar, setSimilar] = useState<SimilarComplaint[]>([])
  const [attachments, setAttachments] = useState<Attachment[]>([])
  const [uploading, setUploading] = useState(false)
  const [expandedOcr, setExpandedOcr] = useState<number | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const load = async () => {
    if (!id) return
    setLoading(true)
    try {
      const c = await fetchComplaint(Number(id))
      setComplaint(c)
      setOverrideForm(f => ({ ...f, priority: c.priority }))
    } catch {}
    setLoading(false)
  }

  useEffect(() => { load() }, [id])
  useEffect(() => {
    if (id) fetchSimilar(Number(id)).then(setSimilar).catch(() => {})
  }, [id])

  useEffect(() => {
    if (id) fetchAttachments(Number(id)).then(setAttachments).catch(() => {})
  }, [id])

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !complaint) return
    setUploading(true)
    try {
      const att = await uploadAttachment(complaint.id, file)
      setAttachments(prev => [...prev, att])
    } catch (err: any) {
      alert(err?.response?.data?.detail ?? 'Erreur lors de l\'upload.')
    }
    setUploading(false)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const handleOverride = async () => {
    if (!complaint || !overrideForm.note.trim()) return
    setSaving(true)
    await overridePriority(complaint.id, overrideForm.priority, overrideForm.note)
    await load()
    setShowOverride(false)
    setSaving(false)
  }

  const handleStatus = async (status: string) => {
    if (!complaint) return
    await updateStatus(complaint.id, status)
    await load()
  }

  const handleRescore = async () => {
    if (!complaint) return
    setSaving(true)
    await rescoreComplaint(complaint.id)
    await load()
    setSaving(false)
  }

  if (loading) return <div className="animate-pulse h-96 bg-white rounded-xl border border-slate-200" />
  if (!complaint) return <p className="text-center text-slate-500 mt-20">Plainte introuvable.</p>

  const llm = complaint.score_detail?.llm_features

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      <button
        onClick={() => navigate('/')}
        className="flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800 transition-colors"
      >
        <ArrowLeft size={14} /> Retour
      </button>

      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 flex items-start gap-5">
        <ScoreGauge score={complaint.final_score} />
        <div className="flex-1">
          <div className="flex items-center gap-2 flex-wrap mb-2">
            <PriorityBadge priority={complaint.priority} />
            {complaint.officer_override && (
              <span className="text-xs text-purple-600 bg-purple-50 border border-purple-200 px-2 py-0.5 rounded-full flex items-center gap-1">
                <UserCheck size={10} /> Corrigé manuellement
              </span>
            )}
          </div>
          <h1 className="text-base font-bold text-slate-800 mb-0.5">
            Plainte #{complaint.id} — {complaint.submitter_name}
          </h1>
          <p className="text-xs text-slate-500">
            Reçue le {new Date(complaint.created_at).toLocaleString('fr-FR')} via{' '}
            <strong>{complaint.channel}</strong>
            {complaint.location && ` · ${complaint.location}`}
          </p>
          {complaint.summary && (
            <p className="mt-2 text-sm text-slate-700 italic">"{complaint.summary}"</p>
          )}
        </div>

        <div className="flex flex-col gap-2 flex-shrink-0">
          <select
            value={complaint.status}
            onChange={e => handleStatus(e.target.value)}
            className="text-xs border border-slate-200 rounded-lg px-2 py-1.5 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {STATUSES.map(s => <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>)}
          </select>
          <button
            onClick={() => setShowOverride(!showOverride)}
            className="text-xs flex items-center gap-1 border border-slate-200 rounded-lg px-2 py-1.5 hover:bg-slate-50"
          >
            <Tag size={11} /> Changer priorité
          </button>
          <button
            onClick={handleRescore}
            disabled={saving}
            className="text-xs flex items-center gap-1 border border-slate-200 rounded-lg px-2 py-1.5 hover:bg-slate-50"
          >
            <RefreshCw size={11} className={saving ? 'animate-spin' : ''} /> Re-scorer
          </button>
        </div>
      </div>

      {/* Priority override form */}
      {showOverride && (
        <div className="bg-purple-50 border border-purple-200 rounded-xl p-4 space-y-3">
          <h3 className="text-sm font-semibold text-purple-800">Correction manuelle de priorité</h3>
          <div className="grid grid-cols-2 gap-3">
            <select
              value={overrideForm.priority}
              onChange={e => setOverrideForm(f => ({ ...f, priority: e.target.value }))}
              className="border border-purple-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
            >
              {PRIORITIES.map(p => <option key={p} value={p}>{p}</option>)}
            </select>
            <input
              type="text"
              placeholder="Motif de la correction (obligatoire)"
              value={overrideForm.note}
              onChange={e => setOverrideForm(f => ({ ...f, note: e.target.value }))}
              className="border border-purple-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
            />
          </div>
          <button
            onClick={handleOverride}
            disabled={saving || !overrideForm.note.trim()}
            className="bg-purple-600 hover:bg-purple-700 disabled:bg-purple-300 text-white text-xs font-semibold px-4 py-2 rounded-lg"
          >
            Confirmer
          </button>
        </div>
      )}

      {complaint.officer_note && (
        <div className="bg-purple-50 border border-purple-200 rounded-xl p-4 text-sm text-purple-800">
          <strong>Note officier :</strong> {complaint.officer_note}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* AI Score breakdown */}
        {llm && (
          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
            <h2 className="text-sm font-semibold text-slate-700">Analyse IA — Détail des scores</h2>
            <ScoreBar label="Gravité de l'acte" value={llm.gravity_score} color="#ef4444" />
            <ScoreBar label="Vulnérabilité victime" value={llm.vulnerability_score} color="#f97316" />
            <ScoreBar label="Urgence temporelle" value={llm.urgency_score} color="#3b82f6" />
            <ScoreBar label="Crédibilité du récit" value={llm.credibility_score} color="#8b5cf6" />
            {complaint.score_detail?.ml_score != null && (
              <div className="pt-2 border-t border-slate-100 text-xs text-slate-500 space-y-1">
                <p>Score ML (XGBoost) : <strong>{complaint.score_detail.ml_score.toFixed(1)}</strong></p>
                <p>Score final (hybride) : <strong>{complaint.final_score.toFixed(1)}</strong></p>
              </div>
            )}
            {llm.explanation && (
              <p className="text-xs text-slate-600 bg-slate-50 rounded-lg p-2 italic border border-slate-100">
                {llm.explanation}
              </p>
            )}
            {llm.keywords.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {llm.keywords.map(k => (
                  <span key={k} className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full">{k}</span>
                ))}
              </div>
            )}
          </div>
        )}

        {/* SHAP explanation */}
        {complaint.score_detail?.shap_explanation && (
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-700 mb-3">Explication XAI (SHAP)</h2>
            <div className="space-y-2">
              {Object.entries(complaint.score_detail.shap_explanation)
                .sort(([, a], [, b]) => Math.abs(b) - Math.abs(a))
                .map(([feat, val]) => (
                  <div key={feat} className="flex items-center gap-2 text-xs">
                    <span className="w-32 text-slate-600 truncate">{feat.replace(/_/g, ' ')}</span>
                    <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${Math.min(100, Math.abs(val) * 10)}%`,
                          backgroundColor: val > 0 ? '#ef4444' : '#3b82f6',
                          marginLeft: val < 0 ? 'auto' : undefined,
                        }}
                      />
                    </div>
                    <span className={`w-10 text-right font-mono ${val > 0 ? 'text-red-600' : 'text-blue-600'}`}>
                      {val > 0 ? '+' : ''}{val.toFixed(1)}
                    </span>
                  </div>
                ))}
            </div>
            <p className="text-xs text-slate-400 mt-3">Rouge = hausse du score · Bleu = baisse du score</p>
          </div>
        )}
      </div>

      {/* Similar complaints */}
      {similar.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h2 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
            <GitMerge size={14} />
            Plaintes similaires détectées ({similar.length})
          </h2>
          <div className="space-y-2">
            {similar.map(s => (
              <div
                key={s.id}
                onClick={() => navigate(`/complaints/${s.id}`)}
                className="flex items-center justify-between p-3 border border-slate-100 rounded-lg hover:bg-slate-50 cursor-pointer transition-colors"
              >
                <div className="flex items-center gap-3">
                  <span className="text-xs font-mono bg-slate-100 text-slate-600 px-2 py-0.5 rounded">
                    {Math.round(s.similarity * 100)}% similaire
                  </span>
                  <PriorityBadge priority={s.priority} />
                  <span className="text-sm text-slate-700">#{s.id} — {s.submitter_name}</span>
                </div>
                <span className="text-xs text-slate-400">{s.category}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Attachments */}
      <div className="bg-white rounded-xl border border-slate-200 p-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
            <Paperclip size={14} />
            Pièces jointes ({attachments.length})
          </h2>
          <div>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp,application/pdf"
              className="hidden"
              onChange={handleUpload}
            />
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="flex items-center gap-1.5 text-xs border border-slate-200 rounded-lg px-3 py-1.5 hover:bg-slate-50 disabled:opacity-50 transition-colors"
            >
              <Paperclip size={11} />
              {uploading ? 'Upload en cours...' : 'Ajouter un fichier'}
            </button>
          </div>
        </div>

        {attachments.length === 0 ? (
          <p className="text-xs text-slate-400 py-4 text-center">
            Aucune pièce jointe. Accepté : JPEG, PNG, WEBP, PDF (max 20 Mo).
          </p>
        ) : (
          <div className="space-y-2">
            {attachments.map(att => (
              <div key={att.id} className="border border-slate-100 rounded-lg overflow-hidden">
                <div className="flex items-center gap-3 p-3">
                  {att.file_type.startsWith('image/') ? (
                    <Image size={14} className="text-blue-500 flex-shrink-0" />
                  ) : (
                    <FileText size={14} className="text-red-500 flex-shrink-0" />
                  )}
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium text-slate-700 truncate">{att.filename}</p>
                    <p className="text-xs text-slate-400">
                      {(att.file_size / 1024).toFixed(0)} Ko ·{' '}
                      {att.has_ocr ? (
                        <span className="text-green-600">OCR extrait ({att.ocr_text?.length} car.)</span>
                      ) : (
                        <span className="text-amber-500">OCR en cours...</span>
                      )}
                    </p>
                  </div>
                  {att.has_ocr && (
                    <button
                      onClick={() => setExpandedOcr(expandedOcr === att.id ? null : att.id)}
                      className="flex items-center gap-1 text-xs text-slate-500 hover:text-slate-700"
                    >
                      {expandedOcr === att.id ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                      Texte
                    </button>
                  )}
                </div>
                {expandedOcr === att.id && att.ocr_text && (
                  <div className="px-3 pb-3 border-t border-slate-100">
                    <p className="text-xs text-slate-600 bg-slate-50 rounded p-2 mt-2 whitespace-pre-wrap leading-relaxed max-h-40 overflow-y-auto font-mono">
                      {att.ocr_text}
                    </p>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Full text */}
      <div className="bg-white rounded-xl border border-slate-200 p-5">
        <h2 className="text-sm font-semibold text-slate-700 mb-3">Texte intégral de la plainte</h2>
        <p className="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">{complaint.text}</p>
      </div>
    </div>
  )
}
