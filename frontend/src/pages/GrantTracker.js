import React, { useState } from "react";

const FUNDING_SOURCES = [
  {
    id: "MEA-CI-FY27",
    name: "MEA C&I FY27 — Commercial Energy Efficiency Grant",
    agency: "Maryland Energy Administration",
    type: "state_grant",
    typeLabel: "State Grant",
    maxAward: 75000,
    matchPct: 25,
    applicationOpen: "Oct 2026",
    applicationClose: "Mar 2027",
    status: "upcoming",
    stackableWith: ["EmPOWER Maryland", "IRA 48C/179D", "BGE Smart Energy Savers"],
    requirements: [
      "Completed ASHRAE Level 2 energy audit",
      "Building enrolled in BEPS pilot program",
      "Approved ECM implementation plan",
      "Minimum 15% projected EUI reduction",
    ],
    description:
      "Downstream funding source for BEPS pilot buildings. Prioritizes projects that demonstrate compliance pathway with verified savings. 25% match up to $75K cap.",
    icon: "🏛️",
    color: "blue",
  },
  {
    id: "MCGB-TA",
    name: "MCGB Technical Assistance Program",
    agency: "Maryland Commission on Government Buildings",
    type: "technical_assistance",
    typeLabel: "Free Technical Assistance",
    maxAward: 50000,
    matchPct: 100,
    applicationOpen: "Jul 2026",
    applicationClose: "Dec 2026",
    status: "open",
    stackableWith: ["MEA C&I FY27", "EmPOWER Maryland"],
    requirements: [
      "Government-owned or publicly-funded building",
      "Located in Maryland",
      "BEPS compliance deadline within 3 years",
      "Willingness to share anonymized performance data",
    ],
    description:
      "Free technical assistance including energy audits, ECM engineering analysis, and implementation support. Covers consultant costs for BEPS compliance planning.",
    icon: "🔧",
    color: "green",
  },
  {
    id: "FEMA-STORM-RLF",
    name: "FEMA STORM Act / Resilient Maryland RLF",
    agency: "FEMA / Maryland Emergency Management Agency",
    type: "revolving_loan",
    typeLabel: "Low-Interest Revolving Loan",
    maxAward: 500000,
    loanApr: 2.0,
    maxTermYears: 20,
    applicationOpen: "Jan 2026",
    applicationClose: "Sep 2028",
    status: "open",
    stackableWith: ["MEA C&I FY27", "IRA 48C/179D"],
    requirements: [
      "FEMA-approved hazard mitigation plan",
      "Located in Maryland",
      "Building resilience assessment completed",
      "Project improves grid independence or disaster resilience",
    ],
    description:
      "Low-interest revolving loan (2% APR, 20-year term) for building resilience upgrades. Covers backup generation, envelope hardening, flood mitigation, and grid independence.",
    icon: "🛡️",
    color: "orange",
  },
];

const ACTION_ITEMS = [
  {
    id: "ACT-001",
    title: "Submit MCGB TA Program Application",
    fundingSource: "MCGB-TA",
    priority: "high",
    deadline: "Dec 31, 2026",
    estimatedValue: 50000,
    effort: "low",
    status: "pending",
    steps: [
      "Gather building portfolio data (GFA, EUI, ENERGY STAR scores)",
      "Confirm building eligibility (government-owned/publicly-funded)",
      "Complete MCGB TA online application form",
      "Attach most recent utility data (12+ months)",
      "Submit signed authorization letter from building owner/operator",
      "Schedule intake meeting with MCGB program coordinator",
    ],
    notes:
      "Highest-priority near-term action. Free TA offsets $30K\u2013$50K in consulting fees and accelerates BEPS compliance by 6\u201312 months.",
  },
  {
    id: "ACT-002",
    title: "Prepare MEA C&I FY27 Grant Application",
    fundingSource: "MEA-CI-FY27",
    priority: "medium",
    deadline: "Mar 31, 2027",
    estimatedValue: 75000,
    effort: "medium",
    status: "pending",
    steps: [
      "Complete ASHRAE Level 2 energy audit (or use MCGB TA results)",
      "Finalize ECM implementation plan with contractor bids",
      "Calculate projected EUI reduction (must exceed 15%)",
      "Prepare project budget with matching fund documentation",
      "Compile building BEPS pilot enrollment confirmation",
      "Submit application via MEA online portal",
    ],
    notes: "Application window opens Oct 2026. Use MCGB TA audit results to strengthen the application.",
  },
  {
    id: "ACT-003",
    title: "Apply for FEMA STORM Act Resilient Maryland RLF",
    fundingSource: "FEMA-STORM-RLF",
    priority: "medium",
    deadline: "Sep 30, 2028",
    estimatedValue: 500000,
    effort: "high",
    status: "pending",
    steps: [
      "Complete building resilience assessment via EcoGuard Risk Scoring",
      "Verify county has FEMA-approved hazard mitigation plan",
      "Identify resilience ECMs (backup gen, envelope hardening, solar+storage)",
      "Prepare loan application with project scope and cost estimates",
      "Submit through MEMA Resilient Maryland portal",
      "Schedule FEMA technical review meeting",
    ],
    notes: "2% APR, 20-year term. Valuable for buildings with grid resilience risk scores > 50.",
  },
];

const STATUS_STYLES = {
  open: "bg-green-100 text-green-700",
  upcoming: "bg-blue-100 text-blue-700",
  closed: "bg-gray-100 text-gray-500",
};

const PRIORITY_STYLES = {
  high: "bg-red-100 text-red-700",
  medium: "bg-yellow-100 text-yellow-700",
  low: "bg-green-100 text-green-700",
};

const COLOR_MAP = {
  blue: { bg: "bg-blue-50", border: "border-blue-200", text: "text-blue-700", badge: "bg-blue-100" },
  green: { bg: "bg-green-50", border: "border-green-200", text: "text-green-700", badge: "bg-green-100" },
  orange: { bg: "bg-orange-50", border: "border-orange-200", text: "text-orange-700", badge: "bg-orange-100" },
};

function FundingSourceCard({ source, onSelect, isSelected }) {
  const c = COLOR_MAP[source.color] || COLOR_MAP.blue;
  return (
    <div
      onClick={() => onSelect(source)}
      className={`rounded-xl border shadow-sm p-5 cursor-pointer transition-all hover:shadow-md ${
        isSelected ? `${c.border} ring-1 ring-${source.color}-400` : "border-gray-100"
      } bg-white`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <span className="text-2xl">{source.icon}</span>
          <div>
            <div className="flex items-center gap-2 mb-1">
              <h3 className="font-semibold text-gray-800 text-sm">{source.name}</h3>
              <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${STATUS_STYLES[source.status]}`}>
                {source.status === "open" ? "Open" : source.status === "upcoming" ? "Upcoming" : "Closed"}
              </span>
            </div>
            <p className="text-xs text-gray-500">{source.agency}</p>
            <p className="text-sm text-gray-600 mt-1">{source.description}</p>
            <div className="flex flex-wrap gap-2 mt-2">
              <span className={`px-2 py-0.5 rounded text-xs font-medium ${c.badge} ${c.text}`}>
                {source.typeLabel}
              </span>
              <span className="px-2 py-0.5 bg-gray-100 text-gray-600 rounded text-xs">
                Window: {source.applicationOpen} \u2013 {source.applicationClose}
              </span>
            </div>
          </div>
        </div>
        <div className="text-right shrink-0">
          <p className="text-lg font-bold text-gray-800">
            {source.type === "revolving_loan" ? "Up to " : ""}${(source.maxAward / 1000).toFixed(0)}K
          </p>
          <p className="text-xs text-gray-500">
            {source.type === "revolving_loan"
              ? `${source.loanApr}% APR \u00b7 ${source.maxTermYears}yr`
              : `${source.matchPct}% match`}
          </p>
        </div>
      </div>
    </div>
  );
}

export default function GrantTracker() {
  const [selectedSource, setSelectedSource] = useState(null);
  const [activeTab, setActiveTab] = useState("sources");
  const [expandedAction, setExpandedAction] = useState(null);

  const totalGrantPotential = FUNDING_SOURCES.filter((s) => s.type !== "revolving_loan").reduce(
    (sum, s) => sum + s.maxAward,
    0
  );
  const totalLoanPotential = FUNDING_SOURCES.filter((s) => s.type === "revolving_loan").reduce(
    (sum, s) => sum + s.maxAward,
    0
  );

  return (
    <div className="p-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Grant Tracker</h1>
          <p className="text-gray-500">
            Funding Sources, Action Items & Application Workflows for BEPS Compliance
          </p>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-4 gap-4 mb-6">
        {[
          { label: "Grant Potential", value: `$${(totalGrantPotential / 1000).toFixed(0)}K`, icon: "🏛️", sub: "MEA + MCGB" },
          { label: "Loan Capacity", value: `$${(totalLoanPotential / 1000).toFixed(0)}K`, icon: "🛡️", sub: "FEMA STORM Act RLF" },
          { label: "Active Programs", value: FUNDING_SOURCES.filter((s) => s.status === "open").length, icon: "📋", sub: "Currently accepting" },
          { label: "Action Items", value: ACTION_ITEMS.length, icon: "🎯", sub: `${ACTION_ITEMS.filter((a) => a.priority === "high").length} high priority` },
        ].map(({ label, value, icon, sub }) => (
          <div key={label} className="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
            <div className="flex items-center gap-2 mb-1">
              <span>{icon}</span>
              <p className="text-xs text-gray-500">{label}</p>
            </div>
            <p className="text-xl font-bold text-gray-800">{value}</p>
            <p className="text-xs text-gray-400 mt-0.5">{sub}</p>
          </div>
        ))}
      </div>

      {/* Tabs */}
      <div className="flex gap-2 mb-4">
        {[
          { key: "sources", label: "Funding Sources" },
          { key: "actions", label: "Action Items" },
        ].map(({ key, label }) => (
          <button
            key={key}
            onClick={() => setActiveTab(key)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              activeTab === key ? "bg-gray-800 text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === "sources" && (
        <div className="flex gap-6">
          {/* Source List */}
          <div className="flex-1 space-y-3">
            {FUNDING_SOURCES.map((source) => (
              <FundingSourceCard
                key={source.id}
                source={source}
                onSelect={setSelectedSource}
                isSelected={selectedSource?.id === source.id}
              />
            ))}
          </div>

          {/* Detail Panel */}
          {selectedSource && (
            <div className="w-80 shrink-0">
              <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5 sticky top-6">
                <div className="flex items-center gap-2 mb-4">
                  <span className="text-2xl">{selectedSource.icon}</span>
                  <h3 className="font-semibold text-gray-800 text-sm">{selectedSource.name}</h3>
                </div>
                <div className="space-y-3 text-sm">
                  <div className="bg-gray-50 rounded-lg p-3 space-y-2">
                    <h4 className="font-medium text-gray-700 text-xs uppercase tracking-wide">Program Details</h4>
                    {[
                      ["Agency", selectedSource.agency],
                      ["Type", selectedSource.typeLabel],
                      ["Max Award", `$${selectedSource.maxAward.toLocaleString()}`],
                      ["Window", `${selectedSource.applicationOpen} \u2013 ${selectedSource.applicationClose}`],
                    ].map(([k, v]) => (
                      <div key={k} className="flex justify-between">
                        <span className="text-gray-500">{k}</span>
                        <span className="font-medium text-right">{v}</span>
                      </div>
                    ))}
                    {selectedSource.loanApr && (
                      <>
                        <div className="flex justify-between">
                          <span className="text-gray-500">APR</span>
                          <span className="font-medium">{selectedSource.loanApr}%</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-500">Max Term</span>
                          <span className="font-medium">{selectedSource.maxTermYears} years</span>
                        </div>
                      </>
                    )}
                  </div>
                  <div className="bg-blue-50 rounded-lg p-3">
                    <h4 className="font-medium text-blue-700 text-xs uppercase tracking-wide mb-2">Requirements</h4>
                    <ul className="space-y-1">
                      {selectedSource.requirements.map((req, i) => (
                        <li key={i} className="text-xs text-blue-600 flex items-start gap-1.5">
                          <span className="text-blue-400 mt-0.5">&#9679;</span>
                          {req}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="bg-purple-50 rounded-lg p-3">
                    <h4 className="font-medium text-purple-700 text-xs uppercase tracking-wide mb-2">
                      Stackable With
                    </h4>
                    <div className="flex flex-wrap gap-1">
                      {selectedSource.stackableWith.map((prog) => (
                        <span key={prog} className="px-2 py-0.5 bg-purple-100 text-purple-700 rounded text-xs">
                          {prog}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === "actions" && (
        <div className="space-y-3">
          {ACTION_ITEMS.map((action) => {
            const isExpanded = expandedAction === action.id;
            const source = FUNDING_SOURCES.find((s) => s.id === action.fundingSource);
            return (
              <div
                key={action.id}
                className="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden"
              >
                <div
                  onClick={() => setExpandedAction(isExpanded ? null : action.id)}
                  className="p-5 cursor-pointer hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-xs font-mono text-gray-400">{action.id}</span>
                        <h3 className="font-semibold text-gray-800">{action.title}</h3>
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-medium ${PRIORITY_STYLES[action.priority]}`}
                        >
                          {action.priority}
                        </span>
                      </div>
                      <p className="text-sm text-gray-600">{action.notes}</p>
                      <div className="flex gap-3 mt-2 text-xs text-gray-500">
                        <span>Deadline: {action.deadline}</span>
                        <span>Value: ${(action.estimatedValue / 1000).toFixed(0)}K</span>
                        <span>Effort: {action.effort}</span>
                        {source && <span>Program: {source.name.split(" \u2014 ")[0]}</span>}
                      </div>
                    </div>
                    <span className="text-gray-400 text-lg">{isExpanded ? "\u25B2" : "\u25BC"}</span>
                  </div>
                </div>
                {isExpanded && (
                  <div className="px-5 pb-5 border-t border-gray-50">
                    <h4 className="font-medium text-gray-700 text-sm mt-4 mb-3">Application Steps</h4>
                    <ol className="space-y-2">
                      {action.steps.map((step, i) => (
                        <li key={i} className="flex items-start gap-3">
                          <span className="flex-shrink-0 w-6 h-6 rounded-full bg-gray-100 text-gray-600 text-xs font-bold flex items-center justify-center">
                            {i + 1}
                          </span>
                          <span className="text-sm text-gray-700">{step}</span>
                        </li>
                      ))}
                    </ol>
                    <div className="mt-4 flex gap-2">
                      <button className="px-4 py-2 bg-green-600 text-white rounded-lg text-xs font-medium hover:bg-green-700">
                        Start Application
                      </button>
                      <button className="px-4 py-2 border border-gray-300 text-gray-600 rounded-lg text-xs font-medium hover:bg-gray-50">
                        Mark Complete
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
