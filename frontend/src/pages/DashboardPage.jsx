import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity,
  Bot,
  CheckCircle2,
  Clock,
  PackageSearch,
  PlusCircle,
  SearchCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { api } from "../api";
import { useAuth } from "../context/AuthContext";
import { AiModeBadge, StatusBadge } from "../components/StatusBadge";

export default function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [myLost, setMyLost] = useState([]);
  const [myFound, setMyFound] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.getAnalytics(),
      api.getLostItems({ mine_only: true }),
      api.getFoundItems({ mine_only: true }),
    ])
      .then(([analytics, lost, found]) => {
        setData(analytics);
        setMyLost(lost);
        setMyFound(found);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-12 grid grid-cols-1 md:grid-cols-3 gap-6">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-32 rounded-2xl bg-slate-200/70 animate-pulse" />
        ))}
      </div>
    );
  }

  const m = data?.metrics || {};
  const maxCatVal = Math.max(1, ...(data?.category_stats || []).map((c) => Math.max(c.lost, c.found)));
  const maxBandVal = Math.max(1, ...(data?.confidence_bands || []).map((b) => b.count));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900">
              Welcome, {user?.name}
            </h1>
            <AiModeBadge mode={data?.ai_mode || "simulation"} />
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Monitor live AI matches, verification status, and recovery analytics across the platform.
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/report-lost"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-bold text-white bg-[#4338CA] hover:bg-indigo-800 shadow-sm transition"
          >
            <PlusCircle className="w-4 h-4" />
            Report Lost Item
          </Link>
          <Link
            to="/report-found"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-bold text-white bg-[#14B8A6] hover:bg-teal-600 shadow-sm transition"
          >
            <SearchCheck className="w-4 h-4" />
            Report Found Item
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
        {[
          { label: "Total Lost", value: m.total_lost ?? 0, icon: PackageSearch, tint: "text-indigo-600 bg-indigo-50" },
          { label: "Total Found", value: m.total_found ?? 0, icon: SearchCheck, tint: "text-blue-600 bg-blue-50" },
          { label: "AI Matches", value: m.potential_matches ?? 0, icon: Sparkles, tint: "text-violet-600 bg-violet-50" },
          { label: "Recovered", value: m.recovered_items ?? 0, icon: CheckCircle2, tint: "text-emerald-600 bg-emerald-50" },
          { label: "Pending Verif.", value: m.pending_verifications ?? 0, icon: Clock, tint: "text-amber-600 bg-amber-50" },
          { label: "Recovery Rate", value: `${m.recovery_success_rate ?? 0}%`, icon: TrendingUp, tint: "text-teal-600 bg-teal-50" },
        ].map((kpi, idx) => {
          const Icon = kpi.icon;
          return (
            <motion.div
              key={kpi.label}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.04 }}
              className="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-soft"
            >
              <div className={`w-9 h-9 rounded-xl ${kpi.tint} flex items-center justify-center mb-3`}>
                <Icon className="w-4 h-4" />
              </div>
              <div className="text-2xl font-extrabold text-slate-900">{kpi.value}</div>
              <div className="text-xs font-medium text-slate-500 mt-0.5">{kpi.label}</div>
            </motion.div>
          );
        })}
      </div>

      {/* Interactive Analytics Charts */}
      <div className="grid lg:grid-cols-12 gap-6">
        {/* Category Lost vs Found Chart */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200/80 p-6 shadow-soft space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-bold text-slate-900">Lost vs. Found by Category</h2>
              <p className="text-xs text-slate-500">Live breakdown from database reports</p>
            </div>
            <div className="flex items-center gap-3 text-xs font-semibold">
              <span className="flex items-center gap-1.5 text-slate-600">
                <span className="w-2.5 h-2.5 rounded-sm bg-[#4338CA]" /> Lost
              </span>
              <span className="flex items-center gap-1.5 text-slate-600">
                <span className="w-2.5 h-2.5 rounded-sm bg-[#14B8A6]" /> Found
              </span>
            </div>
          </div>
          <div className="space-y-3 pt-2">
            {(data?.category_stats || []).map((c) => (
              <div key={c.category} className="space-y-1">
                <div className="flex justify-between text-xs font-semibold text-slate-700">
                  <span>{c.category}</span>
                  <span className="text-slate-500">
                    {c.lost} lost / {c.found} found
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[#4338CA] transition-all duration-500"
                      style={{ width: `${(c.lost / maxCatVal) * 100}%` }}
                    />
                  </div>
                  <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[#14B8A6] transition-all duration-500"
                      style={{ width: `${(c.found / maxCatVal) * 100}%` }}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Confidence Distribution + Agent Feed */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/80 p-6 shadow-soft space-y-5">
          <div>
            <h2 className="font-bold text-slate-900">Match Confidence Distribution</h2>
            <p className="text-xs text-slate-500">Weighted 5-signal scoring tiers</p>
          </div>
          <div className="space-y-3">
            {(data?.confidence_bands || []).map((b, i) => {
              const barColor = i === 0 ? "bg-emerald-500" : i === 1 ? "bg-[#2563EB]" : "bg-slate-400";
              return (
                <div key={b.label}>
                  <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                    <span>{b.label}</span>
                    <span>{b.count} match(es)</span>
                  </div>
                  <div className="h-3 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${barColor} transition-all duration-500`}
                      style={{ width: `${(b.count / maxBandVal) * 100}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="pt-3 border-t border-slate-100 space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
              <Activity className="w-3.5 h-3.5 text-[#4338CA]" />
              Recent Autonomous Agent Executions
            </div>
            <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
              {(data?.recent_agent_activity || []).slice(0, 4).map((log) => (
                <div key={log.id} className="text-xs bg-slate-50 rounded-xl p-2.5 border border-slate-200/60">
                  <div className="flex items-center justify-between font-semibold text-slate-800">
                    <span className="flex items-center gap-1">
                      <Bot className="w-3 h-3 text-indigo-600" />
                      {log.agent_name}
                    </span>
                    <span className="text-[11px] text-slate-400">{log.duration_ms}ms</span>
                  </div>
                  <p className="text-slate-600 mt-0.5 line-clamp-1">{log.output_summary}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* My Submitted Reports */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-soft space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-slate-900">Your Lost Reports ({myLost.length})</h2>
            <Link to="/matches" className="text-xs font-bold text-[#4338CA] hover:underline">
              View Matches →
            </Link>
          </div>
          {myLost.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">You haven&apos;t reported any lost items yet.</p>
          ) : (
            <div className="space-y-3">
              {myLost.map((item) => (
                <div key={item.id} className="flex items-center gap-3.5 p-3 rounded-xl border border-slate-200/70 hover:bg-slate-50/70 transition">
                  {item.image_url ? (
                    <img src={item.image_url} alt={item.item_name} className="w-14 h-14 rounded-xl object-cover bg-slate-100 shrink-0" />
                  ) : (
                    <div className="w-14 h-14 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0 font-bold text-xs">
                      {item.category.slice(0, 4)}
                    </div>
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="font-bold text-sm text-slate-900 truncate">{item.item_name}</div>
                    <div className="text-xs text-slate-500 truncate">{item.location_name} • {item.category}</div>
                  </div>
                  <StatusBadge label={item.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-soft space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-slate-900">Your Found Reports ({myFound.length})</h2>
            <Link to="/recovery" className="text-xs font-bold text-teal-700 hover:underline">
              Recovery Hub →
            </Link>
          </div>
          {myFound.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">You haven&apos;t submitted any found items yet.</p>
          ) : (
            <div className="space-y-3">
              {myFound.map((item) => (
                <div key={item.id} className="flex items-center gap-3.5 p-3 rounded-xl border border-slate-200/70 hover:bg-slate-50/70 transition">
                  {item.image_url ? (
                    <img src={item.image_url} alt={item.item_name} className="w-14 h-14 rounded-xl object-cover bg-slate-100 shrink-0" />
                  ) : (
                    <div className="w-14 h-14 rounded-xl bg-teal-50 text-teal-700 flex items-center justify-center shrink-0 font-bold text-xs">
                      {item.category.slice(0, 4)}
                    </div>
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="font-bold text-sm text-slate-900 truncate">{item.item_name}</div>
                    <div className="text-xs text-slate-500 truncate">{item.location_name} • {item.current_status}</div>
                  </div>
                  <StatusBadge label={item.status} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
