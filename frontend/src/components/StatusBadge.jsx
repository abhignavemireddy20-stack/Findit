import React from "react";
import { CheckCircle2, AlertTriangle, Clock, ShieldCheck, Search, Sparkles, XCircle } from "lucide-react";

const STATUS_STYLES = {
  "Strong Match": "bg-emerald-50 text-emerald-700 border-emerald-200",
  "Possible Match": "bg-blue-50 text-blue-700 border-blue-200",
  "Low Confidence": "bg-slate-100 text-slate-600 border-slate-200",
  Recovered: "bg-emerald-50 text-emerald-700 border-emerald-200",
  "Verification Successful": "bg-teal-50 text-teal-700 border-teal-200",
  "Awaiting Handover": "bg-indigo-50 text-indigo-700 border-indigo-200",
  "Verification Pending": "bg-amber-50 text-amber-700 border-amber-200",
  "Manual Review Required": "bg-rose-50 text-rose-700 border-rose-200",
  Suspicious: "bg-rose-100 text-rose-800 border-rose-300",
  "Admin Rejected": "bg-rose-50 text-rose-700 border-rose-200",
  Rejected: "bg-slate-100 text-slate-600 border-slate-200",
  "Potential Match Found": "bg-blue-50 text-blue-700 border-blue-200",
  "Analysing Report": "bg-violet-50 text-violet-700 border-violet-200",
  "Report Submitted": "bg-slate-100 text-slate-700 border-slate-200",
  Closed: "bg-slate-100 text-slate-500 border-slate-200",
  Approved: "bg-emerald-50 text-emerald-700 border-emerald-200",
};

export function StatusBadge({ label, className = "" }) {
  const style = STATUS_STYLES[label] || "bg-slate-100 text-slate-700 border-slate-200";
  let Icon = Sparkles;
  if (label === "Recovered" || label === "Approved" || label === "Verification Successful" || label === "Strong Match") {
    Icon = CheckCircle2;
  } else if (label === "Manual Review Required" || label === "Suspicious") {
    Icon = AlertTriangle;
  } else if (label === "Admin Rejected" || label === "Rejected") {
    Icon = XCircle;
  } else if (label?.includes("Verification")) {
    Icon = ShieldCheck;
  } else if (label?.includes("Pending") || label?.includes("Awaiting")) {
    Icon = Clock;
  } else if (label?.includes("Match")) {
    Icon = Search;
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${style} ${className}`}
    >
      <Icon className="w-3.5 h-3.5 shrink-0" />
      <span>{label}</span>
    </span>
  );
}

export function AiModeBadge({ mode }) {
  const isGemini = mode === "gemini";
  return (
    <span
      title={
        isGemini
          ? "Live Google Gemini API inference active"
          : "Deterministic Local Simulation Mode active (no external API key required)"
      }
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${
        isGemini
          ? "bg-indigo-50 text-indigo-700 border-indigo-200"
          : "bg-amber-50 text-amber-800 border-amber-200"
      }`}
    >
      <span className={`w-2 h-2 rounded-full ${isGemini ? "bg-indigo-600 animate-pulse" : "bg-amber-500"}`} />
      {isGemini ? "Live Gemini AI" : "Local Simulation Mode"}
    </span>
  );
}
