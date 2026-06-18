import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Send, CheckCircle, Copy, Check } from 'lucide-react'
import { submitComplaint } from '../api'

export default function SubmitComplaint() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    text: '',
    submitter_name: '',
    submitter_email: '',
    channel: 'web',
    location: '',
    incident_date: '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [submitted, setSubmitted] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)

  const set = (k: string, v: string) => setForm(f => ({ ...f, [k]: v }))

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (form.text.length < 20) {
      setError('La description doit contenir au moins 20 caractères.')
      return
    }
    setSubmitting(true)
    try {
      const res = await submitComplaint(form)
      setSubmitted(res.id)
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Erreur lors de la soumission.')
    }
    setSubmitting(false)
  }

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  if (submitted) {
    const trackingRef = `PLT-${String(submitted).padStart(6, '0')}`
    return (
      <div className="max-w-lg mx-auto mt-16 space-y-4">
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center space-y-4">
          <CheckCircle className="mx-auto text-green-500" size={52} />
          <div>
            <h2 className="text-xl font-bold text-slate-800">Plainte enregistrée</h2>
            <p className="text-sm text-slate-500 mt-1">
              L'analyse IA est en cours — quelques secondes suffisent.
            </p>
          </div>

          {/* Tracking reference */}
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
            <p className="text-xs text-slate-500 mb-1">Numéro de référence</p>
            <div className="flex items-center justify-center gap-2">
              <span className="text-2xl font-mono font-bold text-slate-800 tracking-wider">
                {trackingRef}
              </span>
              <button
                onClick={() => handleCopy(trackingRef)}
                className="p-1.5 rounded-lg hover:bg-slate-200 text-slate-500 transition-colors"
                title="Copier"
              >
                {copied ? <Check size={14} className="text-green-500" /> : <Copy size={14} />}
              </button>
            </div>
            <p className="text-xs text-slate-400 mt-2">
              Conservez ce numéro pour suivre le traitement de votre plainte.
            </p>
          </div>

          {/* Estimated time */}
          <div className="text-xs text-slate-500 bg-blue-50 border border-blue-100 rounded-lg px-3 py-2">
            Délai estimé de traitement : <strong className="text-blue-700">24–48h ouvrées</strong>
          </div>

          <div className="flex gap-3 justify-center pt-2">
            <button
              onClick={() => navigate(`/complaints/${submitted}`)}
              className="bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-4 py-2 rounded-lg"
            >
              Voir l'analyse
            </button>
            <button
              onClick={() => { setSubmitted(null); setForm({ text: '', submitter_name: '', submitter_email: '', channel: 'web', location: '', incident_date: '' }) }}
              className="bg-slate-100 hover:bg-slate-200 text-slate-700 text-sm font-semibold px-4 py-2 rounded-lg"
            >
              Nouvelle plainte
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto">
      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <h1 className="text-lg font-bold text-slate-800 mb-1">Nouvelle plainte</h1>
        <p className="text-sm text-slate-500 mb-6">
          Le système IA analysera automatiquement votre plainte et lui attribuera un niveau de priorité.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Nom complet *</label>
              <input
                type="text"
                required
                value={form.submitter_name}
                onChange={e => set('submitter_name', e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Jean Dupont"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Email *</label>
              <input
                type="email"
                required
                value={form.submitter_email}
                onChange={e => set('submitter_email', e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="jean@exemple.fr"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Canal de dépôt</label>
              <select
                value={form.channel}
                onChange={e => set('channel', e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="web">Formulaire web</option>
                <option value="email">Email</option>
                <option value="phone">Téléphone</option>
                <option value="guichet">Guichet</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Date de l'incident</label>
              <input
                type="date"
                value={form.incident_date}
                onChange={e => set('incident_date', e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Lieu</label>
            <input
              type="text"
              value={form.location}
              onChange={e => set('location', e.target.value)}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Paris 11e, rue de la République..."
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              Description des faits *{' '}
              <span className="text-slate-400 font-normal">({form.text.length}/5000 car.)</span>
            </label>
            <textarea
              required
              rows={7}
              value={form.text}
              onChange={e => set('text', e.target.value)}
              maxLength={5000}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
              placeholder="Décrivez les faits en détail : date, heure, lieu, personnes impliquées, déroulement, preuves disponibles..."
            />
          </div>

          {error && (
            <p className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">{error}</p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-300 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm"
          >
            <Send size={15} />
            {submitting ? 'Envoi en cours...' : 'Soumettre la plainte'}
          </button>
        </form>
      </div>
    </div>
  )
}
