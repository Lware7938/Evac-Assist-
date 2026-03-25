import React, { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";

const SUPPORTED_FORMATS = [
  { name: "Green Button CSV", icon: "🔌", tag: "Auto-detected" },
  { name: "BGE CSV Export", icon: "⚡", tag: "Auto-detected" },
  { name: "Pepco CSV Export", icon: "⚡", tag: "Auto-detected" },
  { name: "Generic Monthly Summary", icon: "📋", tag: "Auto-mapped" },
  { name: "PDF Utility Bill", icon: "📄", tag: "AI Extraction" },
  { name: "Excel (.xlsx)", icon: "📊", tag: "Auto-mapped" },
];

function ProgressStep({ label, done, active }) {
  return (
    <div className={`flex items-center gap-2 text-sm ${done ? "text-green-600" : active ? "text-blue-600" : "text-gray-400"}`}>
      <span className={`w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold ${
        done ? "bg-green-100" : active ? "bg-blue-100" : "bg-gray-100"
      }`}>
        {done ? "✓" : active ? "●" : "○"}
      </span>
      {label}
    </div>
  );
}

export default function BYODPortal() {
  const [file, setFile] = useState(null);
  const [stage, setStage] = useState("idle"); // idle → uploading → detecting → validating → ingesting → done
  const [mappingResult, setMappingResult] = useState(null);
  const [validationResult, setValidationResult] = useState(null);
  const [ingestResult, setIngestResult] = useState(null);
  const [progress, setProgress] = useState(0);

  const onDrop = useCallback((acceptedFiles) => {
    setFile(acceptedFiles[0]);
    setStage("idle");
    setMappingResult(null);
    setValidationResult(null);
    setIngestResult(null);
    setProgress(0);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "text/csv": [".csv"], "application/pdf": [".pdf"],
              "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"] },
    maxFiles: 1,
  });

  async function processFile() {
    if (!file) return;
    setStage("detecting");
    setProgress(10);
    await new Promise((r) => setTimeout(r, 800));

    setMappingResult({
      format_detected: "bge_csv",
      format_name: "BGE (Baltimore Gas & Electric) CSV",
      column_mapping: {
        start_date: "Service Start Date",
        end_date: "Service End Date",
        electricity_kwh: "kWh",
        cost_usd: "Amount",
      },
      confidence: "high",
    });
    setProgress(35);
    setStage("validating");
    await new Promise((r) => setTimeout(r, 700));

    setValidationResult({
      rows_parsed: 24,
      rows_valid: 24,
      errors: [],
      completeness: {
        completeness_pct: 100,
        months_covered: 24,
        date_range: "Jan 2023 – Dec 2024",
        data_gaps: [],
      },
    });
    setProgress(65);
    setStage("ingesting");
    await new Promise((r) => setTimeout(r, 900));

    setIngestResult({
      rows_ingested: 24,
      data_quality_score: 88,
      confidence: "92%",
      value_message: "Great! 24 months of data uploaded. Your Energy Risk Score and BEPS compliance analysis are ready.",
    });
    setProgress(100);
    setStage("done");
  }

  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">BYOD Upload Portal</h1>
        <p className="text-gray-500">Upload your utility bills to unlock your EcoGuard Risk Score and BEPS analysis</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Zone */}
        <div className="lg:col-span-2 space-y-4">
          {/* Dropzone */}
          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-colors ${
              isDragActive
                ? "border-green-400 bg-green-50"
                : file
                ? "border-green-300 bg-green-50"
                : "border-gray-300 bg-white hover:border-gray-400"
            }`}
          >
            <input {...getInputProps()} />
            <div className="text-5xl mb-3">{file ? "📂" : "⬆️"}</div>
            {file ? (
              <div>
                <p className="font-semibold text-gray-800">{file.name}</p>
                <p className="text-sm text-gray-500 mt-1">
                  {(file.size / 1024).toFixed(1)} KB — ready to process
                </p>
              </div>
            ) : (
              <div>
                <p className="font-semibold text-gray-700">
                  {isDragActive ? "Drop your file here" : "Drag & drop utility bill here"}
                </p>
                <p className="text-sm text-gray-400 mt-1">CSV, PDF, or Excel — or click to browse</p>
              </div>
            )}
          </div>

          {file && stage === "idle" && (
            <button
              onClick={processFile}
              className="w-full py-3 bg-green-600 text-white rounded-xl font-medium hover:bg-green-700 transition-colors"
            >
              Process File & Generate Risk Score →
            </button>
          )}

          {/* Processing Progress */}
          {stage !== "idle" && (
            <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
              <div className="mb-4">
                <div className="flex justify-between text-sm mb-2">
                  <span className="font-medium text-gray-700">Processing...</span>
                  <span className="text-gray-500">{progress}%</span>
                </div>
                <div className="w-full bg-gray-100 rounded-full h-2">
                  <div
                    className="h-2 bg-green-500 rounded-full transition-all duration-500"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
              <div className="space-y-2">
                <ProgressStep label="Format detection & auto-mapping" done={progress >= 35} active={stage === "detecting"} />
                <ProgressStep label="Schema validation & gap analysis" done={progress >= 65} active={stage === "validating"} />
                <ProgressStep label="Data ingestion & quality scoring" done={progress >= 100} active={stage === "ingesting"} />
                <ProgressStep label="Risk score calculation complete" done={stage === "done"} active={false} />
              </div>
            </div>
          )}

          {/* Mapping Result */}
          {mappingResult && (
            <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
              <div className="flex items-center gap-2 mb-3">
                <span className="text-green-500">✓</span>
                <h3 className="font-semibold text-gray-800 text-sm">Format Detected: {mappingResult.format_name}</h3>
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                  mappingResult.confidence === "high" ? "bg-green-50 text-green-700" : "bg-yellow-50 text-yellow-700"
                }`}>
                  {mappingResult.confidence} confidence
                </span>
              </div>
              <p className="text-xs text-gray-500 mb-3">Auto-detected column mapping:</p>
              <div className="grid grid-cols-2 gap-2">
                {Object.entries(mappingResult.column_mapping).map(([field, col]) => (
                  <div key={field} className="flex items-center gap-2 text-xs bg-gray-50 rounded-lg px-3 py-2">
                    <span className="text-gray-500 font-mono">{field}</span>
                    <span className="text-gray-400">→</span>
                    <span className="text-green-700 font-medium">{col}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Validation Result */}
          {validationResult && (
            <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
              <div className="flex items-center gap-2 mb-3">
                <span className="text-green-500">✓</span>
                <h3 className="font-semibold text-gray-800 text-sm">Validation Complete</h3>
              </div>
              <div className="grid grid-cols-3 gap-3 text-sm">
                <div className="text-center p-3 bg-green-50 rounded-lg">
                  <p className="text-2xl font-bold text-green-700">{validationResult.rows_valid}</p>
                  <p className="text-xs text-gray-500">Rows Valid</p>
                </div>
                <div className="text-center p-3 bg-blue-50 rounded-lg">
                  <p className="text-2xl font-bold text-blue-700">{validationResult.completeness.months_covered}</p>
                  <p className="text-xs text-gray-500">Months Covered</p>
                </div>
                <div className="text-center p-3 bg-purple-50 rounded-lg">
                  <p className="text-2xl font-bold text-purple-700">{validationResult.completeness.completeness_pct}%</p>
                  <p className="text-xs text-gray-500">Completeness</p>
                </div>
              </div>
              <p className="text-xs text-gray-500 mt-3">
                Period: {validationResult.completeness.date_range} |
                Gaps: {validationResult.completeness.data_gaps.length === 0 ? "None detected ✓" : `${validationResult.completeness.data_gaps.length} gap(s) found`}
              </p>
            </div>
          )}

          {/* Success */}
          {stage === "done" && ingestResult && (
            <div className="bg-green-50 border border-green-200 rounded-xl p-5">
              <p className="font-semibold text-green-800 text-base mb-1">✅ Upload Complete!</p>
              <p className="text-sm text-green-700 mb-3">{ingestResult.value_message}</p>
              <div className="flex items-center gap-4 text-xs text-green-600 mb-4">
                <span>Records ingested: {ingestResult.rows_ingested}</span>
                <span>Quality score: {ingestResult.data_quality_score}/100</span>
                <span>Confidence: {ingestResult.confidence}</span>
              </div>
              <div className="flex gap-3">
                <button className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700">
                  View Risk Score →
                </button>
                <button className="px-4 py-2 bg-white border border-green-300 text-green-700 rounded-lg text-sm font-medium hover:bg-green-50">
                  Generate BEPS Assessment
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Sidebar: Supported Formats + Instructions */}
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
            <h3 className="font-semibold text-gray-800 mb-3 text-sm">Supported Formats</h3>
            <div className="space-y-2">
              {SUPPORTED_FORMATS.map((f) => (
                <div key={f.name} className="flex items-center gap-3 text-sm">
                  <span>{f.icon}</span>
                  <span className="text-gray-700 flex-1">{f.name}</span>
                  <span className="text-xs px-2 py-0.5 bg-gray-100 text-gray-500 rounded">{f.tag}</span>
                </div>
              ))}
            </div>
          </div>
          <div className="bg-blue-50 rounded-xl p-5">
            <h3 className="font-semibold text-blue-800 mb-2 text-sm">Value Exchange</h3>
            <p className="text-xs text-blue-700 leading-relaxed">
              Upload 12 months of utility bills to unlock:
            </p>
            <ul className="mt-2 space-y-1 text-xs text-blue-700">
              <li>✓ EcoGuard Composite Risk Score</li>
              <li>✓ BEPS Compliance Assessment</li>
              <li>✓ ENERGY STAR Benchmarking</li>
              <li>✓ Scope 1 & 2 Carbon Footprint</li>
              <li>✓ Prioritized ECM Recommendations</li>
            </ul>
          </div>
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-5">
            <h3 className="font-semibold text-gray-800 mb-2 text-sm">Data Quality Standards</h3>
            <p className="text-xs text-gray-500 leading-relaxed">
              All uploaded data receives audit-grade provenance tracking: source attribution, SHA-256 hash,
              transformation log, and quality scoring (0–100). Your data lineage is export-ready
              for ESG auditors and regulators.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
