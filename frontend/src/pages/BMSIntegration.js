import React, { useState } from "react";

const PROTOCOLS = [
  { id: "bacnet", name: "BACnet/IP", icon: "🔵", port: 47808, std: "ASHRAE 135-2020" },
  { id: "modbus", name: "Modbus TCP", icon: "🟡", port: 502, std: "Modbus App Protocol v1.1b" },
  { id: "lonworks", name: "LonWorks", icon: "🟠", port: null, std: "ISO/IEC 14908", beta: true },
];

const SAMPLE_CONNECTIONS = [
  { id: "1", name: "Main Chiller Plant (BACnet)", protocol: "bacnet", host: "192.168.1.100", port: 47808, status: "live", last_poll: "2 min ago", points: 12 },
  { id: "2", name: "Electrical Submeters (Modbus)", protocol: "modbus", host: "192.168.1.101", port: 502, status: "live", last_poll: "5 min ago", points: 6 },
  { id: "3", name: "Boiler Room (BACnet)", protocol: "bacnet", host: "192.168.1.102", port: 47808, status: "error", last_poll: "3h ago", points: 8 },
];

export default function BMSIntegration() {
  const [showAddForm, setShowAddForm] = useState(false);
  const [selectedProtocol, setSelectedProtocol] = useState("modbus");

  return (
    <div className="p-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">BMS Integration Layer</h1>
          <p className="text-gray-500">Read-only integration with BACnet/IP, Modbus TCP, and LonWorks protocols</p>
        </div>
        <button
          onClick={() => setShowAddForm(!showAddForm)}
          className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700"
        >
          + Add Connection
        </button>
      </div>

      {/* Read-only notice */}
      <div className="mb-5 flex items-center gap-3 px-4 py-3 bg-blue-50 border border-blue-100 rounded-lg text-sm text-blue-700">
        <span>🔒</span>
        <span>
          <strong>Read-only mode:</strong> All BMS connections are read-only. No write or control commands are sent to BMS systems.
          This matches the E360 integration model for safe, non-disruptive monitoring.
        </span>
      </div>

      {/* Protocol Cards */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        {PROTOCOLS.map((p) => (
          <div key={p.id} className="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
            <div className="flex items-center gap-2 mb-2">
              <span className="text-xl">{p.icon}</span>
              <h3 className="font-semibold text-gray-800">{p.name}</h3>
              {p.beta && <span className="px-1.5 py-0.5 bg-orange-50 text-orange-600 rounded text-xs">Beta</span>}
            </div>
            <p className="text-xs text-gray-500 mb-1">{p.std}</p>
            {p.port && <p className="text-xs text-gray-400">Default port: {p.port}</p>}
          </div>
        ))}
      </div>

      {/* Add Connection Form */}
      {showAddForm && (
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6 mb-6">
          <h2 className="font-semibold text-gray-800 mb-4">Add BMS Connection</h2>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Protocol</label>
              <select
                value={selectedProtocol}
                onChange={(e) => setSelectedProtocol(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
              >
                {PROTOCOLS.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Display Name</label>
              <input className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm" placeholder="e.g. Main AHU BACnet" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Host / IP Address</label>
              <input className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm" placeholder="192.168.1.100" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Port</label>
              <input className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
                defaultValue={PROTOCOLS.find(p => p.id === selectedProtocol)?.port || ""} />
            </div>
            {selectedProtocol === "bacnet" && (
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">BACnet Device Instance</label>
                <input className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm" placeholder="100001" />
              </div>
            )}
            {selectedProtocol === "modbus" && (
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Modbus Unit ID</label>
                <input className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm" defaultValue="1" />
              </div>
            )}
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Poll Interval</label>
              <select className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm">
                <option value="60">Every 1 minute</option>
                <option value="300" selected>Every 5 minutes</option>
                <option value="900">Every 15 minutes</option>
                <option value="3600">Every hour</option>
              </select>
            </div>
          </div>
          <div className="flex gap-3 mt-4">
            <button className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700">
              Test Connection
            </button>
            <button className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700">
              Save Connection
            </button>
            <button onClick={() => setShowAddForm(false)} className="px-4 py-2 border border-gray-300 text-gray-600 rounded-lg text-sm">
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Active Connections */}
      <div className="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden">
        <div className="px-6 py-4 bg-gray-50 border-b border-gray-100 flex items-center justify-between">
          <h2 className="font-semibold text-gray-800">Active Connections</h2>
          <span className="text-xs text-gray-500">
            {SAMPLE_CONNECTIONS.filter(c => c.status === "live").length} of {SAMPLE_CONNECTIONS.length} live
          </span>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-gray-500 uppercase tracking-wide border-b border-gray-50">
              <th className="px-6 py-3">Connection</th>
              <th className="px-6 py-3">Protocol</th>
              <th className="px-6 py-3">Host</th>
              <th className="px-6 py-3">Data Points</th>
              <th className="px-6 py-3">Last Poll</th>
              <th className="px-6 py-3">Status</th>
              <th className="px-6 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {SAMPLE_CONNECTIONS.map((conn) => (
              <tr key={conn.id} className="border-b border-gray-50 hover:bg-gray-50">
                <td className="px-6 py-3 font-medium text-gray-800">{conn.name}</td>
                <td className="px-6 py-3 text-gray-600 uppercase text-xs">{conn.protocol}</td>
                <td className="px-6 py-3 font-mono text-gray-600 text-xs">{conn.host}:{conn.port}</td>
                <td className="px-6 py-3 text-gray-600">{conn.points} points</td>
                <td className="px-6 py-3 text-gray-500">{conn.last_poll}</td>
                <td className="px-6 py-3">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                    conn.status === "live" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"
                  }`}>
                    {conn.status === "live" ? "● LIVE" : "● ERROR"}
                  </span>
                </td>
                <td className="px-6 py-3">
                  <div className="flex gap-2">
                    <button className="text-xs text-blue-600 hover:underline">Poll Now</button>
                    <button className="text-xs text-gray-400 hover:underline">Test</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
