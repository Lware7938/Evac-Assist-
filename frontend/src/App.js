import React from "react";
import { BrowserRouter as Router, Routes, Route, NavLink } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import Dashboard from "./pages/Dashboard";
import AuditModule from "./pages/AuditModule";
import CarbonAccounting from "./pages/CarbonAccounting";
import ECMRecommendations from "./pages/ECMRecommendations";
import ESGReporting from "./pages/ESGReporting";
import BYODPortal from "./pages/BYODPortal";
import RiskScoring from "./pages/RiskScoring";
import BMSIntegration from "./pages/BMSIntegration";
import MVVerification from "./pages/MVVerification";
import EnergyStarSync from "./pages/EnergyStarSync";
import GrantTracker from "./pages/GrantTracker";
import AdminPanel from "./pages/AdminPanel";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30000 } },
});

const NAV_ITEMS = [
  { path: "/", label: "Dashboard", icon: "🏠" },
  { path: "/audit", label: "BEPS Audit", icon: "📋" },
  { path: "/energy-star", label: "ENERGY STAR", icon: "⭐" },
  { path: "/carbon", label: "Carbon Accounting", icon: "🌱" },
  { path: "/ecm", label: "ECM Engine", icon: "⚡" },
  { path: "/risk", label: "Risk Score", icon: "🎯" },
  { path: "/esg", label: "ESG Reports", icon: "📊" },
  { path: "/byod", label: "Upload Data", icon: "📁" },
  { path: "/bms", label: "BMS Integration", icon: "🔌" },
  { path: "/mv", label: "M&V", icon: "✅" },
  { path: "/grants", label: "Grant Tracker", icon: "💰" },
  { path: "/admin", label: "Admin", icon: "🔐" },
];

function Sidebar() {
  return (
    <aside className="w-64 bg-gray-900 text-white flex flex-col min-h-screen">
      <div className="p-6 border-b border-gray-700">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-green-500 rounded-lg flex items-center justify-center text-xl">🌿</div>
          <div>
            <h1 className="font-bold text-lg leading-tight">EcoGuard</h1>
            <p className="text-xs text-gray-400">Energy Management Platform</p>
          </div>
        </div>
      </div>
      <nav className="flex-1 p-4 space-y-1">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? "bg-green-600 text-white"
                  : "text-gray-300 hover:bg-gray-800 hover:text-white"
              }`
            }
          >
            <span className="text-base">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div className="p-4 border-t border-gray-700 text-xs text-gray-500">
        <p>EcoGuard v1.0.0</p>
        <p>GRI 2021 | SASB RE | GHG Protocol</p>
      </div>
    </aside>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <div className="flex min-h-screen bg-gray-50">
          <Sidebar />
          <main className="flex-1 overflow-auto">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/audit" element={<AuditModule />} />
              <Route path="/energy-star" element={<EnergyStarSync />} />
              <Route path="/carbon" element={<CarbonAccounting />} />
              <Route path="/ecm" element={<ECMRecommendations />} />
              <Route path="/risk" element={<RiskScoring />} />
              <Route path="/esg" element={<ESGReporting />} />
              <Route path="/byod" element={<BYODPortal />} />
              <Route path="/bms" element={<BMSIntegration />} />
              <Route path="/mv" element={<MVVerification />} />
              <Route path="/grants" element={<GrantTracker />} />
              <Route path="/admin" element={<AdminPanel />} />
            </Routes>
          </main>
        </div>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
