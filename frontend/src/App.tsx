import { useState } from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { LayoutDashboard, PlusCircle, Shield, LogOut, Bell, X } from 'lucide-react'
import { useAuth } from './hooks/useAuth'
import { useWebSocket, WsNotification } from './hooks/useWebSocket'

const PRIORITY_LABEL: Record<string, string> = {
  P1_CRITIQUE: 'P1 CRITIQUE',
  P2_URGENT: 'P2 URGENT',
}

export default function App() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [notifications, setNotifications] = useState<WsNotification[]>([])

  useWebSocket((n) => {
    setNotifications(prev => [n, ...prev].slice(0, 5))
  })

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
      isActive ? 'bg-blue-50 text-blue-700' : 'text-slate-600 hover:bg-slate-100'
    }`

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* WebSocket alert banner */}
      {notifications.length > 0 && (
        <div className="bg-red-600 text-white text-xs">
          {notifications.map((n, i) => (
            <div key={i} className="max-w-7xl mx-auto px-4 py-1.5 flex items-center justify-between gap-4">
              <div className="flex items-center gap-2">
                <Bell size={12} />
                <span>
                  Nouvelle plainte <strong>#{n.id}</strong> —{' '}
                  <strong>{PRIORITY_LABEL[n.priority] ?? n.priority}</strong> · Score {n.score.toFixed(0)}/100
                </span>
                <button
                  onClick={() => navigate(`/complaints/${n.id}`)}
                  className="underline font-semibold hover:no-underline"
                >
                  Voir
                </button>
              </div>
              <button onClick={() => setNotifications(prev => prev.filter((_, j) => j !== i))}>
                <X size={12} />
              </button>
            </div>
          ))}
        </div>
      )}

      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Shield className="text-blue-600" size={22} />
            <span className="font-bold text-slate-800 text-base">PlaintegIA</span>
            <span className="text-xs text-slate-400 bg-slate-100 px-2 py-0.5 rounded-full ml-1">
              v2.0
            </span>
          </div>

          <nav className="flex items-center gap-1">
            {user && (
              <NavLink to="/" end className={linkClass}>
                <LayoutDashboard size={15} />
                Tableau de bord
              </NavLink>
            )}
            <NavLink to="/submit" className={linkClass}>
              <PlusCircle size={15} />
              Nouvelle plainte
            </NavLink>
            {user ? (
              <div className="flex items-center gap-2 ml-2 pl-2 border-l border-slate-200">
                <span className="text-xs text-slate-500">
                  {user.username} · <span className="capitalize">{user.role}</span>
                </span>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-1 text-xs text-slate-500 hover:text-slate-800 px-2 py-1.5 rounded-lg hover:bg-slate-100 transition-colors"
                >
                  <LogOut size={13} />
                  Déconnexion
                </button>
              </div>
            ) : (
              <NavLink to="/login" className={linkClass}>
                <Shield size={15} />
                Connexion
              </NavLink>
            )}
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
