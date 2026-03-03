import { useState, useCallback } from 'react'
import { Zap, Droplets, Plus, Trash2, Calendar, Download } from 'lucide-react'
import {
  addEnergyLog, addWaterLog,
  getEnergyLogs, getWaterLogs,
  deleteEnergyLog, deleteWaterLog,
  getGoals,
} from '../utils/storage'
import { format, parseISO } from 'date-fns'

const today = () => new Date().toISOString().split('T')[0]

function exportCSV(logs, filename, unit) {
  const header = 'Date,Amount (' + unit + '),Notes\n'
  const rows = [...logs]
    .sort((a, b) => new Date(a.date) - new Date(b.date))
    .map(l => `${l.date},${parseFloat(l.amount).toFixed(2)},"${(l.notes || '').replace(/"/g, '""')}"`)
    .join('\n')
  const blob = new Blob([header + rows], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function LogTable({ logs, unit, onDelete, color }) {
  if (logs.length === 0) {
    return <p className="text-sm text-gray-500 italic py-2">No entries yet.</p>
  }
  const sorted = [...logs].sort((a, b) => new Date(b.date) - new Date(a.date)).slice(0, 14)
  const colorMap = { energy: 'text-green-400', water: 'text-blue-400' }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-800">
            <th className="text-left text-gray-500 font-medium pb-2 pr-4">Date</th>
            <th className="text-right text-gray-500 font-medium pb-2 pr-4">Amount ({unit})</th>
            <th className="text-left text-gray-500 font-medium pb-2">Notes</th>
            <th className="pb-2 w-8"></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-800/50">
          {sorted.map(log => (
            <tr key={log.id} className="group">
              <td className="py-2 pr-4 text-gray-400">{format(parseISO(log.date), 'MMM d, yyyy')}</td>
              <td className={`py-2 pr-4 text-right font-medium ${colorMap[color] || 'text-gray-300'}`}>
                {parseFloat(log.amount).toFixed(1)}
              </td>
              <td className="py-2 text-gray-500 text-xs truncate max-w-[160px]">{log.notes || '—'}</td>
              <td className="py-2">
                <button
                  onClick={() => onDelete(log.id)}
                  className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 transition-all"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function DailyLogger({ onSave }) {
  const [energyDate, setEnergyDate] = useState(today())
  const [energyAmount, setEnergyAmount] = useState('')
  const [energyNotes, setEnergyNotes] = useState('')

  const [waterDate, setWaterDate] = useState(today())
  const [waterAmount, setWaterAmount] = useState('')
  const [waterNotes, setWaterNotes] = useState('')

  const [energyLogs, setEnergyLogs] = useState(getEnergyLogs)
  const [waterLogs, setWaterLogs] = useState(getWaterLogs)

  const [energyFeedback, setEnergyFeedback] = useState('')
  const [waterFeedback, setWaterFeedback] = useState('')

  const goals = getGoals()

  function submitEnergy(e) {
    e.preventDefault()
    if (!energyAmount || isNaN(energyAmount) || parseFloat(energyAmount) <= 0) return
    addEnergyLog({ date: energyDate, amount: parseFloat(energyAmount), notes: energyNotes })
    setEnergyLogs(getEnergyLogs())
    setEnergyAmount('')
    setEnergyNotes('')
    setEnergyFeedback('Logged!')
    setTimeout(() => setEnergyFeedback(''), 2000)
    onSave?.()
  }

  function submitWater(e) {
    e.preventDefault()
    if (!waterAmount || isNaN(waterAmount) || parseFloat(waterAmount) <= 0) return
    addWaterLog({ date: waterDate, amount: parseFloat(waterAmount), notes: waterNotes })
    setWaterLogs(getWaterLogs())
    setWaterAmount('')
    setWaterNotes('')
    setWaterFeedback('Logged!')
    setTimeout(() => setWaterFeedback(''), 2000)
    onSave?.()
  }

  function handleDeleteEnergy(id) {
    deleteEnergyLog(id)
    setEnergyLogs(getEnergyLogs())
    onSave?.()
  }

  function handleDeleteWater(id) {
    deleteWaterLog(id)
    setWaterLogs(getWaterLogs())
    onSave?.()
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-100">Daily Usage Logger</h1>
        <p className="text-gray-400 text-sm mt-1">
          Record your daily energy and water consumption to track trends over time.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Energy logger */}
        <div className="card space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="p-2 rounded-lg bg-green-900/40">
                <Zap className="w-4 h-4 text-green-400" />
              </div>
              <h2 className="text-base font-semibold text-gray-200">Energy Usage</h2>
            </div>
            {energyLogs.length > 0 && (
              <button
                onClick={() => exportCSV(energyLogs, 'energy-log.csv', 'kWh')}
                className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-300 transition-colors"
                title="Export as CSV"
              >
                <Download className="w-3.5 h-3.5" /> Export
              </button>
            )}
          </div>
          <form onSubmit={submitEnergy} className="space-y-3">
            <div>
              <label className="label">
                <Calendar className="w-3.5 h-3.5 inline mr-1" /> Date
              </label>
              <input
                type="date"
                className="input"
                value={energyDate}
                max={today()}
                onChange={e => setEnergyDate(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Amount (kWh)</label>
              <input
                type="number"
                className="input"
                placeholder="e.g. 18.5"
                min="0"
                step="0.1"
                value={energyAmount}
                onChange={e => setEnergyAmount(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Notes (optional)</label>
              <input
                type="text"
                className="input"
                placeholder="e.g. Ran AC all day"
                value={energyNotes}
                onChange={e => setEnergyNotes(e.target.value)}
              />
            </div>
            <div className="flex items-center gap-3">
              <button type="submit" className="btn-primary flex items-center gap-1.5">
                <Plus className="w-4 h-4" /> Add Entry
              </button>
              {energyFeedback && (
                <span className="text-green-400 text-sm">{energyFeedback}</span>
              )}
            </div>
          </form>

          <div className="border-t border-gray-800 pt-4">
            <p className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-3">Recent Entries</p>
            <LogTable
              logs={energyLogs}
              unit="kWh"
              onDelete={handleDeleteEnergy}
              color="energy"
            />
          </div>
        </div>

        {/* Water logger */}
        <div className="card space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="p-2 rounded-lg bg-blue-900/40">
                <Droplets className="w-4 h-4 text-blue-400" />
              </div>
              <h2 className="text-base font-semibold text-gray-200">Water Usage</h2>
            </div>
            {waterLogs.length > 0 && (
              <button
                onClick={() => exportCSV(waterLogs, 'water-log.csv', 'gal')}
                className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-300 transition-colors"
                title="Export as CSV"
              >
                <Download className="w-3.5 h-3.5" /> Export
              </button>
            )}
          </div>
          <form onSubmit={submitWater} className="space-y-3">
            <div>
              <label className="label">
                <Calendar className="w-3.5 h-3.5 inline mr-1" /> Date
              </label>
              <input
                type="date"
                className="input"
                value={waterDate}
                max={today()}
                onChange={e => setWaterDate(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Amount (gallons)</label>
              <input
                type="number"
                className="input"
                placeholder="e.g. 80"
                min="0"
                step="1"
                value={waterAmount}
                onChange={e => setWaterAmount(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Notes (optional)</label>
              <input
                type="text"
                className="input"
                placeholder="e.g. Did laundry, long shower"
                value={waterNotes}
                onChange={e => setWaterNotes(e.target.value)}
              />
            </div>
            <div className="flex items-center gap-3">
              <button
                type="submit"
                className="flex items-center gap-1.5 bg-blue-700 hover:bg-blue-800 text-white font-medium px-4 py-2 rounded-lg transition-colors duration-150"
              >
                <Plus className="w-4 h-4" /> Add Entry
              </button>
              {waterFeedback && (
                <span className="text-blue-400 text-sm">{waterFeedback}</span>
              )}
            </div>
          </form>

          <div className="border-t border-gray-800 pt-4">
            <p className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-3">Recent Entries</p>
            <LogTable
              logs={waterLogs}
              unit="gal"
              onDelete={handleDeleteWater}
              color="water"
            />
          </div>
        </div>
      </div>

      {/* Quick reference — uses real goals from storage */}
      <div className="card bg-gray-900/50">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">Daily Usage Reference</h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
          {[
            { label: 'US Home Average', energy: 28, water: 82 },
            { label: 'Energy Star Home', energy: 17, water: 55 },
            { label: 'Your Daily Goal', energy: goals.dailyEnergy, water: goals.dailyWater },
          ].map(ref => (
            <div key={ref.label} className="text-center bg-gray-800/50 rounded-lg p-3">
              <p className="text-xs text-gray-500 mb-2">{ref.label}</p>
              <p className="text-sm text-green-400 font-semibold">{ref.energy} kWh</p>
              <p className="text-sm text-blue-400 font-semibold">{ref.water} gal</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
