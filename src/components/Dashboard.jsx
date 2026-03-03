import { useMemo } from 'react'
import {
  Zap, Droplets, TrendingUp, TrendingDown,
  AlertCircle, CheckCircle, ArrowRight, Upload, PenLine, AlertTriangle,
} from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
  ReferenceLine,
} from 'recharts'
import {
  getReports, getRecentEnergyLogs, getRecentWaterLogs,
  getTotalForMonth, getGoals,
} from '../utils/storage'
import { format, parseISO } from 'date-fns'

// Days elapsed in current month (1-based)
function daysElapsedInMonth() {
  const now = new Date()
  return now.getDate()
}

function daysInCurrentMonth() {
  const now = new Date()
  return new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate()
}

function GoalAlert({ label, current, goal, unit, daysElapsed, daysTotal }) {
  const projected = daysElapsed > 0 ? (current / daysElapsed) * daysTotal : 0
  const pct = goal > 0 ? (current / goal) * 100 : 0
  const projectedPct = goal > 0 ? (projected / goal) * 100 : 0
  const overNow = current > goal
  const projectedOver = projected > goal && !overNow

  if (!overNow && !projectedOver) return null

  return (
    <div className={`flex items-start gap-3 p-3 rounded-lg border ${
      overNow
        ? 'bg-red-900/20 border-red-800/40'
        : 'bg-orange-900/20 border-orange-800/40'
    }`}>
      <AlertTriangle className={`w-4 h-4 shrink-0 mt-0.5 ${overNow ? 'text-red-400' : 'text-orange-400'}`} />
      <p className={`text-sm ${overNow ? 'text-red-300' : 'text-orange-300'}`}>
        {overNow
          ? <>You've used <strong>{current.toFixed(0)} {unit}</strong> — exceeded your monthly {label} goal of <strong>{goal} {unit}</strong> ({pct.toFixed(0)}% of goal).</>
          : <>At your current pace, you're projected to use <strong>{projected.toFixed(0)} {unit}</strong> this month, which would exceed your {label} goal of <strong>{goal} {unit}</strong>.</>
        }
      </p>
    </div>
  )
}

function StatCard({ icon: Icon, label, value, unit, goal, iconBg, iconColor, barColor, overColor }) {
  const pct = goal ? Math.min((value / goal) * 100, 100) : 0
  const overGoal = goal && value > goal
  return (
    <div className="card flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <div className={`p-2 rounded-lg ${iconBg}`}>
          <Icon className={`w-4 h-4 ${iconColor}`} />
        </div>
        <span className="text-sm text-gray-400">{label}</span>
      </div>
      <div>
        <span className="text-3xl font-bold text-gray-100">{value.toFixed(1)}</span>
        <span className="text-gray-400 ml-1 text-sm">{unit}</span>
      </div>
      {goal && (
        <div>
          <div className="flex justify-between text-xs text-gray-500 mb-1">
            <span>Monthly goal: {goal} {unit}</span>
            <span className={overGoal ? 'text-red-400' : iconColor}>
              {pct.toFixed(0)}%
            </span>
          </div>
          <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all ${overGoal ? overColor : barColor}`}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      )}
    </div>
  )
}

function StatusBadge({ status }) {
  const styles = { Fair: 'badge-fair', Good: 'badge-good', Great: 'badge-great' }
  return <span className={styles[status] || 'badge-fair'}>{status}</span>
}

function ComparisonBar({ label, value, max, barClass }) {
  const pct = max ? (value / max) * 100 : 0
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-sm">
        <span className="text-gray-400">{label}</span>
        <span className="font-medium text-gray-200">{value.toLocaleString()} kWh</span>
      </div>
      <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${barClass}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

export default function Dashboard({ onNavigate }) {
  const reports = getReports()
  const energyLogs = getRecentEnergyLogs(30)
  const waterLogs = getRecentWaterLogs(30)
  const goals = getGoals()

  const latestReport = reports[0] || null
  const monthlyEnergy = getTotalForMonth(energyLogs)
  const monthlyWater = getTotalForMonth(waterLogs)
  const daysElapsed = daysElapsedInMonth()
  const daysTotal = daysInCurrentMonth()

  // Build chart data: merge energy + water by date
  const chartData = useMemo(() => {
    const map = {}
    energyLogs.forEach(l => {
      const d = l.date
      if (!map[d]) map[d] = { date: d }
      map[d].energy = (map[d].energy || 0) + parseFloat(l.amount)
    })
    waterLogs.forEach(l => {
      const d = l.date
      if (!map[d]) map[d] = { date: d }
      map[d].water = (map[d].water || 0) + parseFloat(l.amount)
    })
    return Object.values(map)
      .sort((a, b) => new Date(a.date) - new Date(b.date))
      .map(d => ({ ...d, label: format(parseISO(d.date), 'MMM d') }))
  }, [energyLogs, waterLogs])

  const maxComparison = latestReport?.usage?.you
    ? Math.max(
        latestReport.usage.you,
        latestReport.usage.similarHomes || 0,
        latestReport.usage.efficientHomes || 0
      )
    : 1200

  return (
    <div className="space-y-6">
      {/* Hero */}
      <div className="card border-gray-700">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <h1 className="text-2xl font-bold gradient-text mb-1">Your Energy & Water Dashboard</h1>
            <p className="text-gray-400 text-sm">Track, compare, and improve your daily resource usage.</p>
          </div>
          {latestReport && (
            <div className="flex items-center gap-3">
              <div className="text-right">
                <p className="text-xs text-gray-500">Latest report period</p>
                <p className="text-sm text-gray-300">{latestReport.dateRange || 'N/A'}</p>
              </div>
              <StatusBadge status={latestReport.status || 'Fair'} />
            </div>
          )}
        </div>
      </div>

      {/* Goal alerts */}
      {(monthlyEnergy > 0 || monthlyWater > 0) && (
        <div className="space-y-2">
          <GoalAlert
            label="energy"
            current={monthlyEnergy}
            goal={goals.monthlyEnergy}
            unit="kWh"
            daysElapsed={daysElapsed}
            daysTotal={daysTotal}
          />
          <GoalAlert
            label="water"
            current={monthlyWater}
            goal={goals.monthlyWater}
            unit="gal"
            daysElapsed={daysElapsed}
            daysTotal={daysTotal}
          />
        </div>
      )}

      {/* Stat cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <StatCard
          icon={Zap}
          label="Energy Used This Month"
          value={monthlyEnergy}
          unit="kWh"
          goal={goals.monthlyEnergy}
          iconBg="bg-green-900/40"
          iconColor="text-green-400"
          barColor="bg-green-500"
          overColor="bg-red-500"
        />
        <StatCard
          icon={Droplets}
          label="Water Used This Month"
          value={monthlyWater}
          unit="gal"
          goal={goals.monthlyWater}
          iconBg="bg-blue-900/40"
          iconColor="text-blue-400"
          barColor="bg-blue-500"
          overColor="bg-red-500"
        />
      </div>

      {/* Chart */}
      {chartData.length > 0 ? (
        <div className="card">
          <h2 className="text-base font-semibold text-gray-200 mb-4">Usage Over Last 30 Days</h2>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={chartData} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
              <defs>
                <linearGradient id="energyGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="waterGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="label" tick={{ fill: '#6b7280', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#6b7280', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', borderRadius: '8px', color: '#e5e7eb' }}
                labelStyle={{ color: '#9ca3af' }}
              />
              <Legend wrapperStyle={{ fontSize: '12px', color: '#9ca3af' }} />
              <Area type="monotone" dataKey="energy" stroke="#22c55e" fill="url(#energyGrad)" strokeWidth={2} name="Energy (kWh)" dot={false} />
              <Area type="monotone" dataKey="water" stroke="#3b82f6" fill="url(#waterGrad)" strokeWidth={2} name="Water (gal)" dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="card flex flex-col items-center justify-center py-10 gap-3 text-center">
          <PenLine className="w-10 h-10 text-gray-600" />
          <p className="text-gray-400">No usage data yet. Start logging your daily usage.</p>
          <button onClick={() => onNavigate('log')} className="btn-primary flex items-center gap-1.5 text-sm">
            Log Usage <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Latest report comparison */}
      {latestReport ? (
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-gray-200">Pepco Report Comparison</h2>
            <span className="text-xs text-gray-500">{latestReport.dateRange}</span>
          </div>
          <div className="space-y-3">
            {latestReport.usage.efficientHomes && (
              <ComparisonBar label="Efficient Homes (top 20%)" value={latestReport.usage.efficientHomes} max={maxComparison} barClass="bg-green-500" />
            )}
            {latestReport.usage.similarHomes && (
              <ComparisonBar label="Similar Homes" value={latestReport.usage.similarHomes} max={maxComparison} barClass="bg-yellow-500" />
            )}
            {latestReport.usage.you && (
              <ComparisonBar label="You" value={latestReport.usage.you} max={maxComparison} barClass="bg-red-500" />
            )}
          </div>
          {latestReport.percentageHigher !== null && (
            <div className="mt-4 p-3 bg-red-900/20 border border-red-800/30 rounded-lg flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
              <p className="text-sm text-red-300">
                Your usage is <strong>{latestReport.percentageHigher}% higher</strong> than similar homes.
              </p>
            </div>
          )}
          <button
            onClick={() => onNavigate('insights')}
            className="mt-4 text-sm text-green-400 hover:text-green-300 flex items-center gap-1"
          >
            View full insights <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      ) : (
        <div className="card flex flex-col items-center justify-center py-10 gap-3 text-center">
          <Upload className="w-10 h-10 text-gray-600" />
          <p className="text-gray-400">Upload your Pepco report to see how you compare to similar homes.</p>
          <button onClick={() => onNavigate('reports')} className="btn-primary flex items-center gap-1.5 text-sm">
            Upload Report <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Quick tips from latest report */}
      {latestReport?.tips?.length > 0 && (
        <div className="card">
          <h2 className="text-base font-semibold text-gray-200 mb-3">Top Tips From Your Report</h2>
          <div className="space-y-2">
            {latestReport.tips.slice(0, 3).map((tip, i) => (
              <div key={i} className="flex items-start gap-3 p-3 bg-gray-800/50 rounded-lg">
                <CheckCircle className="w-4 h-4 text-green-400 shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-gray-200">{tip.title}</p>
                  {tip.savingsPerYear && (
                    <p className="text-xs text-green-400 mt-0.5">Save up to ${tip.savingsPerYear}/year</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
