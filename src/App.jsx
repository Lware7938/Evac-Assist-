import { useState } from 'react'
import Navigation from './components/Navigation'
import Dashboard from './components/Dashboard'
import ReportUpload from './components/ReportUpload'
import DailyLogger from './components/DailyLogger'
import InsightsPanel from './components/InsightsPanel'
import Goals from './components/Goals'

const TABS = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'log', label: 'Daily Log' },
  { id: 'reports', label: 'Upload Report' },
  { id: 'insights', label: 'Insights' },
  { id: 'goals', label: 'Goals' },
]

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard')
  const [refreshKey, setRefreshKey] = useState(0)

  const refresh = () => setRefreshKey(k => k + 1)

  return (
    <div className="min-h-screen bg-gray-950">
      <Navigation tabs={TABS} activeTab={activeTab} onTabChange={setActiveTab} />
      <main className="max-w-6xl mx-auto px-4 py-6">
        {activeTab === 'dashboard' && <Dashboard key={refreshKey} onNavigate={setActiveTab} />}
        {activeTab === 'log' && <DailyLogger onSave={refresh} />}
        {activeTab === 'reports' && <ReportUpload onSaved={refresh} onNavigate={setActiveTab} />}
        {activeTab === 'insights' && <InsightsPanel key={refreshKey} />}
        {activeTab === 'goals' && <Goals onSaved={refresh} />}
      </main>
    </div>
  )
}
