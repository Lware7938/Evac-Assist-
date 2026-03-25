import React, { useState } from "react";

const COMPLEXITY_COLORS = {
  low: "bg-green-100 text-green-700",
  medium: "bg-yellow-100 text-yellow-700",
  high: "bg-red-100 text-red-700",
};

const CATEGORY_ICONS = {
  lighting: "💡",
  hvac: "❄️",
  building_envelope: "🏗️",
  controls_automation: "🤖",
  renewable_energy: "☀️",
  plug_loads: "🔌",
};

const SAMPLE_ECMS = [
  {
    id: "1", priority: 1, category: "renewable_energy", title: "Rooftop Solar PV System",
    description: "Install 150kW grid-tied rooftop PV system. 30% ITC + Maryland SREC revenue.",
    install_cost_usd: 420000, annual_savings_usd: 55000, simple_payback_years: 5.1,
    npv_usd: 340000, irr_pct: 19.2, complexity: "high",
    rebate_potential_usd: 126000, ira_eligible: true, beps_contribution_pct: 18.4,
    co2e_savings_mtco2: 32.1, status: "recommended",
  },
  {
    id: "2", priority: 2, category: "lighting", title: "LED Retrofit — Interior General Areas",
    description: "Replace T8 fluorescent fixtures with LED. 45% wattage reduction across 85,000 sqft.",
    install_cost_usd: 127500, annual_savings_usd: 42000, simple_payback_years: 2.3,
    npv_usd: 290000, irr_pct: 43.1, complexity: "low",
    rebate_potential_usd: 38250, ira_eligible: true, beps_contribution_pct: 14.1,
    co2e_savings_mtco2: 18.7, status: "accepted",
  },
  {
    id: "3", priority: 3, category: "hvac", title: "Variable Frequency Drives on HVAC Fans",
    description: "Install VFDs on 6 AHU supply/return fans. Affinity law: 50% speed = 87.5% power reduction.",
    install_cost_usd: 68000, annual_savings_usd: 28000, simple_payback_years: 2.7,
    npv_usd: 218000, irr_pct: 37.8, complexity: "medium",
    rebate_potential_usd: 20400, ira_eligible: true, beps_contribution_pct: 9.4,
    co2e_savings_mtco2: 12.4, status: "recommended",
  },
  {
    id: "4", priority: 4, category: "controls_automation", title: "Building Automation System Upgrade",
    description: "Replace pneumatic controls with modern DDC BAS. Demand-controlled ventilation + fault detection.",
    install_cost_usd: 200000, annual_savings_usd: 19000, simple_payback_years: 10.5,
    npv_usd: 62000, irr_pct: 8.4, complexity: "high",
    rebate_potential_usd: 30000, ira_eligible: false, beps_contribution_pct: 6.4,
    co2e_savings_mtco2: 8.4, status: "recommended",
  },
  {
    id: "5", priority: 5, category: "building_envelope", title: "Air Sealing & Weatherization",
    description: "Seal building envelope: penetrations, joints, window perimeters, loading dock doors.",
    install_cost_usd: 42500, annual_savings_usd: 12000, simple_payback_years: 3.2,
    npv_usd: 98000, irr_pct: 28.9, complexity: "low",
    rebate_potential_usd: 12750, ira_eligible: true, beps_contribution_pct: 4.0,
    co2e_savings_mtco2: 4.2, status: "recommended",
  },
];

function StatusBadge({ status }) {
  const styles = {
    recommended: "bg-blue-50 text-blue-700",
    accepted: "bg-green-50 text-green-700",
    in_progress: "bg-yellow-50 text-yellow-700",
    implemented: "bg-gray-50 text-gray-600",
    declined: "bg-red-50 text-red-600",
  };
  const labels = {
    recommended: "Recommended", accepted: "Accepted",
    in_progress: "In Progress", implemented: "Implemented", declined: "Declined",
  };
  return (
    <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${styles[status] || styles.recommended}`}>
      {labels[status] || status}
    </span>
  );
}

export default function ECMRecommendations() {
  const [selected, setSelected] = useState(null);
  const [filterComplexity, setFilterComplexity] = useState("all");

  const filtered = SAMPLE_ECMS.filter(
    (e) => filterComplexity === "all" || e.complexity === filterComplexity
  );

  const totalSavings = SAMPLE_ECMS.reduce((s, e) => s + e.annual_savings_usd, 0);
  const totalNPV = SAMPLE_ECMS.reduce((s, e) => s + e.npv_usd, 0);
  const totalRebates = SAMPLE_ECMS.reduce((s, e) => s + e.rebate_potential_usd, 0);
  const totalCO2e = SAMPLE_ECMS.reduce((s, e) => s + e.co2e_savings_mtco2, 0);

  return (
    <div className="p-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">ECM Recommendation Engine</h1>
          <p className="text-gray-500">Prioritized Energy Conservation Measures — ROI, Payback & Rebate Analysis</p>
        </div>
        <button className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700">
          ⚡ Generate New ECMs
        </button>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        {[
          { label: "Total Annual Savings", value: `$${(totalSavings / 1000).toFixed(0)}K`, icon: "💵" },
          { label: "Total Portfolio NPV", value: `$${(totalNPV / 1000).toFixed(0)}K`, icon: "📈" },
          { label: "Rebate Potential", value: `$${(totalRebates / 1000).toFixed(0)}K`, icon: "🏷️" },
          { label: "CO2e Savings", value: `${totalCO2e.toFixed(0)} mtCO2e/yr`, icon: "🌱" },
        ].map(({ label, value, icon }) => (
          <div key={label} className="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
            <div className="flex items-center gap-2 mb-1">
              <span>{icon}</span>
              <p className="text-xs text-gray-500">{label}</p>
            </div>
            <p className="text-xl font-bold text-gray-800">{value}</p>
          </div>
        ))}
      </div>

      {/* Filter */}
      <div className="flex gap-2 mb-4">
        {["all", "low", "medium", "high"].map((c) => (
          <button
            key={c}
            onClick={() => setFilterComplexity(c)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
              filterComplexity === c
                ? "bg-gray-800 text-white"
                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            {c === "all" ? "All" : `${c.charAt(0).toUpperCase() + c.slice(1)} Complexity`}
          </button>
        ))}
      </div>

      <div className="flex gap-6">
        {/* ECM List */}
        <div className="flex-1 space-y-3">
          {filtered.map((ecm) => (
            <div
              key={ecm.id}
              onClick={() => setSelected(ecm)}
              className={`bg-white rounded-xl border shadow-sm p-5 cursor-pointer transition-all hover:shadow-md ${
                selected?.id === ecm.id ? "border-green-400 ring-1 ring-green-400" : "border-gray-100"
              }`}
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex items-start gap-3">
                  <span className="text-2xl">{CATEGORY_ICONS[ecm.category] || "🔧"}</span>
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-bold text-gray-400">#{ecm.priority}</span>
                      <h3 className="font-semibold text-gray-800">{ecm.title}</h3>
                      <StatusBadge status={ecm.status} />
                    </div>
                    <p className="text-sm text-gray-600">{ecm.description}</p>
                    <div className="flex flex-wrap gap-2 mt-2">
                      <span className={`px-2 py-0.5 rounded text-xs font-medium ${COMPLEXITY_COLORS[ecm.complexity]}`}>
                        {ecm.complexity} complexity
                      </span>
                      {ecm.ira_eligible && (
                        <span className="px-2 py-0.5 bg-purple-50 text-purple-700 rounded text-xs font-medium">
                          IRA 30% Credit
                        </span>
                      )}
                      {ecm.beps_contribution_pct && (
                        <span className="px-2 py-0.5 bg-blue-50 text-blue-700 rounded text-xs">
                          BEPS: closes {ecm.beps_contribution_pct.toFixed(1)}% of gap
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-lg font-bold text-green-700">${ecm.annual_savings_usd.toLocaleString()}/yr</p>
                  <p className="text-sm text-gray-500">{ecm.simple_payback_years}yr payback</p>
                  <p className="text-xs text-gray-400">NPV ${(ecm.npv_usd / 1000).toFixed(0)}K</p>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Detail Panel */}
        {selected && (
          <div className="w-80 shrink-0">
            <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5 sticky top-6">
              <div className="flex items-center gap-2 mb-4">
                <span className="text-2xl">{CATEGORY_ICONS[selected.category]}</span>
                <h3 className="font-semibold text-gray-800 text-sm">{selected.title}</h3>
              </div>
              <div className="space-y-3 text-sm">
                <div className="bg-gray-50 rounded-lg p-3 space-y-2">
                  <h4 className="font-medium text-gray-700 text-xs uppercase tracking-wide">Financial Analysis</h4>
                  {[
                    ["Install Cost", `$${selected.install_cost_usd.toLocaleString()}`],
                    ["Annual Savings", `$${selected.annual_savings_usd.toLocaleString()}`],
                    ["Simple Payback", `${selected.simple_payback_years} years`],
                    ["NPV (20yr, 5%)", `$${selected.npv_usd.toLocaleString()}`],
                    ["IRR", `${selected.irr_pct}%`],
                  ].map(([k, v]) => (
                    <div key={k} className="flex justify-between">
                      <span className="text-gray-500">{k}</span>
                      <span className="font-medium">{v}</span>
                    </div>
                  ))}
                </div>
                <div className="bg-purple-50 rounded-lg p-3 space-y-2">
                  <h4 className="font-medium text-purple-700 text-xs uppercase tracking-wide">Rebates & Incentives</h4>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Total Rebate Potential</span>
                    <span className="font-medium text-purple-700">${selected.rebate_potential_usd.toLocaleString()}</span>
                  </div>
                  {selected.ira_eligible && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">IRA Investment Tax Credit</span>
                      <span className="font-medium text-purple-700">30%</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <span className="text-gray-600">MEA C&I FY27 Grant</span>
                    <span className="font-medium text-purple-700">25% (up to $75K)</span>
                  </div>
                  <div className="flex justify-between font-medium">
                    <span className="text-gray-700">Net Cost After Incentives</span>
                    <span>${(selected.install_cost_usd - selected.rebate_potential_usd).toLocaleString()}</span>
                  </div>
                </div>
                <div className="bg-orange-50 rounded-lg p-3 space-y-2">
                  <h4 className="font-medium text-orange-700 text-xs uppercase tracking-wide">Resilience Funding</h4>
                  <div className="flex justify-between">
                    <span className="text-gray-600">FEMA STORM Act RLF</span>
                    <span className="font-medium text-orange-700">2% APR</span>
                  </div>
                  <p className="text-xs text-orange-600">
                    Low-interest revolving loan available for resilience-related ECMs.
                    Up to $500K, 20-year term.
                  </p>
                </div>
                <div className="bg-green-50 rounded-lg p-3 space-y-2">
                  <h4 className="font-medium text-green-700 text-xs uppercase tracking-wide">Environmental Impact</h4>
                  <div className="flex justify-between">
                    <span className="text-gray-600">CO2e Savings</span>
                    <span className="font-medium text-green-700">{selected.co2e_savings_mtco2} mtCO2e/yr</span>
                  </div>
                  {selected.beps_contribution_pct && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">BEPS Gap Closed</span>
                      <span className="font-medium text-green-700">{selected.beps_contribution_pct.toFixed(1)}%</span>
                    </div>
                  )}
                </div>
              </div>
              <div className="flex gap-2 mt-4">
                <button className="flex-1 py-2 bg-green-600 text-white rounded-lg text-xs font-medium hover:bg-green-700">
                  Accept ECM
                </button>
                <button className="flex-1 py-2 border border-gray-300 text-gray-600 rounded-lg text-xs font-medium hover:bg-gray-50">
                  View M&V Plan
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
