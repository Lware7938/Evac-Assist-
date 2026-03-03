import { useState } from 'react'
import { Target, Zap, Droplets, Save, CheckCircle, Info } from 'lucide-react'
import { getGoals, saveGoals, getHomeProfile, saveHomeProfile } from '../utils/storage'

function GoalInput({ icon: Icon, label, description, value, onChange, unit, min, max, color }) {
  return (
    <div className="card space-y-3">
      <div className="flex items-center gap-2">
        <div className={`p-2 rounded-lg bg-${color}-900/40`}>
          <Icon className={`w-4 h-4 text-${color}-400`} />
        </div>
        <div>
          <p className="font-medium text-gray-200 text-sm">{label}</p>
          <p className="text-xs text-gray-500">{description}</p>
        </div>
      </div>
      <div className="flex items-center gap-3">
        <input
          type="number"
          className="input max-w-[140px]"
          min={min}
          max={max}
          step={unit === 'kWh' ? 10 : 50}
          value={value}
          onChange={e => onChange(parseFloat(e.target.value) || 0)}
        />
        <span className="text-gray-400 text-sm">{unit}</span>
      </div>
      {/* Visual scale */}
      <div className="text-xs text-gray-600 flex justify-between">
        <span>{min} {unit} (min)</span>
        <span>{max} {unit} (max)</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={unit === 'kWh' ? 10 : 50}
        value={value}
        onChange={e => onChange(parseFloat(e.target.value))}
        className={`w-full accent-${color}-500 h-1.5 bg-gray-800 rounded-lg appearance-none cursor-pointer`}
      />
    </div>
  )
}

export default function Goals({ onSaved }) {
  const [goals, setGoals] = useState(getGoals)
  const [profile, setProfile] = useState(getHomeProfile)
  const [saved, setSaved] = useState(false)

  function updateGoal(key, val) {
    setGoals(g => ({ ...g, [key]: val }))
    setSaved(false)
  }

  function updateProfile(key, val) {
    setProfile(p => ({ ...p, [key]: val }))
    setSaved(false)
  }

  function handleSave() {
    saveGoals(goals)
    saveHomeProfile(profile)
    setSaved(true)
    setTimeout(() => setSaved(false), 2500)
    onSaved?.()
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-100">Goals & Home Profile</h1>
        <p className="text-gray-400 text-sm mt-1">
          Set your monthly and daily usage targets to track your progress toward efficiency.
        </p>
      </div>

      {/* Monthly goals */}
      <div>
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wide mb-3 flex items-center gap-2">
          <Target className="w-4 h-4" /> Monthly Goals
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <GoalInput
            icon={Zap}
            label="Monthly Energy Goal"
            description="Target total electricity usage per month"
            value={goals.monthlyEnergy}
            onChange={val => updateGoal('monthlyEnergy', val)}
            unit="kWh"
            min={100}
            max={2000}
            color="energy"
          />
          <GoalInput
            icon={Droplets}
            label="Monthly Water Goal"
            description="Target total water usage per month"
            value={goals.monthlyWater}
            onChange={val => updateGoal('monthlyWater', val)}
            unit="gal"
            min={500}
            max={10000}
            color="water"
          />
        </div>
      </div>

      {/* Daily goals */}
      <div>
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wide mb-3 flex items-center gap-2">
          <Target className="w-4 h-4" /> Daily Goals
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <GoalInput
            icon={Zap}
            label="Daily Energy Goal"
            description="Target electricity usage per day"
            value={goals.dailyEnergy}
            onChange={val => updateGoal('dailyEnergy', val)}
            unit="kWh"
            min={5}
            max={100}
            color="energy"
          />
          <GoalInput
            icon={Droplets}
            label="Daily Water Goal"
            description="Target water usage per day"
            value={goals.dailyWater}
            onChange={val => updateGoal('dailyWater', val)}
            unit="gal"
            min={10}
            max={500}
            color="water"
          />
        </div>
      </div>

      {/* Home profile */}
      <div>
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wide mb-3 flex items-center gap-2">
          <Info className="w-4 h-4" /> Home Profile
        </h2>
        <div className="card space-y-4">
          <p className="text-xs text-gray-500">
            Your home profile helps provide more accurate comparisons with similar homes in your area.
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label">Square Footage</label>
              <input
                type="number"
                className="input"
                placeholder="e.g. 1800"
                min="200"
                max="10000"
                value={profile.squareFootage}
                onChange={e => updateProfile('squareFootage', e.target.value)}
              />
            </div>
            <div>
              <label className="label">Number of Occupants</label>
              <input
                type="number"
                className="input"
                min="1"
                max="20"
                value={profile.numOccupants}
                onChange={e => updateProfile('numOccupants', parseInt(e.target.value) || 1)}
              />
            </div>
            <div>
              <label className="label">Heating Source</label>
              <select
                className="input"
                value={profile.heatingSource}
                onChange={e => updateProfile('heatingSource', e.target.value)}
              >
                <option value="electric">Electric</option>
                <option value="gas">Natural Gas</option>
                <option value="oil">Oil</option>
                <option value="heat_pump">Heat Pump</option>
                <option value="propane">Propane</option>
              </select>
            </div>
            <div>
              <label className="label">Home Type</label>
              <select
                className="input"
                value={profile.homeType}
                onChange={e => updateProfile('homeType', e.target.value)}
              >
                <option value="single-family">Single Family</option>
                <option value="townhouse">Townhouse</option>
                <option value="condo">Condo / Apartment</option>
                <option value="mobile">Mobile Home</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Benchmarks */}
      <div className="card bg-gray-900/50">
        <h3 className="text-sm font-semibold text-gray-300 mb-3 flex items-center gap-2">
          <Info className="w-4 h-4 text-gray-500" /> Benchmark Reference
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-center">
          {[
            { label: 'US Avg Home', energy: '900', water: '3,000', unit: 'kWh / gal / month' },
            { label: 'Energy Star', energy: '540', water: '1,800', unit: 'kWh / gal / month' },
            { label: 'Pepco Efficient', energy: '~328', water: '—', unit: 'kWh (from your report)' },
          ].map(b => (
            <div key={b.label} className="bg-gray-800/60 rounded-lg p-3">
              <p className="text-xs text-gray-500 mb-2">{b.label}</p>
              <p className="text-sm font-bold text-energy-400">{b.energy}</p>
              <p className="text-sm font-bold text-water-400">{b.water}</p>
              <p className="text-xs text-gray-600 mt-1">{b.unit}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <button onClick={handleSave} className="btn-primary flex items-center gap-2">
          <Save className="w-4 h-4" /> Save Goals & Profile
        </button>
        {saved && (
          <span className="flex items-center gap-1.5 text-energy-400 text-sm">
            <CheckCircle className="w-4 h-4" /> Saved successfully!
          </span>
        )}
      </div>
    </div>
  )
}
