import { useMemo } from 'react'
import { FileText, TrendingDown, DollarSign, Zap, Droplets, Info } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, Radar, Cell
} from 'recharts'
import { getReports, getRecentEnergyLogs, getRecentWaterLogs } from '../utils/storage'
import { getCategoryLabel, getCategoryColor, getStatusLevel } from '../utils/reportParser'
import { format, parseISO, startOfMonth, endOfMonth, eachDayOfInterval } from 'date-fns'

const STATUS_COLORS = { Fair: '#f97316', Good: '#eab308', Great: '#22c55e' }
const STATUS_DESCRIPTIONS = {
  Fair: 'Your usage is above average for similar homes. There is significant room to improve.',
  Good: 'Your usage is near the average. Small changes can put you in the efficient category.',
  Great: 'Excellent! Your usage is among the most efficient in your area. Keep it up!',
}

const TIP_CATEGORY_COLORS = {
  heating: 'bg-orange-900/30 border-orange-700/30 text-orange-300',
  water_heating: 'bg-blue-900/30 border-blue-700/30 text-blue-300',
  appliances: 'bg-purple-900/30 border-purple-700/30 text-purple-300',
  general: 'bg-gray-800/60 border-gray-700/30 text-gray-300',
}

function TipCard({ tip }) {
  const colorClass = TIP_CATEGORY_COLORS[tip.category] || TIP_CATEGORY_COLORS.general
  return (
    <div className={`rounded-xl border p-4 ${colorClass}`}>
      <div className="flex items-start justify-between gap-3 mb-2">
        <h3 className="font-semibold text-sm leading-snug">{tip.title}</h3>
        {tip.savingsPerYear && (
          <div className="flex items-center gap-1 shrink-0 bg-energy-900/40 text-energy-300 rounded-full px-2 py-0.5 text-xs font-medium border border-energy-700/30">
            <DollarSign className="w-3 h-3" />
            ${tip.savingsPerYear}/yr
          </div>
        )}
      </div>
      {tip.description && <p className="text-xs opacity-80 leading-relaxed">{tip.description}</p>}
      <span className="inline-block mt-2 text-xs uppercase tracking-wide font-medium opacity-60">
        {getCategoryLabel(tip.category)}
      </span>
    </div>
  )
}

function StatusGauge({ status }) {
  const level = getStatusLevel(status)
  const segments = ['Fair', 'Good', 'Great']
  return (
    <div className="flex items-center gap-1">
      {segments.map((s, i) => (
        <div
          key={s}
          className={`h-2 flex-1 rounded-full transition-all ${
            i <= level
              ? `bg-[${STATUS_COLORS[s]}]`
              : 'bg-gray-700'
          }`}
          style={{ backgroundColor: i <= level ? STATUS_COLORS[s] : undefined }}
        />
      ))}
    </div>
  )
}

export default function InsightsPanel() {
  const reports = getReports()
  const energyLogs = getRecentEnergyLogs(60)
  const waterLogs = getRecentWaterLogs(60)

  const latestReport = reports[0] || null

  // Per-report comparison chart data
  const comparisonData = useMemo(() => {
    return reports.slice(0, 6).reverse().map(r => ({
      period: r.dateRange?.split(' - ')[0] || 'N/A',
      you: r.usage?.you || 0,
      similar: r.usage?.similarHomes || 0,
      efficient: r.usage?.efficientHomes || 0,
    }))
  }, [reports])

  // Monthly energy totals
  const monthlyEnergy = useMemo(() => {
    const map = {}
    energyLogs.forEach(l => {
      const month = format(parseISO(l.date), 'MMM yyyy')
      map[month] = (map[month] || 0) + parseFloat(l.amount)
    })
    return Object.entries(map).map(([month, total]) => ({ month, total: parseFloat(total.toFixed(1)) }))
  }, [energyLogs])

  // All tips from all reports (deduplicated)
  const allTips = useMemo(() => {
    const seen = new Set()
    const tips = []
    reports.forEach(r => {
      (r.tips || []).forEach(tip => {
        if (!seen.has(tip.title)) {
          seen.add(tip.title)
          tips.push(tip)
        }
      })
    })
    return tips.sort((a, b) => (b.savingsPerYear || 0) - (a.savingsPerYear || 0))
  }, [reports])

  const totalPotentialSavings = allTips.reduce((sum, t) => sum + (t.savingsPerYear || 0), 0)

  if (reports.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 gap-4 text-center">
        <FileText className="w-14 h-14 text-gray-700" />
        <h2 className="text-xl font-bold text-gray-300">No Reports Yet</h2>
        <p className="text-gray-500 max-w-sm">
          Upload a Pepco energy report to see personalized insights, comparisons, and savings tips.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-100">Insights</h1>
        <p className="text-gray-400 text-sm mt-1">
          Analysis from {reports.length} saved report{reports.length !== 1 ? 's' : ''}.
        </p>
      </div>

      {/* Latest status */}
      {latestReport && (
        <div className="card">
          <div className="flex flex-wrap items-start gap-4 justify-between">
            <div className="min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <h2 className="text-base font-semibold text-gray-200">Energy Status</h2>
                <span className={`badge-${latestReport.status?.toLowerCase() || 'fair'}`}>
                  {latestReport.status || 'Fair'}
                </span>
              </div>
              <p className="text-sm text-gray-400 max-w-md">
                {STATUS_DESCRIPTIONS[latestReport.status] || STATUS_DESCRIPTIONS.Fair}
              </p>
              <div className="mt-3 w-48">
                <StatusGauge status={latestReport.status || 'Fair'} />
                <div className="flex justify-between text-xs text-gray-600 mt-1">
                  <span>Fair</span><span>Good</span><span>Great</span>
                </div>
              </div>
            </div>
            {totalPotentialSavings > 0 && (
              <div className="bg-energy-900/20 border border-energy-700/30 rounded-xl p-4 text-center shrink-0">
                <TrendingDown className="w-6 h-6 text-energy-400 mx-auto mb-1" />
                <p className="text-2xl font-bold text-energy-300">${totalPotentialSavings}</p>
                <p className="text-xs text-gray-500">potential annual savings</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Comparison chart (multi-period) */}
      {comparisonData.length > 0 && (
        <div className="card">
          <h2 className="text-base font-semibold text-gray-200 mb-4">Usage Comparison by Period</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={comparisonData} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="period" tick={{ fill: '#6b7280', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#6b7280', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', borderRadius: '8px', color: '#e5e7eb' }}
                formatter={(v, name) => [`${v.toLocaleString()} kWh`, name]}
              />
              <Bar dataKey="efficient" name="Efficient Homes" fill="#22c55e" radius={[3, 3, 0, 0]} />
              <Bar dataKey="similar" name="Similar Homes" fill="#eab308" radius={[3, 3, 0, 0]} />
              <Bar dataKey="you" name="You" fill="#ef4444" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <div className="flex gap-4 mt-2 justify-center">
            {[['#22c55e', 'Efficient Homes'], ['#eab308', 'Similar Homes'], ['#ef4444', 'You']].map(([color, label]) => (
              <span key={label} className="flex items-center gap-1.5 text-xs text-gray-500">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }} />{label}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Monthly logged energy trend */}
      {monthlyEnergy.length > 0 && (
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Zap className="w-4 h-4 text-energy-400" />
            <h2 className="text-base font-semibold text-gray-200">Monthly Logged Energy</h2>
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={monthlyEnergy} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="month" tick={{ fill: '#6b7280', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#6b7280', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', borderRadius: '8px', color: '#e5e7eb' }}
                formatter={v => [`${v} kWh`]}
              />
              <Bar dataKey="total" name="Energy (kWh)" fill="#22c55e" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Tips */}
      {allTips.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-base font-semibold text-gray-200">
              All Savings Tips ({allTips.length})
            </h2>
            {totalPotentialSavings > 0 && (
              <span className="text-xs text-energy-400">
                Up to ${totalPotentialSavings}/yr total savings
              </span>
            )}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {allTips.map((tip, i) => (
              <TipCard key={i} tip={tip} />
            ))}
          </div>
        </div>
      )}

      {/* Usage breakdown from reports */}
      {latestReport?.usage && (
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Info className="w-4 h-4 text-gray-400" />
            <h2 className="text-base font-semibold text-gray-200">About Your Comparison Group</h2>
          </div>
          <p className="text-sm text-gray-400 leading-relaxed">
            Efficient homes represent the top 20% of similar homes in your area that used the least energy.
            To create this group, Pepco uses your home profile to find ~100 single-family homes nearby
            with similar heating sources and square footage.
          </p>
          <div className="mt-4 p-3 bg-gray-800/40 rounded-lg text-sm text-gray-400">
            <strong className="text-gray-300">Goal:</strong> Aim to reduce your usage toward the{' '}
            <span className="text-energy-400 font-medium">
              {latestReport.usage.efficientHomes?.toLocaleString() || '—'} kWh
            </span>{' '}
            efficient homes benchmark.
          </div>
        </div>
      )}
    </div>
  )
}
