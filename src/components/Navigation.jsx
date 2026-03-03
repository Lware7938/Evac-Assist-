import { Zap, Droplets } from 'lucide-react'

export default function Navigation({ tabs, activeTab, onTabChange }) {
  return (
    <header className="bg-gray-900 border-b border-gray-800 sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-4">
        <div className="flex items-center justify-between h-14">
          {/* Logo */}
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1">
              <Zap className="w-5 h-5 text-energy-500" />
              <Droplets className="w-5 h-5 text-water-500" />
            </div>
            <span className="font-bold text-lg tracking-tight">
              <span className="text-energy-400">Eco</span>
              <span className="text-water-400">Track</span>
            </span>
          </div>

          {/* Tabs */}
          <nav className="flex items-center gap-1">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => onTabChange(tab.id)}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors duration-150 ${
                  activeTab === tab.id
                    ? 'bg-energy-600/20 text-energy-400 border border-energy-600/30'
                    : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
      </div>
    </header>
  )
}
