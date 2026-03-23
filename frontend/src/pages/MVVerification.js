import React, { useState } from "react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceLine } from "recharts";

const MV_DATA = [
  { month: "Jan 23", baseline: 82000, actual: 82000 },
  { month: "Feb 23", baseline: 78000, actual: 78000 },
  { month: "Mar 23", baseline: 71000, actual: 71000 },
  { month: "Apr 23", baseline: 65000, actual: 65000 },
  { month: "May 23", baseline: 68000, actual: 68000 },
  { month: "Jun 23", baseline: 75000, actual: 75000 },
  { month: "Jul 23", baseline: 85000, actual: 85000 },
  { month: "Aug 23", baseline: 88000, actual: 88000 },
  // Post-implementation (LED retrofit complete Q4 2023)
  { month: "Sep 23", baseline: 80000, actual: 72000 },
  { month: "Oct 23", baseline: 72000, actual: 62000 },
  { month: "Nov 23", baseline: 76000, actual: 65000 },
  { month: "Dec 23", baseline: 82000, actual: 69000 },
  { month: "Jan 24", baseline: 82000, actual: 67000 },
  { month: "Feb 24", baseline: 78000, actual: 64000 },
  { month: "Mar 24", baseline: 71000, actual: 59000 },
  { month: "Apr 24", baseline: 65000, actual: 54000 },
];

const IPMVP_OPTIONS = {
  A: { name: "Option A: Key Parameter Measurement", best: "Lighting retrofits", uncertainty: "5–15%" },
  B: { name: "Option B: All Parameter Measurement", best: "HVAC, VFDs", uncertainty: "3–10%" },
  C: { name: "Option C: Whole Facility", best: "Multiple ECMs", uncertainty: "3–20%" },
  D: { name: "Option D: Calibrated Simulation", best: "New construction", uncertainty: "3–15%" },
};

export default function MVVerification() {
  const [selectedOption, setSelectedOption] = useState("B");

  const postImpl = MV_DATA.slice(8);
  const totalBaseline = postImpl.reduce((s, d) => s + d.baseline, 0);
  const totalActual = postImpl.reduce((s, d) => s + d.actual, 0);
  const totalSaved = totalBaseline - totalActual;
  const savedPct = totalSaved / totalBaseline * 100;
  const savedCost = totalSaved * 0.12;

  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Measurement & Verification</h1>
        <p className="text-gray-500">IPMVP-aligned post-implementation savings verification | Unlocks utility rebates & performance contracts</p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        {[
          { label: "Verified Savings", value: `${(totalSaved / 1000).toFixed(0)}K kWh`, sub: "Post-implementation period", color: "green" },
          { label: "Savings vs. Baseline", value: `${savedPct.toFixed(1)}%`, sub: "IPMVP Option B", color: "blue" },
          { label: "Verified Cost Savings", value: `$${savedCost.toLocaleString(undefined, { maximumFractionDigits: 0 })}`, sub: "@ $0.12/kWh", color: "purple" },
          { label: "Rebate Status", value: "Qualified", sub: "EmPOWER Maryland", color: "yellow" },
        ].map(({ label, value, sub, color }) => (
          <div key={label} className="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
            <p className="text-xs text-gray-500">{label}</p>
            <p className={`text-xl font-bold text-${color}-600 mt-1`}>{value}</p>
            <p className="text-xs text-gray-400 mt-0.5">{sub}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Chart */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-gray-100 shadow-sm p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-800">Baseline vs. Actual Energy (kWh/month)</h2>
            <div className="flex items-center gap-2 text-xs">
              <span className="w-3 h-0.5 bg-gray-400 inline-block" /> <span className="text-gray-500">Baseline</span>
              <span className="w-3 h-0.5 bg-green-500 inline-block ml-2" /> <span className="text-gray-500">Actual (post-ECM)</span>
            </div>
          </div>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={MV_DATA}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="month" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `${(v / 1000).toFixed(0)}K`} />
              <Tooltip formatter={(v, n) => [`${v.toLocaleString()} kWh`, n]} />
              <ReferenceLine x="Sep 23" stroke="#ef4444" strokeDasharray="4 4" label={{ value: "ECM Installed", fontSize: 10, fill: "#ef4444" }} />
              <Line type="monotone" dataKey="baseline" stroke="#9ca3af" strokeDasharray="5 5" dot={false} name="Adjusted Baseline" strokeWidth={2} />
              <Line type="monotone" dataKey="actual" stroke="#22c55e" dot={false} name="Actual Consumption" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
          <div className="mt-3 pt-3 border-t border-gray-100 text-xs text-gray-500">
            Adjusted baseline accounts for weather normalization (HDD/CDD regression, R² = 0.94). IPMVP Option B.
          </div>
        </div>

        {/* IPMVP Option Selector */}
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
            <h3 className="font-semibold text-gray-800 mb-3 text-sm">IPMVP Option</h3>
            <div className="space-y-2">
              {Object.entries(IPMVP_OPTIONS).map(([key, opt]) => (
                <button
                  key={key}
                  onClick={() => setSelectedOption(key)}
                  className={`w-full text-left p-3 rounded-lg border text-sm transition-colors ${
                    selectedOption === key
                      ? "border-green-400 bg-green-50"
                      : "border-gray-200 hover:border-gray-300"
                  }`}
                >
                  <p className="font-medium text-gray-800">Option {key}</p>
                  <p className="text-xs text-gray-500 mt-0.5">{opt.best}</p>
                  <p className="text-xs text-gray-400">Uncertainty: {opt.uncertainty}</p>
                </button>
              ))}
            </div>
          </div>
          <div className="bg-green-50 rounded-xl p-5">
            <h3 className="font-semibold text-green-800 mb-2 text-sm">Rebate Qualification</h3>
            <div className="space-y-1.5 text-xs text-green-700">
              <div className="flex justify-between">
                <span>EmPOWER Maryland</span>
                <span className="font-bold">✓ Qualified</span>
              </div>
              <div className="flex justify-between">
                <span>BGE Smart Energy Savers</span>
                <span className="font-bold">✓ Qualified</span>
              </div>
              <div className="flex justify-between">
                <span>IRA Section 48C</span>
                <span className="font-bold text-yellow-600">Review Needed</span>
              </div>
            </div>
            <div className="mt-3 pt-3 border-t border-green-200">
              <div className="flex justify-between text-xs font-bold text-green-800">
                <span>Est. Rebate Value</span>
                <span>$38,250</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
