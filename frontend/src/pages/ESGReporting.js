import React, { useState } from "react";

const GRI_DISCLOSURES = [
  { id: "302-1", title: "Energy consumption within the org", status: "reported", section: "Section 3" },
  { id: "302-3", title: "Energy intensity", status: "reported", section: "Section 3" },
  { id: "302-4", title: "Reduction of energy consumption", status: "partial", section: "Section 3" },
  { id: "305-1", title: "Direct (Scope 1) GHG emissions", status: "reported", section: "Section 4" },
  { id: "305-2", title: "Energy indirect (Scope 2) GHG emissions", status: "reported", section: "Section 4" },
  { id: "305-4", title: "GHG emissions intensity", status: "reported", section: "Section 4" },
  { id: "305-5", title: "Reduction of GHG emissions", status: "partial", section: "Section 4" },
];

const SASB_METRICS = [
  { code: "RE-410a.2", label: "Total energy consumed / % renewable", value: "12,345 GJ | 0% renewable" },
  { code: "RE-410a.4", label: "% portfolio ENERGY STAR certified", value: "0% (score: 72, threshold 75)" },
  { code: "RE-130a.1", label: "Scope 1 & 2 GHG emissions", value: "42.3 mtCO2e | 100.0 mtCO2e" },
  { code: "RE-410a.1", label: "Energy coverage as % floor area", value: "100%" },
];

export default function ESGReporting() {
  const [activeTab, setActiveTab] = useState("summary");

  return (
    <div className="p-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">ESG Reporting</h1>
          <p className="text-gray-500">GRI Standards 2021 | SASB Real Estate | GHG Protocol</p>
        </div>
        <div className="flex gap-3">
          <button className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700">
            📄 Generate PDF Report
          </button>
          <button className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50">
            📊 Generate DOCX
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-gray-100 p-1 rounded-lg w-fit">
        {["summary", "gri", "sasb", "narrative"].map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              activeTab === tab ? "bg-white text-gray-900 shadow-sm" : "text-gray-500 hover:text-gray-700"
            }`}
          >
            {tab === "summary" ? "Summary" : tab === "gri" ? "GRI Index" : tab === "sasb" ? "SASB Metrics" : "AI Narrative"}
          </button>
        ))}
      </div>

      {activeTab === "summary" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { label: "Scope 1 Emissions", value: "42.3", unit: "mtCO2e", color: "red", gri: "GRI 305-1" },
              { label: "Scope 2 (Location)", value: "100.0", unit: "mtCO2e", color: "orange", gri: "GRI 305-2" },
              { label: "Total Energy", value: "12,345", unit: "GJ", color: "blue", gri: "GRI 302-1" },
              { label: "Carbon Intensity", value: "4.8", unit: "kgCO2e/sqft", color: "green", gri: "GRI 305-4" },
            ].map(({ label, value, unit, color, gri }) => (
              <div key={label} className="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
                <p className="text-xs text-gray-400">{gri}</p>
                <p className="text-xs text-gray-500 font-medium mt-0.5">{label}</p>
                <p className={`text-2xl font-bold text-${color}-600 mt-1`}>{value}</p>
                <p className="text-xs text-gray-400">{unit}</p>
              </div>
            ))}
          </div>
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
            <h2 className="font-semibold text-gray-800 mb-4">Reporting Framework Coverage</h2>
            <div className="grid grid-cols-3 gap-4">
              {[
                { name: "GRI Standards 2021", coverage: 78, color: "green" },
                { name: "SASB Real Estate", coverage: 65, color: "blue" },
                { name: "GHG Protocol", coverage: 90, color: "purple" },
              ].map(({ name, coverage, color }) => (
                <div key={name} className="text-center p-4 bg-gray-50 rounded-lg">
                  <p className="text-sm font-medium text-gray-700 mb-2">{name}</p>
                  <div className="relative w-16 h-16 mx-auto">
                    <svg viewBox="0 0 36 36" className="w-full h-full">
                      <path d="M18 2 a16 16 0 0 1 0 32 a16 16 0 0 1 0-32" fill="none" stroke="#e5e7eb" strokeWidth="4" />
                      <path d="M18 2 a16 16 0 0 1 0 32 a16 16 0 0 1 0-32" fill="none" stroke={color === "green" ? "#22c55e" : color === "blue" ? "#3b82f6" : "#a855f7"} strokeWidth="4"
                        strokeDasharray={`${coverage} 100`} strokeLinecap="round" transform="rotate(-90 18 18)" />
                    </svg>
                    <span className="absolute inset-0 flex items-center justify-center text-sm font-bold">{coverage}%</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === "gri" && (
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden">
          <div className="px-6 py-4 bg-gray-50 border-b border-gray-100">
            <h2 className="font-semibold text-gray-800">GRI Content Index — GRI Standards 2021</h2>
            <p className="text-xs text-gray-500 mt-1">In accordance with GRI Standards — aligned with GRI Service Center</p>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-gray-500 uppercase tracking-wide border-b border-gray-100">
                <th className="px-6 py-3">Disclosure</th>
                <th className="px-6 py-3">Title</th>
                <th className="px-6 py-3">Status</th>
                <th className="px-6 py-3">Section</th>
              </tr>
            </thead>
            <tbody>
              {GRI_DISCLOSURES.map((d) => (
                <tr key={d.id} className="border-b border-gray-50 hover:bg-gray-50">
                  <td className="px-6 py-3 font-mono font-medium text-gray-800">{d.id}</td>
                  <td className="px-6 py-3 text-gray-700">{d.title}</td>
                  <td className="px-6 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      d.status === "reported" ? "bg-green-50 text-green-700" : "bg-yellow-50 text-yellow-700"
                    }`}>
                      {d.status}
                    </span>
                  </td>
                  <td className="px-6 py-3 text-gray-500">{d.section}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === "sasb" && (
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden">
          <div className="px-6 py-4 bg-gray-50 border-b border-gray-100">
            <h2 className="font-semibold text-gray-800">SASB Real Estate Sector Metrics</h2>
            <p className="text-xs text-gray-500 mt-1">SASB Real Estate Standard (2018) — RE-410 Environmental footprint</p>
          </div>
          <div className="p-6 space-y-3">
            {SASB_METRICS.map((m) => (
              <div key={m.code} className="flex items-start justify-between p-4 bg-gray-50 rounded-lg">
                <div>
                  <span className="font-mono text-xs font-bold text-gray-500">{m.code}</span>
                  <p className="text-sm text-gray-700 mt-0.5">{m.label}</p>
                </div>
                <p className="text-sm font-semibold text-gray-800 text-right ml-4">{m.value}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === "narrative" && (
        <div className="max-w-3xl space-y-4">
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
            <div className="flex items-center gap-2 mb-4">
              <span className="text-green-500">🤖</span>
              <h2 className="font-semibold text-gray-800">AI-Generated Environmental Narrative</h2>
              <span className="px-2 py-0.5 bg-purple-50 text-purple-700 rounded text-xs">Claude AI</span>
            </div>
            <div className="prose prose-sm text-gray-700 leading-relaxed">
              <p className="mb-3">
                During 2024, our 100,000 square foot Class A office building at 123 Main Street, Baltimore, Maryland
                consumed 12,345 GJ of total energy, representing a 8.2% reduction from the prior year. This improvement
                reflects the successful implementation of LED lighting retrofits completed in Q2 2024.
              </p>
              <p className="mb-3">
                Scope 1 direct emissions from natural gas combustion and emergency diesel generation totaled 42.3 metric
                tons CO2 equivalent, calculated in accordance with the GHG Protocol Corporate Standard using EPA GHG
                Emission Factors Hub 2023. Scope 2 indirect emissions from purchased electricity amounted to 100.0 metric
                tons CO2 equivalent (location-based), calculated using the EPA eGRID 2022 RFCE subregional emission
                factor of 600.1 lb CO2e/MWh.
              </p>
              <p>
                Our combined Scope 1 and Scope 2 carbon intensity of 4.8 kg CO2e per square foot positions us
                above the peer group median, and we have committed to achieving carbon neutrality by 2030 through
                a phased ECM implementation program and procurement of renewable energy certificates. Our current
                ENERGY STAR score of 72 reflects above-average energy performance, and we are pursuing certification
                through a planned HVAC upgrade scheduled for 2025.
              </p>
            </div>
            <div className="mt-4 p-3 bg-gray-50 rounded-lg flex items-center justify-between text-xs text-gray-500">
              <span>Generated: Claude claude-sonnet-4-6 | Aligned with GRI Standards 2021</span>
              <button className="text-green-600 hover:underline">Regenerate</button>
            </div>
          </div>
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
            <h2 className="font-semibold text-gray-800 mb-3">Targets & Commitments</h2>
            <div className="space-y-3 text-sm">
              {[
                { target: "Carbon Neutral Operations", date: "2030", progress: 18, unit: "% complete" },
                { target: "ENERGY STAR Certification", date: "2025", progress: 96, unit: "% of target score" },
                { target: "BEPS Compliance", date: "2027", progress: 42, unit: "% gap closed" },
                { target: "100% Renewable Electricity", date: "2027", progress: 0, unit: "% renewable" },
              ].map(({ target, date, progress, unit }) => (
                <div key={target}>
                  <div className="flex justify-between mb-1">
                    <span className="font-medium text-gray-700">{target}</span>
                    <span className="text-gray-500">Target: {date} | {progress}% {unit}</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-2">
                    <div className="h-2 rounded-full bg-green-500" style={{ width: `${progress}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
