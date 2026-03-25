import React from "react";
import { RadialBarChart, RadialBar, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from "recharts";

const RISK_COLOR = (score) => {
  if (score <= 25) return "#22c55e";  // green
  if (score <= 50) return "#eab308";  // yellow
  if (score <= 75) return "#f97316";  // orange
  return "#ef4444";                   // red
};

function RiskGauge({ score, label }) {
  const color = RISK_COLOR(score);
  const data = [{ name: "risk", value: score, fill: color }];
  return (
    <div className="flex flex-col items-center">
      <div className="relative w-40 h-40">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart cx="50%" cy="50%" innerRadius="60%" outerRadius="90%"
            startAngle={225} endAngle={-45} data={data}>
            <RadialBar dataKey="value" cornerRadius={8} background={{ fill: "#e5e7eb" }} />
          </RadialBarChart>
        </ResponsiveContainer>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-3xl font-bold" style={{ color }}>{score}</span>
          <span className="text-xs text-gray-500 uppercase tracking-wide">{label}</span>
        </div>
      </div>
    </div>
  );
}

function MetricCard({ title, value, unit, change, color = "green", icon }) {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-500 font-medium">{title}</p>
          <p className="text-2xl font-bold text-gray-800 mt-1">
            {value} <span className="text-sm font-normal text-gray-500">{unit}</span>
          </p>
          {change && (
            <p className={`text-sm mt-1 ${change > 0 ? "text-red-500" : "text-green-500"}`}>
              {change > 0 ? "▲" : "▼"} {Math.abs(change)}% vs prior year
            </p>
          )}
        </div>
        <span className="text-2xl">{icon}</span>
      </div>
    </div>
  );
}

function FreshnessTag({ category }) {
  const styles = {
    live: "bg-green-100 text-green-800 border-green-200",
    cached: "bg-yellow-100 text-yellow-800 border-yellow-200",
    est: "bg-gray-100 text-gray-600 border-gray-200",
  };
  const labels = { live: "LIVE", cached: "CACHED", est: "EST" };
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-bold border ${styles[category] || styles.est}`}>
      {labels[category] || "EST"}
    </span>
  );
}

// Sample data — in production this comes from the API
const SAMPLE_ECM_DATA = [
  { name: "LED Retrofit", savings: 42000, payback: 2.3 },
  { name: "VFD on Fans", savings: 28000, payback: 4.1 },
  { name: "BAS Upgrade", savings: 19000, payback: 5.8 },
  { name: "Air Sealing", savings: 12000, payback: 3.2 },
  { name: "Solar PV", savings: 55000, payback: 8.4 },
];

export default function Dashboard() {
  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Building Portfolio Overview</h1>
        <p className="text-gray-500 mt-1">
          EcoGuard Energy Management Platform — Real-time ESG & BEPS Compliance Dashboard
        </p>
      </div>

      {/* Data Freshness Banner */}
      <div className="mb-6 flex items-center gap-4 bg-white rounded-lg border border-gray-100 shadow-sm px-5 py-3">
        <span className="text-sm font-medium text-gray-600">Data Freshness:</span>
        <div className="flex items-center gap-2">
          <FreshnessTag category="live" /> <span className="text-xs text-gray-500">Electricity (BACnet Live)</span>
        </div>
        <div className="flex items-center gap-2">
          <FreshnessTag category="cached" /> <span className="text-xs text-gray-500">Gas (Green Button, 2h ago)</span>
        </div>
        <div className="flex items-center gap-2">
          <FreshnessTag category="est" /> <span className="text-xs text-gray-500">Steam (monthly estimate)</span>
        </div>
        <div className="ml-auto">
          <span className="text-xs text-gray-400">Confidence: </span>
          <span className="text-xs font-bold text-green-600">94.2%</span>
          <span className="text-xs text-gray-400 ml-1">| Quality Score: 88/100</span>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <MetricCard title="Site EUI" value="87.4" unit="kBtu/sqft/yr" change={-8.2} icon="⚡" />
        <MetricCard title="ENERGY STAR" value="72" unit="/ 100" icon="⭐" />
        <MetricCard title="Scope 1+2 Emissions" value="142.3" unit="mtCO2e" change={-12.1} icon="🌱" />
        <MetricCard title="Annual Energy Cost" value="$218,400" unit="" change={5.3} icon="💰" />
      </div>

      {/* Risk Gauge + BEPS Compliance */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h2 className="text-base font-semibold text-gray-800 mb-4">Composite Risk Score</h2>
          <div className="flex gap-6 justify-around">
            <div className="text-center">
              <RiskGauge score={48} label="Overall" />
              <p className="text-sm font-medium text-yellow-600 mt-1">Medium Risk</p>
            </div>
          </div>
          <div className="mt-4 space-y-2">
            {[
              { label: "BEPS Compliance", score: 62, weight: "25%" },
              { label: "Energy Intensity", score: 45, weight: "25%" },
              { label: "Carbon Intensity", score: 38, weight: "20%" },
              { label: "Grid Resilience", score: 55, weight: "10%" },
            ].map(({ label, score, weight }) => (
              <div key={label} className="flex items-center gap-3">
                <span className="text-xs text-gray-500 w-32">{label}</span>
                <div className="flex-1 bg-gray-100 rounded-full h-2">
                  <div className="h-2 rounded-full transition-all"
                    style={{ width: `${score}%`, backgroundColor: RISK_COLOR(score) }} />
                </div>
                <span className="text-xs font-medium text-gray-700 w-6">{score}</span>
                <span className="text-xs text-gray-400 w-8">{weight}</span>
              </div>
            ))}
          </div>
          <p className="text-xs text-gray-400 mt-3">
            Methodology: EcoGuard v1.0 — UMBC/bwtech Research Partnership
          </p>
        </div>

        {/* BEPS Compliance */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h2 className="text-base font-semibold text-gray-800 mb-4">BEPS Compliance Status</h2>
          <div className="flex items-center justify-between mb-4">
            <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-red-50 text-red-700">
              ✗ Non-Compliant
            </span>
            <span className="text-xs text-gray-500">Target: 2027</span>
          </div>
          <div className="space-y-3">
            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-600">Actual EUI</span>
                <span className="font-semibold text-red-600">87.4 kBtu/sqft</span>
              </div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-600">BEPS Target EUI</span>
                <span className="font-semibold text-green-600">68.0 kBtu/sqft</span>
              </div>
              <div className="flex justify-between text-sm font-medium">
                <span className="text-gray-700">Gap</span>
                <span className="text-orange-600">19.4 kBtu/sqft (28.5% reduction needed)</span>
              </div>
            </div>
            <div className="bg-gray-100 rounded-full h-3 mt-2">
              <div className="h-3 rounded-full bg-gradient-to-r from-orange-400 to-red-500"
                style={{ width: "78%" }} />
            </div>
            <p className="text-xs text-gray-500">
              Estimated remediation cost: <strong>$124,000</strong>
            </p>
          </div>
          <div className="mt-4 p-3 bg-blue-50 rounded-lg">
            <p className="text-xs text-blue-700 font-medium">Recommended Action</p>
            <p className="text-xs text-blue-600 mt-1">
              Implement Top 3 ECMs (LED + VFD + BAS) to close 22.1 kBtu/sqft gap.
              Total investment: $186K | Payback: 4.2 years
            </p>
          </div>
        </div>

        {/* Scope 1+2 Breakdown */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h2 className="text-base font-semibold text-gray-800 mb-4">GHG Emissions (GHG Protocol)</h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between items-center py-2 border-b border-gray-50">
              <span className="text-gray-600">Scope 1 — Natural Gas</span>
              <span className="font-semibold">38.2 mtCO2e</span>
            </div>
            <div className="flex justify-between items-center py-2 border-b border-gray-50">
              <span className="text-gray-600">Scope 1 — Diesel Gen.</span>
              <span className="font-semibold">4.1 mtCO2e</span>
            </div>
            <div className="flex justify-between items-center py-2 border-b border-gray-50">
              <span className="text-gray-600">Scope 2 — Location (RFCE)</span>
              <span className="font-semibold">100.0 mtCO2e</span>
            </div>
            <div className="flex justify-between items-center py-2 border-b border-gray-50">
              <span className="text-gray-600">Scope 2 — Market</span>
              <span className="font-semibold">92.4 mtCO2e</span>
            </div>
            <div className="flex justify-between items-center py-2 font-medium text-gray-800">
              <span>Total (Location-based)</span>
              <span className="text-green-700">142.3 mtCO2e</span>
            </div>
          </div>
          <p className="text-xs text-gray-400 mt-3">
            eGRID 2022 RFCE: 600.1 lb CO2e/MWh | GRI 305-1, 305-2
          </p>
        </div>
      </div>

      {/* Grant Tracker Summary */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-8">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold text-gray-800">Funding & Grant Tracker</h2>
          <a href="/grants" className="text-sm text-green-600 hover:underline">View All →</a>
        </div>
        <div className="grid grid-cols-3 gap-4">
          <div className="p-4 bg-blue-50 rounded-lg border border-blue-100">
            <div className="flex items-center gap-2 mb-2">
              <span>🏛️</span>
              <h3 className="font-medium text-blue-800 text-sm">MEA C&I FY27</h3>
              <span className="px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full text-xs font-medium">Upcoming</span>
            </div>
            <p className="text-xs text-blue-600 mb-2">
              Downstream grant for BEPS pilot buildings. 25% match up to $75K.
            </p>
            <div className="flex justify-between text-xs">
              <span className="text-blue-500">Window: Oct 2026 – Mar 2027</span>
              <span className="font-bold text-blue-800">$75K max</span>
            </div>
          </div>
          <div className="p-4 bg-green-50 rounded-lg border border-green-100">
            <div className="flex items-center gap-2 mb-2">
              <span>🔧</span>
              <h3 className="font-medium text-green-800 text-sm">MCGB TA Program</h3>
              <span className="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs font-medium">Open</span>
            </div>
            <p className="text-xs text-green-600 mb-2">
              Free technical assistance for BEPS compliance planning. Apply now.
            </p>
            <div className="flex justify-between text-xs">
              <span className="text-green-500">Deadline: Dec 31, 2026</span>
              <span className="font-bold text-green-800">$50K value</span>
            </div>
          </div>
          <div className="p-4 bg-orange-50 rounded-lg border border-orange-100">
            <div className="flex items-center gap-2 mb-2">
              <span>🛡️</span>
              <h3 className="font-medium text-orange-800 text-sm">FEMA STORM Act RLF</h3>
              <span className="px-2 py-0.5 bg-orange-100 text-orange-700 rounded-full text-xs font-medium">Open</span>
            </div>
            <p className="text-xs text-orange-600 mb-2">
              Low-interest loan for resilience upgrades. 2% APR, 20-year term.
            </p>
            <div className="flex justify-between text-xs">
              <span className="text-orange-500">Through Sep 2028</span>
              <span className="font-bold text-orange-800">$500K max</span>
            </div>
          </div>
        </div>
        <div className="mt-3 p-3 bg-yellow-50 rounded-lg">
          <p className="text-xs text-yellow-700 font-medium">Near-Term Action Required</p>
          <p className="text-xs text-yellow-600 mt-1">
            Submit MCGB TA Program application to secure free technical assistance worth up to $50K.
            This accelerates BEPS compliance and strengthens the MEA C&I FY27 grant application.
          </p>
        </div>
      </div>

      {/* ECM Summary Table */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold text-gray-800">Top ECM Recommendations</h2>
          <a href="/ecm" className="text-sm text-green-600 hover:underline">View All →</a>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-gray-500 uppercase tracking-wide border-b border-gray-100">
              <th className="pb-2">#</th>
              <th className="pb-2">ECM</th>
              <th className="pb-2 text-right">Annual Savings</th>
              <th className="pb-2 text-right">Payback (yrs)</th>
              <th className="pb-2 text-right">Status</th>
            </tr>
          </thead>
          <tbody>
            {SAMPLE_ECM_DATA.map((ecm, i) => (
              <tr key={ecm.name} className="border-b border-gray-50 hover:bg-gray-50">
                <td className="py-3 text-gray-400 font-mono">{i + 1}</td>
                <td className="py-3 font-medium text-gray-800">{ecm.name}</td>
                <td className="py-3 text-right text-green-700 font-semibold">
                  ${ecm.savings.toLocaleString()}
                </td>
                <td className="py-3 text-right text-gray-600">{ecm.payback}</td>
                <td className="py-3 text-right">
                  <span className="px-2 py-0.5 bg-blue-50 text-blue-700 rounded-full text-xs">
                    Recommended
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mt-3 pt-3 border-t border-gray-100 flex justify-between text-sm">
          <span className="text-gray-500">Total potential annual savings:</span>
          <span className="font-bold text-green-700">
            ${SAMPLE_ECM_DATA.reduce((s, e) => s + e.savings, 0).toLocaleString()} / year
          </span>
        </div>
      </div>
    </div>
  );
}
