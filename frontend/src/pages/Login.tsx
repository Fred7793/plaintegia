import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Shield, LogIn } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ username: '', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(form.username, form.password)
      navigate('/')
    } catch {
      setError('Identifiants incorrects.')
    }
    setLoading(false)
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="w-full max-w-sm">
        <div className="flex items-center justify-center gap-2 mb-8">
          <Shield className="text-blue-600" size={28} />
          <span className="text-xl font-bold text-slate-800">PlaintegIA</span>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h1 className="text-base font-semibold text-slate-800 mb-1">Connexion</h1>
          <p className="text-xs text-slate-500 mb-6">Accès réservé aux officiers habilités</p>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Identifiant</label>
              <input
                type="text"
                required
                autoComplete="username"
                value={form.username}
                onChange={e => setForm(f => ({ ...f, username: e.target.value }))}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="officier1"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Mot de passe</label>
              <input
                type="password"
                required
                autoComplete="current-password"
                value={form.password}
                onChange={e => setForm(f => ({ ...f, password: e.target.value }))}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            {error && (
              <p className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">{error}</p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-300 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm"
            >
              <LogIn size={14} />
              {loading ? 'Connexion...' : 'Se connecter'}
            </button>
          </form>

          <p className="text-xs text-slate-400 text-center mt-4">
            Comptes par défaut :<br />
            <code>officier1 / officier1234</code> &nbsp;·&nbsp; <code>admin / admin1234</code>
          </p>
        </div>

        <p className="text-xs text-slate-400 text-center mt-4">
          Pour déposer une plainte anonymement →{' '}
          <a href="/submit" className="text-blue-500 hover:underline">formulaire public</a>
        </p>
      </div>
    </div>
  )
}
