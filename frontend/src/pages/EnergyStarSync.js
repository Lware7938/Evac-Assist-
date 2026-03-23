import React, { useState } from "react";

export default function EnergyStarSync() {
  const [pmId, setPmId] = useState("");
  const [syncResult, setSyncResult] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleSync() {
    setLoading(true);
    await new Promise((r) => setTimeout(r, 1200));
    setSyncResult({
      energy_star_score: 72,
      site_eui: 87.4,
      source_eui: 112.1,
      national_median_site_eui: 83.0,
      percentile_rank: 61,
      rating_label: "Above Average",
      eligible_for_certification: false,
    });
    setLoading(false);
  }

  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">ENERGY STAR Portfolio Manager</h1>
        <p className="text-gray-500">Sync benchmarking scores and submit consumption data to EPA Portfolio Manager</p>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
          <h2 className="font-semibold text-gray-800 mb-4">Link & Sync</h2>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Portfolio Manager Property ID</label>
              <input
                value={pmId}
                onChange={(e) => setPmId(e.target.value)}
                placeholder="e.g. 12345678"
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-green-500 focus:border-transparent"
              />
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleSync}
                disabled={loading}
                className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 disabled:opacity-50"
              >
                {loading ? "Syncing..." : "⭐ Sync Score"}
              </button>
              <button className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50">
                + Create New Property
              </button>
            </div>
          </div>
          {syncResult && (
            <div className="mt-6 space-y-3">
              <div className="flex items-center gap-4">
                <div className="w-20 h-20 bg-blue-600 rounded-full flex flex-col items-center justify-center text-white">
                  <span className="text-2xl font-bold">{syncResult.energy_star_score}</span>
                  <span className="text-xs">score</span>
                </div>
                <div>
                  <p className="font-semibold text-gray-800">{syncResult.rating_label}</p>
                  <p className="text-sm text-gray-500">Percentile: {syncResult.percentile_rank}th nationally</p>
                  <p className={`text-sm font-medium mt-1 ${syncResult.eligible_for_certification ? "text-green-600" : "text-red-600"}`}>
                    {syncResult.eligible_for_certification ? "✓ Eligible for Certification" : "✗ Not eligible (need ≥75)"}
                  </p>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="p-3 bg-gray-50 rounded-lg">
                  <p className="text-xs text-gray-500">Site EUI</p>
                  <p className="font-semibold">{syncResult.site_eui} kBtu/sqft</p>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <p className="text-xs text-gray-500">National Median</p>
                  <p className="font-semibold">{syncResult.national_median_site_eui} kBtu/sqft</p>
                </div>
              </div>
            </div>
          )}
        </div>
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
            <h3 className="font-semibold text-gray-800 mb-3">Capabilities</h3>
            <ul className="space-y-2 text-sm text-gray-600">
              {[
                "Automatic score calculation and sync",
                "Create/manage Portfolio Manager properties",
                "Upload meter consumption data (electricity, gas, steam)",
                "ENERGY STAR score history tracking",
                "Benchmarking vs. national peers",
                "ENERGY STAR certification tracking",
              ].map((cap) => (
                <li key={cap} className="flex items-start gap-2">
                  <span className="text-green-500 mt-0.5">✓</span>
                  {cap}
                </li>
              ))}
            </ul>
          </div>
          <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-5">
            <h3 className="font-semibold text-yellow-800 mb-2 text-sm">API Configuration Required</h3>
            <p className="text-xs text-yellow-700">
              Configure <code className="bg-yellow-100 px-1 rounded">ENERGY_STAR_USERNAME</code> and{" "}
              <code className="bg-yellow-100 px-1 rounded">ENERGY_STAR_PASSWORD</code> in your{" "}
              <code className="bg-yellow-100 px-1 rounded">.env</code> file to enable live Portfolio Manager sync.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
