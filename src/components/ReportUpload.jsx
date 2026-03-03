import { useState } from 'react'
import { Upload, FileText, Trash2, ChevronDown, ChevronUp, CheckCircle, AlertTriangle } from 'lucide-react'
import { parsePepcoReport } from '../utils/reportParser'
import { saveReport, getReports, deleteReport } from '../utils/storage'
import { format } from 'date-fns'

const SAMPLE_REPORT = `Your electricity use at a glance

Jan 23 - Feb 19, 2026
Graphic shows your energy use status for this bill period on a scale of Fair, Good, and Great. Status indicator is pointing to fair.

Fair    Good    Great

How you compare to others

Efficient homes: 328 kWh
Similar homes: 602 kWh
You: 1,134 kWh

Your energy use was higher than similar homes by
88
%

You used more energy than efficient homes

Top recommended tips for you

Based on your smart meter data, your energy use was highest in heating, water heating, and appliances use.

Keep warm with extra blankets or comforters

Lowering your thermostat by 7-10°F at night can reduce your heating bills by up to 10%. Stay comfortable and save on heating costs by lowering the thermostat and using an extra blanket or two when you go to bed.

Save up to $120 per year

Reduce your water heater's temperature

You can save up to 18% of energy spent on water heating annually by lowering the temperature of your water heater. On average try to keep it at 120°F.

Save up to $110 per year

Set your refrigerator's temperature to 38°F

In most households, the refrigerator is the one thing that is always on. To minimize the cost of running your fridge, make sure its temperature isn't set too cold.

Save up to $25 per year`

function ReportCard({ report, onDelete }) {
  const [expanded, setExpanded] = useState(false)
  return (
    <div className="card">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="p-2 rounded-lg bg-energy-900/30 shrink-0">
            <FileText className="w-4 h-4 text-energy-400" />
          </div>
          <div className="min-w-0">
            <p className="font-medium text-gray-200 text-sm truncate">
              {report.dateRange || 'Pepco Report'}
            </p>
            <p className="text-xs text-gray-500">
              Saved {format(new Date(report.savedAt), 'MMM d, yyyy')}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {report.status && (
            <span className={`badge-${report.status.toLowerCase()}`}>{report.status}</span>
          )}
          <button
            onClick={() => setExpanded(e => !e)}
            className="p-1 text-gray-500 hover:text-gray-300 transition-colors"
          >
            {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
          <button
            onClick={() => onDelete(report.id)}
            className="p-1 text-gray-600 hover:text-red-400 transition-colors"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {expanded && (
        <div className="mt-4 space-y-3 border-t border-gray-800 pt-4">
          <div className="grid grid-cols-3 gap-3">
            {[
              { label: 'You', value: report.usage?.you, color: 'text-red-400' },
              { label: 'Similar Homes', value: report.usage?.similarHomes, color: 'text-yellow-400' },
              { label: 'Efficient Homes', value: report.usage?.efficientHomes, color: 'text-energy-400' },
            ].filter(x => x.value).map(item => (
              <div key={item.label} className="bg-gray-800/50 rounded-lg p-3 text-center">
                <p className={`text-xl font-bold ${item.color}`}>{item.value?.toLocaleString()}</p>
                <p className="text-xs text-gray-500 mt-0.5">kWh — {item.label}</p>
              </div>
            ))}
          </div>
          {report.tips?.length > 0 && (
            <div>
              <p className="text-xs text-gray-500 mb-2 font-medium uppercase tracking-wide">Tips</p>
              <ul className="space-y-1.5">
                {report.tips.map((tip, i) => (
                  <li key={i} className="flex items-center gap-2 text-sm text-gray-300">
                    <CheckCircle className="w-3.5 h-3.5 text-energy-500 shrink-0" />
                    {tip.title}
                    {tip.savingsPerYear && (
                      <span className="text-energy-400 text-xs ml-auto shrink-0">${tip.savingsPerYear}/yr</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default function ReportUpload({ onSaved, onNavigate }) {
  const [text, setText] = useState('')
  const [parsed, setParsed] = useState(null)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)
  const [reports, setReports] = useState(getReports)
  const [dragOver, setDragOver] = useState(false)

  function handleParse() {
    setError('')
    setSaved(false)
    if (!text.trim()) {
      setError('Please paste your Pepco report text first.')
      return
    }
    const result = parsePepcoReport(text)
    if (!result.usage.you && !result.dateRange && !result.status) {
      setError('Could not extract data from the report. Make sure you pasted the full report text.')
      return
    }
    setParsed(result)
  }

  function handleSave() {
    if (!parsed) return
    saveReport(parsed)
    setSaved(true)
    setReports(getReports())
    onSaved?.()
  }

  function handleDelete(id) {
    deleteReport(id)
    setReports(getReports())
  }

  function loadSample() {
    setText(SAMPLE_REPORT)
    setParsed(null)
    setSaved(false)
    setError('')
  }

  function handleDrop(e) {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file && file.type === 'text/plain') {
      const reader = new FileReader()
      reader.onload = ev => setText(ev.target.result)
      reader.readAsText(file)
    } else {
      setError('Only plain text (.txt) files are supported. Please paste the report text directly.')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-100">Upload Pepco Report</h1>
        <p className="text-gray-400 text-sm mt-1">
          Paste your Pepco energy report text below to extract insights automatically.
        </p>
      </div>

      {/* Input area */}
      <div className="card space-y-4">
        <div className="flex items-center justify-between">
          <label className="label !mb-0">Report Text</label>
          <button onClick={loadSample} className="text-xs text-energy-400 hover:text-energy-300">
            Load sample report
          </button>
        </div>
        <div
          className={`relative rounded-lg border-2 border-dashed transition-colors ${
            dragOver ? 'border-energy-500 bg-energy-900/10' : 'border-gray-700'
          }`}
          onDragOver={e => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
        >
          <textarea
            value={text}
            onChange={e => { setText(e.target.value); setParsed(null); setSaved(false); setError('') }}
            placeholder="Paste your Pepco energy report text here, or drag & drop a .txt file…"
            rows={12}
            className="input rounded-lg resize-none border-0 bg-transparent focus:ring-0 font-mono text-xs leading-relaxed"
          />
          {!text && (
            <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none gap-2 opacity-40">
              <Upload className="w-8 h-8 text-gray-500" />
              <span className="text-sm text-gray-500">Drag & drop a .txt file or paste text</span>
            </div>
          )}
        </div>

        {error && (
          <div className="flex items-center gap-2 p-3 bg-red-900/20 border border-red-800/30 rounded-lg">
            <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
            <p className="text-sm text-red-300">{error}</p>
          </div>
        )}

        <div className="flex gap-3">
          <button onClick={handleParse} className="btn-primary flex items-center gap-2">
            <FileText className="w-4 h-4" /> Parse Report
          </button>
          {text && (
            <button onClick={() => { setText(''); setParsed(null); setSaved(false); setError('') }} className="btn-secondary">
              Clear
            </button>
          )}
        </div>
      </div>

      {/* Parsed preview */}
      {parsed && (
        <div className="card space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-gray-200">Extracted Data</h2>
            {parsed.status && <span className={`badge-${parsed.status.toLowerCase()}`}>{parsed.status}</span>}
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[
              { label: 'Period', value: parsed.dateRange || '—' },
              { label: 'Your Usage', value: parsed.usage.you ? `${parsed.usage.you.toLocaleString()} kWh` : '—' },
              { label: 'Similar Homes', value: parsed.usage.similarHomes ? `${parsed.usage.similarHomes.toLocaleString()} kWh` : '—' },
              { label: 'Efficient Homes', value: parsed.usage.efficientHomes ? `${parsed.usage.efficientHomes.toLocaleString()} kWh` : '—' },
            ].map(item => (
              <div key={item.label} className="bg-gray-800/60 rounded-lg p-3">
                <p className="text-xs text-gray-500 mb-1">{item.label}</p>
                <p className="text-sm font-medium text-gray-200">{item.value}</p>
              </div>
            ))}
          </div>

          {parsed.percentageHigher !== null && (
            <p className="text-sm text-orange-300">
              Your usage is <strong>{parsed.percentageHigher}%</strong> higher than similar homes.
            </p>
          )}

          {parsed.tips.length > 0 && (
            <div>
              <p className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">Detected Tips</p>
              <ul className="space-y-1">
                {parsed.tips.map((tip, i) => (
                  <li key={i} className="text-sm text-gray-300 flex items-center gap-2">
                    <CheckCircle className="w-3.5 h-3.5 text-energy-500 shrink-0" />
                    {tip.title}
                    {tip.savingsPerYear && (
                      <span className="text-energy-400 ml-auto text-xs">${tip.savingsPerYear}/yr</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex gap-3">
            {!saved ? (
              <button onClick={handleSave} className="btn-primary">Save Report</button>
            ) : (
              <div className="flex items-center gap-2 text-energy-400 text-sm">
                <CheckCircle className="w-4 h-4" /> Saved!
                <button onClick={() => onNavigate?.('insights')} className="ml-2 underline text-energy-400 hover:text-energy-300">
                  View Insights →
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Saved reports */}
      {reports.length > 0 && (
        <div>
          <h2 className="text-base font-semibold text-gray-200 mb-3">Saved Reports ({reports.length})</h2>
          <div className="space-y-3">
            {reports.map(r => (
              <ReportCard key={r.id} report={r} onDelete={handleDelete} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
