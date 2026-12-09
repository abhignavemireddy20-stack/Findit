import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  Calendar,
  CheckCircle2,
  MapPin,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import { api } from "../api";
import { AiModeBadge, StatusBadge } from "../components/StatusBadge";

function ScoreBar({ label, weight, value, color }) {
  return (
    <div>
      <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
        <span>
          {label} <span className="text-slate-400">({weight})</span>
        </span>
        <span>{value}%</span>
      </div>
      <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
        <div className={`h-full rounded-full ${color} transition-all duration-500`} style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}

export function MatchesPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [matches, setMatches] = useState([]);
  const [selected, setSelected] = useState(null);
  const [filterClass, setFilterClass] = useState("All");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    try {
      const list = await api.getMatches({ classification: filterClass });
      setMatches(list);
      if (id) {
        const found = list.find((m) => String(m.id) === String(id)) || (await api.getMatch(id));
        setSelected(found);
      } else {
        setSelected(null);
      }
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [id, filterClass]);

  const handleDecision = async (matchId, decision) => {
    setBusy(true);
    try {
      const updated = await api.decideMatch(matchId, decision);
      setSelected(updated);
      setMatches((prev) => prev.map((m) => (m.id === updated.id ? updated : m)));
    } finally {
      setBusy(false);
    }
  };

  if (id && selected) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        <button
          onClick={() => navigate("/matches")}
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to All Matches
        </button>

        <div className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 sm:p-8 space-y-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-slate-100">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Match #{selected.id}</span>
                <StatusBadge label={selected.classification} />
                <StatusBadge label={selected.status} />
                <AiModeBadge mode={selected.ai_mode} />
              </div>
              <h1 className="text-2xl font-extrabold text-slate-900 mt-2">
                {selected.lost_item.item_name} ↔ {selected.found_item.item_name}
              </h1>
            </div>

            <div className="text-left md:text-right">
              <div className="text-4xl font-extrabold text-[#4338CA]">{selected.overall_confidence}%</div>
              <div className="text-xs font-semibold text-slate-500">Overall Match Confidence</div>
            </div>
          </div>

          {/* Side-by-Side Comparison */}
          <div className="grid md:grid-cols-2 gap-6">
            <div className="rounded-2xl border border-indigo-200 bg-indigo-50/30 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[#4338CA]">Lost Item Report</span>
                <span className="text-xs font-medium text-slate-500">By {selected.lost_item.owner_alias}</span>
              </div>
              {selected.lost_item.image_url ? (
                <img
                  src={selected.lost_item.image_url}
                  alt={selected.lost_item.item_name}
                  className="w-full h-48 object-contain rounded-xl bg-white border border-slate-200/70"
                />
              ) : (
                <div className="w-full h-48 rounded-xl bg-slate-100 flex items-center justify-center text-xs text-slate-400">
                  No image uploaded
                </div>
              )}
              <h3 className="font-bold text-slate-900">{selected.lost_item.item_name}</h3>
              <p className="text-sm text-slate-600">{selected.lost_item.description}</p>
              <div className="text-xs text-slate-500 space-y-1 pt-2 border-t border-indigo-100">
                <div className="flex items-center gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-indigo-500" />
                  {selected.lost_item.location_name}
                </div>
                <div className="flex items-center gap-1.5">
                  <Calendar className="w-3.5 h-3.5 text-indigo-500" />
                  Lost: {new Date(selected.lost_item.lost_at).toLocaleString()}
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-teal-200 bg-teal-50/30 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-teal-700">Found Item Report</span>
                <span className="text-xs font-medium text-slate-500">By {selected.found_item.finder_alias}</span>
              </div>
              {selected.found_item.image_url ? (
                <img
                  src={selected.found_item.image_url}
                  alt={selected.found_item.item_name}
                  className="w-full h-48 object-contain rounded-xl bg-white border border-slate-200/70"
                />
              ) : (
                <div className="w-full h-48 rounded-xl bg-slate-100 flex items-center justify-center text-xs text-slate-400">
                  No image uploaded
                </div>
              )}
              <h3 className="font-bold text-slate-900">{selected.found_item.item_name}</h3>
              <p className="text-sm text-slate-600">{selected.found_item.description}</p>
              <div className="text-xs text-slate-600 bg-white/80 rounded-xl p-2.5 border border-teal-100">
                <strong>Visible Features:</strong> {selected.found_item.distinctive_features}
              </div>
              <div className="text-xs text-slate-500 space-y-1 pt-2 border-t border-teal-100">
                <div className="flex items-center gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-teal-600" />
                  {selected.found_item.location_name} ({selected.distance_km} km apart)
                </div>
                <div className="flex items-center gap-1.5">
                  <Calendar className="w-3.5 h-3.5 text-teal-600" />
                  Found: {new Date(selected.found_item.found_at).toLocaleString()}
                </div>
              </div>
            </div>
          </div>

          {/* 5 Weighted Sub-Scores */}
          <div className="rounded-2xl bg-slate-50 border border-slate-200/80 p-5 space-y-4">
            <h3 className="font-bold text-slate-900 text-sm">Multi-Modal Matching Breakdown</h3>
            <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
              <ScoreBar label="Image Similarity" weight="30%" value={selected.image_similarity} color="bg-[#4338CA]" />
              <ScoreBar label="Description" weight="30%" value={selected.description_similarity} color="bg-[#2563EB]" />
              <ScoreBar label="Location" weight="20%" value={selected.location_similarity} color="bg-[#14B8A6]" />
              <ScoreBar label="Timestamp" weight="10%" value={selected.timestamp_similarity} color="bg-emerald-500" />
              <ScoreBar label="Category" weight="10%" value={selected.category_similarity} color="bg-violet-500" />
            </div>
            <p className="text-xs text-slate-600 pt-2 border-t border-slate-200/70">{selected.ai_reasoning}</p>
          </div>

          {/* Important Security Notice */}
          <div className="rounded-2xl bg-amber-50 border border-amber-200 p-4 flex items-start gap-3 text-xs text-amber-900">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <strong>Similarity is not proof of ownership.</strong> Before releasing any item or revealing private contact info, the claimant must pass Agent 3&apos;s protected ownership verification questions.
            </div>
          </div>

          {/* Actions */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <div className="flex flex-wrap gap-2">
              <button
                disabled={busy}
                onClick={() => handleDecision(selected.id, "accept")}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-xs font-bold border border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100 transition"
              >
                <CheckCircle2 className="w-4 h-4" />
                Accept Candidate
              </button>
              <button
                disabled={busy}
                onClick={() => handleDecision(selected.id, "reject")}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-xs font-bold border border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100 transition"
              >
                <XCircle className="w-4 h-4" />
                Reject Match
              </button>
            </div>

            <Link
              to={`/verify/${selected.id}`}
              className="inline-flex items-center gap-2 px-6 py-3 rounded-2xl text-sm font-bold text-white gradient-primary shadow-glow hover:opacity-95 transition"
            >
              <ShieldCheck className="w-4 h-4" />
              Start Ownership Verification
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-[#4338CA]" />
            AI Match Results
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Weighted comparisons across image features, semantics, proximity, timestamps, and categories.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5 bg-white p-1.5 rounded-2xl border border-slate-200">
          {["All", "Strong Match", "Possible Match", "Low Confidence"].map((cls) => (
            <button
              key={cls}
              onClick={() => setFilterClass(cls)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold transition ${
                filterClass === cls ? "bg-[#4338CA] text-white" : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {cls}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="grid md:grid-cols-2 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-56 rounded-2xl bg-slate-200/70 animate-pulse" />
          ))}
        </div>
      ) : matches.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-12 text-center space-y-3">
          <p className="text-slate-600 font-medium">No matches found for filter &quot;{filterClass}&quot;.</p>
          <Link to="/report-lost" className="inline-block px-4 py-2 rounded-xl text-sm font-bold text-white bg-[#4338CA]">
            Submit a New Report
          </Link>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-6">
          {matches.map((m) => (
            <div key={m.id} className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 space-y-4 flex flex-col justify-between">
              <div className="space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge label={m.classification} />
                    <StatusBadge label={m.status} />
                  </div>
                  <div className="text-2xl font-extrabold text-[#4338CA]">{m.overall_confidence}%</div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-xl bg-slate-50 p-3 border border-slate-200/60">
                    <div className="text-[10px] font-bold uppercase text-indigo-600 mb-1">Lost</div>
                    {m.lost_item.image_url && (
                      <img src={m.lost_item.image_url} alt={m.lost_item.item_name} className="w-full h-24 object-contain rounded-lg bg-white mb-2" />
                    )}
                    <div className="font-bold text-xs text-slate-900 line-clamp-1">{m.lost_item.item_name}</div>
                    <div className="text-[11px] text-slate-500 line-clamp-1">{m.lost_item.location_name}</div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3 border border-slate-200/60">
                    <div className="text-[10px] font-bold uppercase text-teal-700 mb-1">Found</div>
                    {m.found_item.image_url && (
                      <img src={m.found_item.image_url} alt={m.found_item.item_name} className="w-full h-24 object-contain rounded-lg bg-white mb-2" />
                    )}
                    <div className="font-bold text-xs text-slate-900 line-clamp-1">{m.found_item.item_name}</div>
                    <div className="text-[11px] text-slate-500 line-clamp-1">{m.found_item.location_name}</div>
                  </div>
                </div>

                <div className="grid grid-cols-5 gap-2 text-center text-[11px]">
                  {[
                    ["Img", m.image_similarity],
                    ["Desc", m.description_similarity],
                    ["Geo", m.location_similarity],
                    ["Time", m.timestamp_similarity],
                    ["Cat", m.category_similarity],
                  ].map(([k, v]) => (
                    <div key={k} className="rounded-lg bg-slate-50 py-1.5 border border-slate-200/60">
                      <div className="text-slate-400 font-semibold">{k}</div>
                      <div className="font-bold text-slate-800">{v}%</div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-100">
                <Link
                  to={`/matches/${m.id}`}
                  className="px-3.5 py-2 rounded-xl text-xs font-bold text-slate-700 bg-slate-100 hover:bg-slate-200 transition"
                >
                  Full Breakdown
                </Link>
                <Link
                  to={`/verify/${m.id}`}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold text-white bg-[#4338CA] hover:bg-indigo-800 transition"
                >
                  <ShieldCheck className="w-3.5 h-3.5" />
                  Start Ownership Verification
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
