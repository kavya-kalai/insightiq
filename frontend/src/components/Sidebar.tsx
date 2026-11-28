import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { authApi } from '../api'
import {
  LayoutDashboard, Database, Sparkles, FlaskConical, BarChart3,
  MessageSquare, History, LogOut, Zap
} from 'lucide-react'

const NAV_ITEMS = [
  { to: '/projects', icon: LayoutDashboard, label: 'Projects' },
  { to: '/datasets', icon: Database, label: 'Datasets' },
  { to: '/health', icon: Sparkles, label: 'Data Health' },
  { to: '/clean', icon: FlaskConical, label: 'Clean Studio' },
  { to: '/eda', icon: BarChart3, label: 'Auto EDA' },
  { to: '/analyst', icon: MessageSquare, label: 'AI Analyst' },
  { to: '/versions', icon: History, label: 'Versions' },
]

export default function Sidebar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    try { await authApi.logout() } catch { /* silent */ }
    logout()
    navigate('/login')
  }

  return (
    <aside className="w-64 h-screen flex flex-col bg-gray-900 border-r border-gray-800 fixed left-0 top-0">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-gray-800">
        <div className="flex items-center gap-2">
          <Zap className="text-brand-500" size={22} />
          <span className="text-lg font-bold text-white">InsightIQ</span>
        </div>
        <p className="text-xs text-gray-500 mt-0.5">Autonomous Data Intelligence</p>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-brand-600 text-white'
                  : 'text-gray-400 hover:bg-gray-800 hover:text-white'
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* User + Logout */}
      <div className="px-4 py-4 border-t border-gray-800">
        <div className="flex items-center gap-3 mb-3">
          <div className="w-8 h-8 rounded-full bg-brand-600 flex items-center justify-center text-white text-sm font-bold">
            {(user?.full_name || user?.email || 'U')[0].toUpperCase()}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-white truncate">{user?.full_name || 'User'}</p>
            <p className="text-xs text-gray-500 truncate">{user?.email}</p>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="flex items-center gap-2 w-full px-3 py-2 rounded-lg text-sm text-gray-400 hover:bg-gray-800 hover:text-white transition-colors"
          aria-label="Log out"
        >
          <LogOut size={16} />
          Log out
        </button>
      </div>
    </aside>
  )
}
