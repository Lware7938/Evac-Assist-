import { Zap, Droplets, LayoutDashboard, BookOpen, Upload, BarChart2, Target, Menu, X } from 'lucide-react'
import { useState } from 'react'

const TAB_ICONS = {
  dashboard: LayoutDashboard,
  log:       BookOpen,
  reports:   Upload,
  insights:  BarChart2,
  goals:     Target,
}

export default function Navigation({ tabs, activeTab, onTabChange }) {
  const [mobileOpen, setMobileOpen] = useState(false)

  function handleTab(id) {
    onTabChange(id)
    setMobileOpen(false)
  }

  return (
    <header className="bg-gray-900 border-b border-gray-800 sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-4">
        <div className="flex items-center justify-between h-14">
          {/* Logo */}
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-0.5">
              <Zap className="w-5 h-5 text-green-400" />
              <Droplets className="w-5 h-5 text-blue-400" />
            </div>
            <span className="font-bold text-lg tracking-tight">
              <span className="text-green-400">Eco</span>
              <span className="text-blue-400">Track</span>
            </span>
          </div>

          {/* Desktop tabs */}
          <nav className="hidden sm:flex items-center gap-1">
            {tabs.map(tab => {
              const Icon = TAB_ICONS[tab.id]
              return (
                <button
                  key={tab.id}
                  onClick={() => handleTab(tab.id)}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors duration-150 ${
                    activeTab === tab.id
                      ? 'bg-green-600/20 text-green-400 border border-green-600/30'
                      : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800'
                  }`}
                >
                  {Icon && <Icon className="w-3.5 h-3.5" />}
                  {tab.label}
                </button>
              )
            })}
          </nav>

          {/* Mobile hamburger */}
          <button
            className="sm:hidden p-2 text-gray-400 hover:text-gray-200"
            onClick={() => setMobileOpen(o => !o)}
            aria-label="Toggle menu"
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Mobile dropdown */}
      {mobileOpen && (
        <div className="sm:hidden border-t border-gray-800 bg-gray-900 px-4 py-3 space-y-1">
          {tabs.map(tab => {
            const Icon = TAB_ICONS[tab.id]
            return (
              <button
                key={tab.id}
                onClick={() => handleTab(tab.id)}
                className={`flex items-center gap-2 w-full px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  activeTab === tab.id
                    ? 'bg-green-600/20 text-green-400'
                    : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800'
                }`}
              >
                {Icon && <Icon className="w-4 h-4" />}
                {tab.label}
              </button>
            )
          })}
        </div>
      )}
    </header>
  )
}
