import React, { useState } from "react";
import axios from "axios";

const API = "/api/v1";

const AUDIT_LEVELS = [
  {
    value: "level_1",
    label: "Level 1 — Walk-Through Analysis",
    description: "Identify low-cost ECMs, preliminary benchmarking. Typically 1–2 days on site.",
    time: "1–2 days",
    deliverable: "Preliminary ECM list, EUI benchmarking",
  },
  {
    value: "level_2",
    label: "Level 2 — Energy Survey & Analysis",
    description: "Detailed energy analysis with ROI calculations. ASHRAE Standard 211-2018.",
    time: "1–2 weeks",
    deliverable: "Full ECM analysis with payback, BEPS assessment",
  },
  {
    value: "level_3",
    label: "Level 3 — Investment Grade",
    description: "Calibrated energy model, IPMVP M&V plan, financing analysis.",
    time: "4–8 weeks",
    deliverable: "Calibrated model, NPV/IRR, M&V plan",
  },
];

const CHECKLIST_CATEGORIES = {
  "Building Envelope": ["L1-001", "L1-002"],
  HVAC: ["L1-003", "L1-004", "L1-005"],
  Lighting: ["L1-006", "L1-007"],
  "Plug Loads": ["L1-008"],
  "Domestic Hot Water": ["L1-009"],
  "Energy Metering": ["L1-010"],
};

export default function AuditModule() {
  const [step, setStep] = useState(1);
  const [selectedLevel, setSelectedLevel] = useState("level_2");
  const [checklistState, setChecklistState] = useState({});
  const [energyData, setEnergyData] = useState({
    annual_electricity_kwh: "",
    annual_natural_gas_therms: "",
    total_annual_energy_cost: "",
  });
  const [uploadedFile, setUploadedFile] = useState(null);
  const [auditResult, setAuditResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const completedItems = Object.values(checklistState).filter(Boolean).length;
  const totalItems = 10;
  const progressPct = (completedItems / totalItems) * 100;

  function toggleChecklist(id) {
    setChecklistState((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  async function handleSubmitAudit() {
    setLoading(true);
    try {
      // In production, this calls the real API
      await new Promise((r) => setTimeout(r, 1200));
      setAuditResult({
        report_number: "EG-20250101-A1B2C3D4",
        audit_level: selectedLevel,
        energy_metrics: {
          eui_kbtu_sqft: 87.4,
          benchmark_eui_kbtu_sqft: 83.0,
          percent_above_benchmark: 5.3,
          annual_energy_cost_usd: 218400,
        },
        beps_assessment: {
          is_compliant: false,
          actual_eui: 87.4,
          target_eui: 68.0,
          gap_kbtu_sqft: 19.4,
          gap_percentage: 28.5,
          estimated_remediation_cost_usd: 124000,
        },
        audit_completeness: progressPct,
      });
      setStep(4);
    } catch (e) {
      alert("Audit submission failed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">BEPS Audit Module</h1>
        <p className="text-gray-500">ASHRAE Level 1/2/3 Energy Audit — Standard 211-2018</p>
      </div>

      {/* Step Indicator */}
      <div className="flex items-center gap-2 mb-8">
        {["Select Level", "Site Checklist", "Energy Data", "Results"].map((s, i) => (
          <React.Fragment key={s}>
            <button
              onClick={() => step > i + 1 && setStep(i + 1)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                step === i + 1
                  ? "bg-green-600 text-white"
                  : step > i + 1
                  ? "bg-green-100 text-green-700 cursor-pointer hover:bg-green-200"
                  : "bg-gray-100 text-gray-400 cursor-default"
              }`}
            >
              <span className={`w-5 h-5 rounded-full flex items-center justify-center text-xs ${
                step > i + 1 ? "bg-green-600 text-white" : "bg-current opacity-30"
              }`}>
                {step > i + 1 ? "✓" : i + 1}
              </span>
              {s}
            </button>
            {i < 3 && <div className={`flex-1 h-0.5 ${step > i + 1 ? "bg-green-400" : "bg-gray-200"}`} />}
          </React.Fragment>
        ))}
      </div>

      {/* Step 1: Select Audit Level */}
      {step === 1 && (
        <div className="space-y-4 max-w-3xl">
          <h2 className="text-lg font-semibold text-gray-800">Select Audit Level</h2>
          {AUDIT_LEVELS.map((level) => (
            <div
              key={level.value}
              onClick={() => setSelectedLevel(level.value)}
              className={`p-5 rounded-xl border-2 cursor-pointer transition-all ${
                selectedLevel === level.value
                  ? "border-green-500 bg-green-50"
                  : "border-gray-200 bg-white hover:border-gray-300"
              }`}
            >
              <div className="flex justify-between items-start">
                <div>
                  <p className="font-semibold text-gray-800">{level.label}</p>
                  <p className="text-sm text-gray-600 mt-1">{level.description}</p>
                  <p className="text-xs text-gray-500 mt-2">
                    <strong>Deliverable:</strong> {level.deliverable}
                  </p>
                </div>
                <div className="text-right ml-4">
                  <span className="inline-block px-3 py-1 bg-blue-50 text-blue-700 rounded-full text-xs font-medium">
                    {level.time}
                  </span>
                  {selectedLevel === level.value && (
                    <div className="text-green-500 text-xl mt-1">✓</div>
                  )}
                </div>
              </div>
            </div>
          ))}
          <button
            onClick={() => setStep(2)}
            className="mt-4 px-6 py-2.5 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 transition-colors"
          >
            Continue →
          </button>
        </div>
      )}

      {/* Step 2: Site Checklist */}
      {step === 2 && (
        <div className="max-w-2xl">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-800">Site Walk-Through Checklist</h2>
            <span className="text-sm text-gray-500">{completedItems} / {totalItems} items</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2 mb-6">
            <div className="h-2 bg-green-500 rounded-full transition-all" style={{ width: `${progressPct}%` }} />
          </div>
          {Object.entries(CHECKLIST_CATEGORIES).map(([category, ids]) => (
            <div key={category} className="mb-4 bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden">
              <div className="px-4 py-3 bg-gray-50 border-b border-gray-100">
                <h3 className="font-medium text-gray-700 text-sm">{category}</h3>
              </div>
              <div className="p-4 space-y-2">
                {ids.map((id) => (
                  <label key={id} className="flex items-center gap-3 cursor-pointer hover:bg-gray-50 p-2 rounded-lg">
                    <input
                      type="checkbox"
                      checked={checklistState[id] || false}
                      onChange={() => toggleChecklist(id)}
                      className="w-4 h-4 text-green-600 rounded"
                    />
                    <span className="text-sm text-gray-700">
                      {id === "L1-001" && "Observe visible wall/roof/window condition"}
                      {id === "L1-002" && "Note window-to-wall ratio estimate"}
                      {id === "L1-003" && "Identify primary HVAC system types"}
                      {id === "L1-004" && "Note approximate equipment age and condition"}
                      {id === "L1-005" && "Identify thermostat/control system type"}
                      {id === "L1-006" && "Identify primary lighting technology"}
                      {id === "L1-007" && "Note presence of occupancy/daylight controls"}
                      {id === "L1-008" && "Observe major plug load categories"}
                      {id === "L1-009" && "Identify DHW system type and fuel"}
                      {id === "L1-010" && "Identify available submetering"}
                    </span>
                    {checklistState[id] && <span className="ml-auto text-green-500">✓</span>}
                  </label>
                ))}
              </div>
            </div>
          ))}
          <div className="flex gap-3 mt-4">
            <button onClick={() => setStep(1)} className="px-4 py-2 border border-gray-300 text-gray-600 rounded-lg hover:bg-gray-50">
              ← Back
            </button>
            <button onClick={() => setStep(3)} className="px-6 py-2 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700">
              Continue →
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Energy Data */}
      {step === 3 && (
        <div className="max-w-2xl">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Energy Consumption Data</h2>
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6 space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Annual Electricity (kWh)
                </label>
                <input
                  type="number"
                  value={energyData.annual_electricity_kwh}
                  onChange={(e) => setEnergyData((p) => ({ ...p, annual_electricity_kwh: e.target.value }))}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-green-500 focus:border-transparent"
                  placeholder="e.g. 850000"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Annual Natural Gas (therms)
                </label>
                <input
                  type="number"
                  value={energyData.annual_natural_gas_therms}
                  onChange={(e) => setEnergyData((p) => ({ ...p, annual_natural_gas_therms: e.target.value }))}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-green-500 focus:border-transparent"
                  placeholder="e.g. 12000"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Annual Energy Cost (USD)
                </label>
                <input
                  type="number"
                  value={energyData.total_annual_energy_cost}
                  onChange={(e) => setEnergyData((p) => ({ ...p, total_annual_energy_cost: e.target.value }))}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-green-500 focus:border-transparent"
                  placeholder="e.g. 218400"
                />
              </div>
            </div>
            <div className="border-t border-gray-100 pt-4">
              <p className="text-sm font-medium text-gray-700 mb-2">Or upload Green Button CSV / XML</p>
              <input
                type="file"
                accept=".csv,.xml"
                onChange={(e) => setUploadedFile(e.target.files[0])}
                className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-green-50 file:text-green-700 file:font-medium hover:file:bg-green-100"
              />
              {uploadedFile && (
                <p className="text-xs text-green-600 mt-2">✓ File ready: {uploadedFile.name}</p>
              )}
            </div>
          </div>
          <div className="flex gap-3 mt-4">
            <button onClick={() => setStep(2)} className="px-4 py-2 border border-gray-300 text-gray-600 rounded-lg hover:bg-gray-50">
              ← Back
            </button>
            <button
              onClick={handleSubmitAudit}
              disabled={loading}
              className="px-6 py-2 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 disabled:opacity-50"
            >
              {loading ? "Analyzing..." : "Generate Audit Report →"}
            </button>
          </div>
        </div>
      )}

      {/* Step 4: Results */}
      {step === 4 && auditResult && (
        <div className="max-w-3xl space-y-6">
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-800">Audit Results</h2>
              <span className="px-3 py-1 bg-green-50 text-green-700 rounded-full text-sm font-medium">
                Report # {auditResult.report_number}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 bg-gray-50 rounded-lg">
                <p className="text-xs text-gray-500">Actual EUI</p>
                <p className="text-2xl font-bold text-gray-800">{auditResult.energy_metrics.eui_kbtu_sqft}</p>
                <p className="text-xs text-gray-500">kBtu/sqft/yr</p>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <p className="text-xs text-gray-500">Benchmark EUI</p>
                <p className="text-2xl font-bold text-gray-800">{auditResult.energy_metrics.benchmark_eui_kbtu_sqft}</p>
                <p className="text-xs text-gray-500">kBtu/sqft/yr (CBECS)</p>
              </div>
            </div>
            <div className={`mt-4 p-4 rounded-lg ${auditResult.beps_assessment.is_compliant ? "bg-green-50" : "bg-red-50"}`}>
              <p className={`font-semibold ${auditResult.beps_assessment.is_compliant ? "text-green-700" : "text-red-700"}`}>
                {auditResult.beps_assessment.is_compliant ? "✓ BEPS Compliant" : "✗ BEPS Non-Compliant"}
              </p>
              {!auditResult.beps_assessment.is_compliant && (
                <p className="text-sm text-red-600 mt-1">
                  Gap: {auditResult.beps_assessment.gap_kbtu_sqft} kBtu/sqft/yr
                  ({auditResult.beps_assessment.gap_percentage.toFixed(1)}% reduction needed).
                  Estimated remediation: ${auditResult.beps_assessment.estimated_remediation_cost_usd.toLocaleString()}
                </p>
              )}
            </div>
          </div>
          <div className="flex gap-3">
            <button className="px-5 py-2.5 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 text-sm">
              📄 Download PDF Report
            </button>
            <button className="px-5 py-2.5 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 text-sm">
              ⚡ Generate ECM Recommendations
            </button>
            <button className="px-5 py-2.5 border border-gray-300 text-gray-700 rounded-lg font-medium hover:bg-gray-50 text-sm">
              📊 Export DOCX
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
