import React from "react";
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer } from "recharts";

const RADAR_DATA = [
  { subject: "Energy Intensity", score: 100 - 45, fullMark: 100 },
  { subject: "BEPS Compliance", score: 100 - 62, fullMark: 100 },
  { subject: "Carbon Intensity", score: 100 - 38, fullMark: 100 },
  { subject: "Energy Trend", score: 100 - 40, fullMark: 100 },
  { subject: "Cost Exposure", score: 100 - 52, fullMark: 100 },
  { subject: "Resilience", score: 100 - 55, fullMark: 100 },
];

export default function RiskScoring() {
  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Composite Risk Scoring</h1>
        <p className="text-gray-500">EcoGuard Risk Scoring Methodology v1.0 — UMBC/bwtech Research Partnership</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Score Card */}
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="font-semibold text-gray-800">Risk Score Breakdown</h2>
            <span className="px-3 py-1 bg-yellow-50 text-yellow-700 rounded-full text-sm font-semibold">
              Medium Risk
            </span>
          </div>
          <div className="flex justify-center mb-6">
            <div className="relative w-40 h-40">
              <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
                <circle cx="50" cy="50" r="40" fill="none" stroke="#e5e7eb" strokeWidth="12" />
                <circle cx="50" cy="50" r="40" fill="none" stroke="#eab308" strokeWidth="12"
                  strokeDasharray={`${48 * 2.513} ${100 * 2.513 - 48 * 2.513}`} strokeLinecap="round" />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-4xl font-bold text-gray-800">48</span>
                <span className="text-xs text-gray-500">/ 100</span>
              </div>
            </div>
          </div>
          <div className="space-y-3">
            {[
              { label: "Energy Intensity vs. Benchmark", score: 45, weight: 0.25 },
              { label: "BEPS Compliance Gap", score: 62, weight: 0.25 },
              { label: "Carbon Intensity", score: 38, weight: 0.20 },
              { label: "Energy Cost Exposure", score: 52, weight: 0.10 },
              { label: "Grid Resilience", score: 55, weight: 0.10 },
              { label: "12-Month EUI Trend", score: 40, weight: 0.10 },
            ].map(({ label, score, weight }) => (
              <div key={label}>
                <div className="flex justify-between text-xs text-gray-600 mb-1">
                  <span>{label}</span>
                  <span className="font-medium">
                    {score}/100 <span className="text-gray-400">× {(weight * 100).toFixed(0)}%</span>
                  </span>
                </div>
                <div className="w-full bg-gray-100 rounded-full h-1.5">
                  <div className="h-1.5 rounded-full transition-all"
                    style={{
                      width: `${score}%`,
                      backgroundColor: score <= 25 ? "#22c55e" : score <= 50 ? "#eab308" : score <= 75 ? "#f97316" : "#ef4444"
                    }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Radar Chart */}
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
          <h2 className="font-semibold text-gray-800 mb-4">Risk Profile (Inverted: higher = better)</h2>
          <ResponsiveContainer width="100%" height={280}>
            <RadarChart data={RADAR_DATA}>
              <PolarGrid />
              <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
              <Radar name="Score" dataKey="score" stroke="#22c55e" fill="#22c55e" fillOpacity={0.3} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* Methodology */}
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6 lg:col-span-2">
          <h2 className="font-semibold text-gray-800 mb-4">Scoring Methodology</h2>
          <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
            {[
              { name: "Energy Intensity", weight: "25%", desc: "EUI ratio vs. CBECS median for building type. Normalized 0–100.", source: "CBECS 2018, ASHRAE 211" },
              { name: "BEPS Compliance", weight: "25%", desc: "Distance from jurisdiction BEPS target EUI as % of target.", source: "Local BEPS ordinances" },
              { name: "Carbon Intensity", weight: "20%", desc: "kg CO2e/sqft vs. peer group median for building type.", source: "EPA eGRID 2022, GHG Protocol" },
              { name: "Energy Trend", weight: "10%", desc: "12-month EUI direction of change (% YoY).", source: "12-mo rolling interval data" },
              { name: "Cost Exposure", weight: "10%", desc: "Annual energy cost as % of typical operating budget ($20/sqft).", source: "BOMA 2023 Cost Report" },
              { name: "Grid Resilience", weight: "10%", desc: "Vulnerability to grid outages. Reduced by backup gen. and storage.", source: "NERC reliability data" },
            ].map(({ name, weight, desc, source }) => (
              <div key={name} className="p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-1">
                  <p className="font-medium text-gray-800 text-sm">{name}</p>
                  <span className="text-xs font-bold text-green-600">{weight}</span>
                </div>
                <p className="text-xs text-gray-600">{desc}</p>
                <p className="text-xs text-gray-400 mt-1">Source: {source}</p>
              </div>
            ))}
          </div>
          <div className="mt-4 p-3 bg-blue-50 rounded-lg text-xs text-blue-700">
            <strong>Validation Status:</strong> Methodology submitted for peer review through UMBC/bwtech Research Partnership.
            Target publication: Journal of Sustainable Buildings and Cities, 2025.
            Peer-review DOI will be added upon acceptance. This transforms the score from a proprietary
            algorithm into a citable industry standard.
          </div>
        </div>
      </div>
    </div>
  );
}
