import { Outlet, NavLink } from 'react-router-dom'
import { LayoutDashboard, PlusCircle, Shield } from 'lucide-react'

export default function App() {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
      isActive ? 'bg-blue-50 text-blue-700' : 'text-slate-600 hover:bg-slate-100'
    }`

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Shield className="text-blue-600" size={22} />
            <span className="font-bold text-slate-800 text-base">
              PlaintegIA
            </span>
            <span className="text-xs text-slate-400 bg-slate-100 px-2 py-0.5 rounded-full ml-1">
              Système de priorisation IA
            </span>
          </div>
          <nav className="flex items-center gap-1">
            <NavLink to="/" end className={linkClass}>
              <LayoutDashboard size={15} />
              Tableau de bord
            </NavLink>
            <NavLink to="/submit" className={linkClass}>
              <PlusCircle size={15} />
              Nouvelle plainte
            </NavLink>
          </nav>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
