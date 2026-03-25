import React, { useState } from "react";

const ROLES = [
  { value: "admin", label: "Admin", desc: "Full platform access", color: "red" },
  { value: "auditor", label: "Auditor", desc: "Audit, ECM, reports", color: "blue" },
  { value: "fellow", label: "Fellow", desc: "Read + limited write", color: "purple" },
  { value: "building_owner", label: "Building Owner", desc: "Own buildings only", color: "green" },
  { value: "property_manager", label: "Property Manager", desc: "Assigned buildings", color: "yellow" },
  { value: "viewer", label: "Viewer", desc: "Read-only", color: "gray" },
];

const SAMPLE_USERS = [
  { id: "1", email: "admin@ecoguard.app", name: "Platform Admin", role: "admin", active: true, lastLogin: "2026-03-25T14:30:00Z", mfa: true },
  { id: "2", email: "jsmith@auditor.com", name: "Jane Smith", role: "auditor", active: true, lastLogin: "2026-03-24T09:15:00Z", mfa: true },
  { id: "3", email: "fellow1@umbc.edu", name: "Alex Chen", role: "fellow", active: true, lastLogin: "2026-03-25T10:00:00Z", mfa: false },
  { id: "4", email: "owner@building.com", name: "Maria Rodriguez", role: "building_owner", active: true, lastLogin: "2026-03-20T16:45:00Z", mfa: false },
  { id: "5", email: "pm@propman.com", name: "David Kim", role: "property_manager", active: true, lastLogin: "2026-03-23T11:30:00Z", mfa: true },
  { id: "6", email: "viewer@client.com", name: "Sarah Lee", role: "viewer", active: false, lastLogin: null, mfa: false },
];

const SAMPLE_TENANTS = [
  { id: "1", name: "Baltimore City Schools", slug: "balt-schools", plan: "government", buildings: 12, users: 8, soc2: true, storage: "2.4 GB" },
  { id: "2", name: "GridHack Team Alpha", slug: "gridhack-alpha", plan: "standard", buildings: 3, users: 6, soc2: false, storage: "0.8 GB" },
  { id: "3", name: "Mercy Medical Center", slug: "mercy-medical", plan: "enterprise", buildings: 5, users: 15, soc2: true, storage: "5.1 GB" },
];

const SAMPLE_AUDIT_LOG = [
  { id: "1", event: "login_success", email: "admin@ecoguard.app", ip: "10.0.1.50", time: "2026-03-25 14:30:12", result: "success" },
  { id: "2", event: "user_role_changed", email: "admin@ecoguard.app", ip: "10.0.1.50", time: "2026-03-25 14:28:05", result: "success", details: "fellow1 -> auditor" },
  { id: "3", event: "login_failed", email: "unknown@test.com", ip: "203.0.113.42", time: "2026-03-25 14:15:33", result: "denied" },
  { id: "4", event: "data_export", email: "jsmith@auditor.com", ip: "10.0.1.101", time: "2026-03-25 13:45:00", result: "success", details: "ESG Report PDF" },
  { id: "5", event: "building_access", email: "fellow1@umbc.edu", ip: "10.0.2.15", time: "2026-03-25 10:00:22", result: "success" },
];

const ROLE_COLORS = {
  admin: "bg-red-100 text-red-700",
  auditor: "bg-blue-100 text-blue-700",
  fellow: "bg-purple-100 text-purple-700",
  building_owner: "bg-green-100 text-green-700",
  property_manager: "bg-yellow-100 text-yellow-700",
  viewer: "bg-gray-100 text-gray-600",
};

const EVENT_COLORS = {
  login_success: "text-green-600",
  login_failed: "text-red-600",
  user_role_changed: "text-blue-600",
  data_export: "text-purple-600",
  building_access: "text-gray-600",
  permission_denied: "text-red-700",
};

export default function AdminPanel() {
  const [activeTab, setActiveTab] = useState("users");

  return (
    <div className="p-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Admin Panel</h1>
          <p className="text-gray-500">
            RBAC, Multi-Tenant Management, SOC 2 Compliance & Security Monitoring
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-xs font-medium">
            SOC 2 Pathway Active
          </span>
          <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-xs font-medium">
            TLS 1.3 Enforced
          </span>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-5 gap-4 mb-6">
        {[
          { label: "Total Users", value: SAMPLE_USERS.length, icon: "👤", sub: `${SAMPLE_USERS.filter(u => u.active).length} active` },
          { label: "Tenants", value: SAMPLE_TENANTS.length, icon: "🏢", sub: `${SAMPLE_TENANTS.filter(t => t.soc2).length} SOC 2` },
          { label: "Active Sessions", value: 14, icon: "🔐", sub: "Last 24h" },
          { label: "Failed Logins", value: 3, icon: "⚠️", sub: "Last 24h" },
          { label: "MFA Adoption", value: `${Math.round(SAMPLE_USERS.filter(u => u.mfa).length / SAMPLE_USERS.length * 100)}%`, icon: "🛡️", sub: `${SAMPLE_USERS.filter(u => u.mfa).length}/${SAMPLE_USERS.length} users` },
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
          { key: "users", label: "Users & RBAC" },
          { key: "tenants", label: "Tenants" },
          { key: "audit", label: "Security Audit Log" },
          { key: "security", label: "Security Settings" },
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

      {/* Users & RBAC Tab */}
      {activeTab === "users" && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden">
            <div className="p-4 flex items-center justify-between border-b border-gray-50">
              <h3 className="font-semibold text-gray-800">User Management</h3>
              <button className="px-4 py-2 bg-green-600 text-white rounded-lg text-xs font-medium hover:bg-green-700">
                + Add User
              </button>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-gray-500 uppercase tracking-wide border-b border-gray-100">
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">MFA</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Last Login</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {SAMPLE_USERS.map((user) => (
                  <tr key={user.id} className="border-b border-gray-50 hover:bg-gray-50">
                    <td className="px-4 py-3">
                      <p className="font-medium text-gray-800">{user.name}</p>
                      <p className="text-xs text-gray-400">{user.email}</p>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${ROLE_COLORS[user.role]}`}>
                        {user.role.replace("_", " ")}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className={user.mfa ? "text-green-600" : "text-gray-400"}>
                        {user.mfa ? "Enabled" : "Off"}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`text-xs font-medium ${user.active ? "text-green-600" : "text-red-500"}`}>
                        {user.active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-500">
                      {user.lastLogin ? new Date(user.lastLogin).toLocaleDateString() : "Never"}
                    </td>
                    <td className="px-4 py-3">
                      <button className="text-xs text-blue-600 hover:underline mr-3">Edit</button>
                      <button className="text-xs text-red-500 hover:underline">Deactivate</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Role Permissions Matrix */}
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
            <h3 className="font-semibold text-gray-800 mb-4">Role Permissions Matrix</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-left text-gray-500 uppercase tracking-wide border-b border-gray-100">
                    <th className="pb-2 pr-4">Resource</th>
                    {ROLES.map((r) => (
                      <th key={r.value} className="pb-2 px-2 text-center">{r.label}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {["Buildings", "Audits", "ECM", "Energy Data", "Reports", "Risk Scores", "ESG", "Grants", "BMS", "Users", "Tenants"].map((resource) => (
                    <tr key={resource} className="border-b border-gray-50">
                      <td className="py-2 pr-4 font-medium text-gray-700">{resource}</td>
                      {ROLES.map((role) => {
                        const key = resource.toLowerCase().replace(/ /g, "_");
                        const hasAccess = !["viewer"].includes(role.value) || ["Buildings", "Audits", "ECM", "Energy Data", "Reports", "Risk Scores", "ESG", "Grants"].includes(resource);
                        const fullAccess = role.value === "admin";
                        return (
                          <td key={role.value} className="py-2 px-2 text-center">
                            <span className={`inline-block w-4 h-4 rounded-full ${
                              fullAccess ? "bg-green-500" : hasAccess ? "bg-green-200" : "bg-gray-100"
                            }`} />
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="flex items-center gap-4 mt-3 text-xs text-gray-500">
                <span className="flex items-center gap-1"><span className="w-3 h-3 rounded-full bg-green-500 inline-block" /> Full CRUD</span>
                <span className="flex items-center gap-1"><span className="w-3 h-3 rounded-full bg-green-200 inline-block" /> Read / Limited</span>
                <span className="flex items-center gap-1"><span className="w-3 h-3 rounded-full bg-gray-100 inline-block" /> No Access</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tenants Tab */}
      {activeTab === "tenants" && (
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden">
          <div className="p-4 flex items-center justify-between border-b border-gray-50">
            <h3 className="font-semibold text-gray-800">Tenant Organizations</h3>
            <button className="px-4 py-2 bg-green-600 text-white rounded-lg text-xs font-medium hover:bg-green-700">
              + Create Tenant
            </button>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-gray-500 uppercase tracking-wide border-b border-gray-100">
                <th className="px-4 py-3">Organization</th>
                <th className="px-4 py-3">Plan</th>
                <th className="px-4 py-3">Buildings</th>
                <th className="px-4 py-3">Users</th>
                <th className="px-4 py-3">Storage</th>
                <th className="px-4 py-3">SOC 2</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {SAMPLE_TENANTS.map((t) => (
                <tr key={t.id} className="border-b border-gray-50 hover:bg-gray-50">
                  <td className="px-4 py-3">
                    <p className="font-medium text-gray-800">{t.name}</p>
                    <p className="text-xs text-gray-400">{t.slug}</p>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      t.plan === "government" ? "bg-blue-100 text-blue-700" :
                      t.plan === "enterprise" ? "bg-purple-100 text-purple-700" :
                      "bg-gray-100 text-gray-600"
                    }`}>{t.plan}</span>
                  </td>
                  <td className="px-4 py-3">{t.buildings}</td>
                  <td className="px-4 py-3">{t.users}</td>
                  <td className="px-4 py-3 text-gray-600">{t.storage}</td>
                  <td className="px-4 py-3">
                    <span className={t.soc2 ? "text-green-600 font-medium" : "text-gray-400"}>
                      {t.soc2 ? "Required" : "N/A"}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <button className="text-xs text-blue-600 hover:underline">Manage</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Security Audit Log Tab */}
      {activeTab === "audit" && (
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden">
          <div className="p-4 flex items-center justify-between border-b border-gray-50">
            <h3 className="font-semibold text-gray-800">Security Audit Log (SOC 2 Compliance)</h3>
            <button className="px-4 py-2 border border-gray-300 text-gray-600 rounded-lg text-xs font-medium hover:bg-gray-50">
              Export CSV
            </button>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-gray-500 uppercase tracking-wide border-b border-gray-100">
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Event</th>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">IP Address</th>
                <th className="px-4 py-3">Result</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody>
              {SAMPLE_AUDIT_LOG.map((log) => (
                <tr key={log.id} className="border-b border-gray-50 hover:bg-gray-50">
                  <td className="px-4 py-3 text-xs text-gray-500 font-mono">{log.time}</td>
                  <td className="px-4 py-3">
                    <span className={`font-medium ${EVENT_COLORS[log.event] || "text-gray-600"}`}>
                      {log.event.replace(/_/g, " ")}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-700">{log.email}</td>
                  <td className="px-4 py-3 text-xs text-gray-500 font-mono">{log.ip}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      log.result === "success" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
                    }`}>{log.result}</span>
                  </td>
                  <td className="px-4 py-3 text-xs text-gray-500">{log.details || "\u2014"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Security Settings Tab */}
      {activeTab === "security" && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            {/* Encryption */}
            <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
              <h3 className="font-semibold text-gray-800 mb-3">Data Encryption</h3>
              <div className="space-y-3 text-sm">
                {[
                  ["In Transit", "TLS 1.3 / HTTPS enforced", true],
                  ["At Rest (DB)", "AES-256 via PostgreSQL TDE", true],
                  ["At Rest (Files)", "Fernet (AES-128-CBC + HMAC-SHA256)", true],
                  ["Backups", "AES-256 encrypted before upload", true],
                  ["KMS Integration", "AWS KMS / Google Cloud KMS", false],
                ].map(([label, desc, enabled]) => (
                  <div key={label} className="flex items-center justify-between">
                    <div>
                      <p className="font-medium text-gray-700">{label}</p>
                      <p className="text-xs text-gray-400">{desc}</p>
                    </div>
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      enabled ? "bg-green-100 text-green-700" : "bg-yellow-100 text-yellow-700"
                    }`}>{enabled ? "Active" : "Configure"}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Backup & DR */}
            <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
              <h3 className="font-semibold text-gray-800 mb-3">Backup & Disaster Recovery</h3>
              <div className="space-y-3 text-sm">
                {[
                  ["Daily Backups", "2:00 AM UTC, pg_dump compressed", true],
                  ["Retention", "90 days (configurable)", true],
                  ["Cloud Upload", "S3-compatible storage", false],
                  ["Integrity Check", "SHA-256 checksum verification", true],
                  ["Point-in-Time Recovery", "PostgreSQL WAL archiving", false],
                ].map(([label, desc, enabled]) => (
                  <div key={label} className="flex items-center justify-between">
                    <div>
                      <p className="font-medium text-gray-700">{label}</p>
                      <p className="text-xs text-gray-400">{desc}</p>
                    </div>
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      enabled ? "bg-green-100 text-green-700" : "bg-yellow-100 text-yellow-700"
                    }`}>{enabled ? "Active" : "Configure"}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Rate Limiting */}
            <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
              <h3 className="font-semibold text-gray-800 mb-3">API Rate Limiting</h3>
              <div className="space-y-3 text-sm">
                {[
                  ["General API", "200 req/min per IP"],
                  ["Login Endpoint", "10 req/min per IP"],
                  ["File Upload", "20 req/min per IP"],
                  ["Report Generation", "10 req/min per IP"],
                  ["ECM Generation", "10 req/min per IP"],
                ].map(([endpoint, limit]) => (
                  <div key={endpoint} className="flex items-center justify-between">
                    <span className="text-gray-700">{endpoint}</span>
                    <span className="text-xs font-mono text-gray-500">{limit}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Performance */}
            <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
              <h3 className="font-semibold text-gray-800 mb-3">Performance Optimization</h3>
              <div className="space-y-3 text-sm">
                {[
                  ["API Replicas", "2 (load balanced)"],
                  ["DB Pool Size", "20 connections + 40 overflow"],
                  ["Worker Concurrency", "8 Celery workers"],
                  ["Redis Cache", "512 MB, LRU eviction"],
                  ["Max Query Time", "30s statement timeout"],
                  ["Target Capacity", "30+ concurrent fellows, 6+ GridHack teams"],
                ].map(([setting, value]) => (
                  <div key={setting} className="flex items-center justify-between">
                    <span className="text-gray-700">{setting}</span>
                    <span className="text-xs font-mono text-gray-500">{value}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* SOC 2 Compliance Checklist */}
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
            <h3 className="font-semibold text-gray-800 mb-4">SOC 2 Type II Compliance Pathway</h3>
            <div className="grid grid-cols-2 lg:grid-cols-3 gap-3">
              {[
                { control: "CC6.1 — Logical Access", status: "implemented", detail: "RBAC with 6 roles + tenant isolation" },
                { control: "CC6.2 — Authentication", status: "implemented", detail: "JWT + bcrypt + MFA (TOTP)" },
                { control: "CC6.3 — Authorization", status: "implemented", detail: "Permission matrix per role per resource" },
                { control: "CC6.6 — Encryption", status: "implemented", detail: "TLS 1.3 in transit, AES at rest" },
                { control: "CC7.1 — Monitoring", status: "implemented", detail: "Structured logging + security audit trail" },
                { control: "CC7.2 — Incident Detection", status: "implemented", detail: "Failed login alerting + account lockout" },
                { control: "CC8.1 — Change Management", status: "implemented", detail: "CI/CD pipeline with security scans" },
                { control: "CC9.1 — Risk Assessment", status: "partial", detail: "Data versioning + provenance tracking" },
                { control: "A1.2 — Backup/Recovery", status: "implemented", detail: "Daily encrypted backups, 90-day retention" },
              ].map(({ control, status, detail }) => (
                <div key={control} className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center justify-between mb-1">
                    <p className="font-medium text-gray-800 text-xs">{control}</p>
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      status === "implemented" ? "bg-green-100 text-green-700" : "bg-yellow-100 text-yellow-700"
                    }`}>{status}</span>
                  </div>
                  <p className="text-xs text-gray-500">{detail}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
