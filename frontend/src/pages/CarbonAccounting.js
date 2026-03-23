import React, { useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer, Cell } from "recharts";

const SCOPE_COLORS = { scope1: "#ef4444", scope2_location: "#f97316", scope2_market: "#eab308" };

const EGRID_REGIONS = [
  { code: "RFCE", name: "RFC East (Mid-Atlantic / Maryland)" },
  { code: "RFCM", name: "RFC Michigan" },
  { code: "RFCW", name: "RFC West" },
  { code: "SRSO", name: "SERC South" },
  { code: "MROW", name: "MRO West" },
  { code: "CAMX", name: "California" },
  { code: "ERCT", name: "ERCOT (Texas)" },
  { code: "ISNE", name: "ISO New England" },
  { code: "NYCW", name: "New York City" },
];

const EF_TABLE = {
  RFCE: 600.1, RFCM: 890.5, RFCW: 847.2, SRSO: 729.4,
  MROW: 858.6, CAMX: 441.0, ERCT: 866.2, ISNE: 462.3, NYCW: 525.8,
};

function calcScope1(ng, fo, diesel) {
  return {
    ng: ng * 5.307 / 1000,
    fo: fo * 10.227 / 1000,
    diesel: diesel * 10.21 / 1000,
    total: (ng * 5.307 + fo * 10.227 + diesel * 10.21) / 1000,
  };
}

function calcScope2Location(kwh, region) {
  const ef = EF_TABLE[region] || 854.3;
  const kgPerKwh = ef * 0.453592 / 1000;
  return { kwh, ef_lb_mwh: ef, co2e: kwh * kgPerKwh / 1000 };
}

export default function CarbonAccounting() {
  const [inputs, setInputs] = useState({
    electricity_kwh: 850000,
    natural_gas_therms: 12000,
    fuel_oil_gallons: 0,
    diesel_gallons: 400,
    egrid_region: "RFCE",
    rec_pct: 0,
    gfa_sqft: 100000,
  });
  const [result, setResult] = useState(null);

  function calculate() {
    const s1 = calcScope1(inputs.natural_gas_therms, inputs.fuel_oil_gallons, inputs.diesel_gallons);
    const s2 = calcScope2Location(inputs.electricity_kwh, inputs.egrid_region);
    const s2mkt = s2.co2e * (1 - inputs.rec_pct / 100);
    const totalLoc = s1.total + s2.co2e;
    const totalMkt = s1.total + s2mkt;
    const intensity = totalLoc / (inputs.gfa_sqft * 0.0929) * 1000;
    setResult({
      scope1: s1,
      scope2_location: { ...s2 },
      scope2_market: { co2e: s2mkt },
      total_location: totalLoc,
      total_market: totalMkt,
      intensity_kgco2e_sqft: totalLoc / inputs.gfa_sqft * 1000,
      intensity_kgco2e_sqm: intensity,
      egrid_ef: EF_TABLE[inputs.egrid_region] || 854.3,
    });
  }

  const chartData = result ? [
    { name: "Scope 1", value: parseFloat(result.scope1.total.toFixed(2)), fill: SCOPE_COLORS.scope1 },
    { name: "Scope 2 (Location)", value: parseFloat(result.scope2_location.co2e.toFixed(2)), fill: SCOPE_COLORS.scope2_location },
    { name: "Scope 2 (Market)", value: parseFloat(result.scope2_market.co2e.toFixed(2)), fill: SCOPE_COLORS.scope2_market },
  ] : [];

  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Scope 1 & 2 Carbon Accounting</h1>
        <p className="text-gray-500">GHG Protocol Corporate Standard | EPA eGRID 2022 | GRI 305-1/305-2</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Panel */}
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
          <h2 className="font-semibold text-gray-800 mb-4">Energy Inputs</h2>
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">
                EPA eGRID Subregion
              </label>
              <select
                value={inputs.egrid_region}
                onChange={(e) => setInputs((p) => ({ ...p, egrid_region: e.target.value }))}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
              >
                {EGRID_REGIONS.map((r) => (
                  <option key={r.code} value={r.code}>{r.name} ({r.code})</option>
                ))}
              </select>
              <p className="text-xs text-gray-400 mt-1">
                Emission factor: {EF_TABLE[inputs.egrid_region] || 854.3} lb CO2e/MWh (eGRID 2022)
              </p>
            </div>
            {[
              { key: "electricity_kwh", label: "Purchased Electricity (kWh)", scope: "Scope 2" },
              { key: "natural_gas_therms", label: "Natural Gas (therms)", scope: "Scope 1" },
              { key: "fuel_oil_gallons", label: "Fuel Oil No. 2 (gallons)", scope: "Scope 1" },
              { key: "diesel_gallons", label: "Emergency Diesel (gallons)", scope: "Scope 1" },
              { key: "rec_pct", label: "Renewable Energy Credits (%)", scope: "Scope 2 Market" },
              { key: "gfa_sqft", label: "Gross Floor Area (sqft)", scope: "Intensity" },
            ].map(({ key, label, scope }) => (
              <div key={key}>
                <label className="block text-xs font-medium text-gray-600 mb-1">
                  {label}
                  <span className="ml-2 px-1.5 py-0.5 bg-gray-100 text-gray-500 rounded text-xs">{scope}</span>
                </label>
                <input
                  type="number"
                  value={inputs[key]}
                  onChange={(e) => setInputs((p) => ({ ...p, [key]: parseFloat(e.target.value) || 0 }))}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-green-500 focus:border-transparent"
                />
              </div>
            ))}
            <button
              onClick={calculate}
              className="w-full py-2.5 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700"
            >
              Calculate Carbon Footprint
            </button>
          </div>
        </div>

        {/* Results Panel */}
        <div className="space-y-4">
          {result ? (
            <>
              {/* Summary Cards */}
              <div className="grid grid-cols-2 gap-3">
                {[
                  { label: "Scope 1 Total", value: result.scope1.total.toFixed(2), unit: "mtCO2e", color: "red" },
                  { label: "Scope 2 (Location)", value: result.scope2_location.co2e.toFixed(2), unit: "mtCO2e", color: "orange" },
                  { label: "Total (Location)", value: result.total_location.toFixed(2), unit: "mtCO2e", color: "green" },
                  { label: "Carbon Intensity", value: result.intensity_kgco2e_sqft.toFixed(2), unit: "kgCO2e/sqft", color: "blue" },
                ].map(({ label, value, unit, color }) => (
                  <div key={label} className={`p-4 bg-white rounded-xl border border-gray-100 shadow-sm`}>
                    <p className="text-xs text-gray-500">{label}</p>
                    <p className={`text-xl font-bold text-${color}-600 mt-1`}>{value}</p>
                    <p className="text-xs text-gray-400">{unit}</p>
                  </div>
                ))}
              </div>

              {/* Chart */}
              <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
                <h3 className="font-medium text-gray-700 mb-3 text-sm">Emissions Breakdown (mtCO2e)</h3>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={chartData} layout="vertical">
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={110} />
                    <Tooltip formatter={(v) => [`${v} mtCO2e`]} />
                    <Bar dataKey="value" radius={4}>
                      {chartData.map((entry) => (
                        <Cell key={entry.name} fill={entry.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Methodology */}
              <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
                <h3 className="font-medium text-gray-700 mb-3 text-sm">GRI Report Data</h3>
                <div className="text-xs space-y-1.5 text-gray-600">
                  <div className="flex justify-between">
                    <span className="font-medium text-gray-700">GRI 305-1 (Scope 1)</span>
                    <span>{result.scope1.total.toFixed(2)} mtCO2e</span>
                  </div>
                  <div className="pl-4 space-y-1 text-gray-500">
                    <div className="flex justify-between"><span>Natural Gas</span><span>{result.scope1.ng.toFixed(2)}</span></div>
                    <div className="flex justify-between"><span>Fuel Oil</span><span>{result.scope1.fo.toFixed(2)}</span></div>
                    <div className="flex justify-between"><span>Diesel Gen.</span><span>{result.scope1.diesel.toFixed(2)}</span></div>
                  </div>
                  <div className="flex justify-between pt-1 border-t">
                    <span className="font-medium text-gray-700">GRI 305-2 (Scope 2 Location)</span>
                    <span>{result.scope2_location.co2e.toFixed(2)} mtCO2e</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="font-medium text-gray-700">GRI 305-2 (Scope 2 Market)</span>
                    <span>{result.scope2_market.co2e.toFixed(2)} mtCO2e</span>
                  </div>
                  <div className="flex justify-between pt-1 border-t">
                    <span className="font-medium text-gray-700">GRI 305-4 Intensity</span>
                    <span>{result.intensity_kgco2e_sqft.toFixed(2)} kgCO2e/sqft</span>
                  </div>
                </div>
                <p className="text-xs text-gray-400 mt-3">
                  eGRID {inputs.egrid_region}: {result.egrid_ef} lb CO2e/MWh |
                  GHG Protocol Corporate Standard (2015) |
                  Emission factors: EPA GHG Emission Factors Hub 2023
                </p>
              </div>
            </>
          ) : (
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-12 flex flex-col items-center justify-center text-gray-400">
              <span className="text-5xl mb-3">🌱</span>
              <p className="font-medium">Enter energy data and click Calculate</p>
              <p className="text-sm mt-1">GHG Protocol Scope 1 & 2 analysis will appear here</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
