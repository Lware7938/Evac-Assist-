const KEYS = {
  REPORTS: 'ecotrack_reports',
  ENERGY_LOGS: 'ecotrack_energy_logs',
  WATER_LOGS: 'ecotrack_water_logs',
  GOALS: 'ecotrack_goals',
  HOME_PROFILE: 'ecotrack_home_profile',
}

function load(key, fallback = null) {
  try {
    const raw = localStorage.getItem(key)
    return raw ? JSON.parse(raw) : fallback
  } catch {
    return fallback
  }
}

function save(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch (e) {
    console.error('Storage error:', e)
  }
}

// ---- Reports ----
export function getReports() {
  return load(KEYS.REPORTS, [])
}

export function saveReport(report) {
  const reports = getReports()
  const entry = { ...report, id: Date.now(), savedAt: new Date().toISOString() }
  reports.unshift(entry)
  save(KEYS.REPORTS, reports.slice(0, 20)) // keep last 20
  return entry
}

export function deleteReport(id) {
  const reports = getReports().filter(r => r.id !== id)
  save(KEYS.REPORTS, reports)
}

// ---- Energy Logs ----
export function getEnergyLogs() {
  return load(KEYS.ENERGY_LOGS, [])
}

export function addEnergyLog(entry) {
  const logs = getEnergyLogs()
  const record = { ...entry, id: Date.now(), createdAt: new Date().toISOString() }
  logs.push(record)
  save(KEYS.ENERGY_LOGS, logs)
  return record
}

export function deleteEnergyLog(id) {
  const logs = getEnergyLogs().filter(l => l.id !== id)
  save(KEYS.ENERGY_LOGS, logs)
}

// ---- Water Logs ----
export function getWaterLogs() {
  return load(KEYS.WATER_LOGS, [])
}

export function addWaterLog(entry) {
  const logs = getWaterLogs()
  const record = { ...entry, id: Date.now(), createdAt: new Date().toISOString() }
  logs.push(record)
  save(KEYS.WATER_LOGS, logs)
  return record
}

export function deleteWaterLog(id) {
  const logs = getWaterLogs().filter(l => l.id !== id)
  save(KEYS.WATER_LOGS, logs)
}

// ---- Goals ----
export function getGoals() {
  return load(KEYS.GOALS, {
    monthlyEnergy: 600,   // kWh
    monthlyWater: 3000,   // gallons
    dailyEnergy: 20,      // kWh
    dailyWater: 100,      // gallons
  })
}

export function saveGoals(goals) {
  save(KEYS.GOALS, goals)
}

// ---- Home Profile ----
export function getHomeProfile() {
  return load(KEYS.HOME_PROFILE, {
    squareFootage: '',
    heatingSource: 'electric',
    numOccupants: 2,
    homeType: 'single-family',
  })
}

export function saveHomeProfile(profile) {
  save(KEYS.HOME_PROFILE, profile)
}

// ---- Aggregate helpers ----
export function getRecentEnergyLogs(days = 30) {
  const cutoff = new Date()
  cutoff.setDate(cutoff.getDate() - days)
  return getEnergyLogs()
    .filter(l => new Date(l.date) >= cutoff)
    .sort((a, b) => new Date(a.date) - new Date(b.date))
}

export function getRecentWaterLogs(days = 30) {
  const cutoff = new Date()
  cutoff.setDate(cutoff.getDate() - days)
  return getWaterLogs()
    .filter(l => new Date(l.date) >= cutoff)
    .sort((a, b) => new Date(a.date) - new Date(b.date))
}

export function getTotalForMonth(logs, field = 'amount') {
  const now = new Date()
  const monthStart = new Date(now.getFullYear(), now.getMonth(), 1)
  return logs
    .filter(l => new Date(l.date) >= monthStart)
    .reduce((sum, l) => sum + (parseFloat(l[field]) || 0), 0)
}
