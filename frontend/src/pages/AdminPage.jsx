import React, { useEffect, useState } from "react";
import { AlertTriangle, Bot, CheckCircle2, ShieldAlert, Users, XCircle } from "lucide-react";
import { api } from "../api";
import { AiModeBadge, StatusBadge } from "../components/StatusBadge";

export default function AdminPage() {
  const [data, setData] = useState(null);
  const [tab, setTab] = useState("claims");
  const [loading, setLoading] = useState(true);
  const [notes, setNotes] = useState({});
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getAdminOverview();
      setData(res);
    } catch (err) {
      setError(err.message || "Admin privileges required.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const reviewMatch = async (matchId, decision) => {
    await api.adminReviewMatch(matchId, {
      decision,
      admin_notes: notes[matchId] || (decision === "approve" ? "Verified by admin" : "Rejected due to verification mismatch"),
    });
    load();
  };

  const toggleUserStatus = async (u) => {
    await api.adminUpdateUser(u.id, { is_active: !u.is_active });
    load();
  };

  if (loading) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-slate-500">Loading Administrator Console...</div>;
  }

  if (error) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-16 text-center space-y-3">
        <ShieldAlert className="w-10 h-10 text-rose-500 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">Administrator Access Required</h1>
        <p className="text-sm text-slate-600">{error}</p>
      </div>
    );
  }

  const flaggedMatches = (data?.matches || []).filter(
    (m) => m.status === "Manual Review Required" || m.status === "Verification Pending"
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-rose-600">Governance &amp; Oversight</span>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900">Administrator Dashboard</h1>
          <p className="text-sm text-slate-500 mt-1">
            Investigate suspicious claims, approve/reject disputed matches, monitor autonomous agents, and manage users.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5 bg-white p-1.5 rounded-2xl border border-slate-200">
          {[
            ["claims", `Escalated Claims (${flaggedMatches.length})`],
            ["matches", `All Matches (${data.matches.length})`],
            ["agents", `Agent Logs (${data.agent_logs.length})`],
            ["users", `Users (${data.users.length})`],
          ].map(([key, label]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`px-3.5 py-2 rounded-xl text-xs font-bold transition ${
                tab === key ? "bg-[#4338CA] text-white" : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {tab === "claims" && (
        <div className="space-y-4">
          {data.verifications.length === 0 ? (
            <div className="bg-white rounded-3xl border border-slate-200 p-10 text-center text-slate-500">
              No verification attempts recorded yet.
            </div>
          ) : (
            data.verifications.map((v) => {
              const match = data.matches.find((m) => m.id === v.match_id);
              return (
                <div key={v.id} className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <AlertTriangle
                        className={`w-5 h-5 ${v.ai_verdict === "Approved" ? "text-emerald-600" : "text-rose-600"}`}
                      />
                      <div>
                        <div className="font-extrabold text-slate-900">
                          Match #{v.match_id}: {match?.lost_item?.item_name || "Item"}
                        </div>
                        <div className="text-xs text-slate-500">
                          Claimant User #{v.claimant_id} • Verification Score: {v.overall_verification_score}%
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge label={v.ai_verdict} />
                      {match && <StatusBadge label={match.status} />}
                    </div>
                  </div>

                  <p className="text-xs text-slate-700 bg-slate-50 p-3.5 rounded-2xl border border-slate-200/70">
                    {v.evaluator_reasoning}
                  </p>

                  {v.suspicious_flags?.length > 0 && (
                    <div className="rounded-xl bg-rose-50 border border-rose-200 p-3 text-xs text-rose-800 space-y-1">
                      <div className="font-bold">Suspicious / Inconsistent Flags:</div>
                      {v.suspicious_flags.map((f, idx) => (
                        <div key={idx}>• {f}</div>
                      ))}
                    </div>
                  )}

                  {match && (
                    <div className="flex flex-col sm:flex-row gap-2.5 pt-2 border-t border-slate-100">
                      <input
                        type="text"
                        value={notes[match.id] || ""}
                        onChange={(e) => setNotes({ ...notes, [match.id]: e.target.value })}
                        placeholder="Add administrator decision note..."
                        className="flex-1 px-3.5 py-2 rounded-xl border border-slate-300 text-xs"
                      />
                      <button
                        onClick={() => reviewMatch(match.id, "approve")}
                        className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold text-white bg-emerald-600 hover:bg-emerald-700"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        Approve Handover
                      </button>
                      <button
                        onClick={() => reviewMatch(match.id, "reject")}
                        className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold text-white bg-rose-600 hover:bg-rose-700"
                      >
                        <XCircle className="w-3.5 h-3.5" />
                        Reject Claim
                      </button>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      )}

      {tab === "matches" && (
        <div className="bg-white rounded-3xl border border-slate-200 shadow-soft overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase">
              <tr>
                <th className="p-4">Match</th>
                <th className="p-4">Lost ↔ Found</th>
                <th className="p-4">Confidence</th>
                <th className="p-4">Classification</th>
                <th className="p-4">Status</th>
                <th className="p-4">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.matches.map((m) => (
                <tr key={m.id} className="hover:bg-slate-50/70">
                  <td className="p-4 font-bold">#{m.id}</td>
                  <td className="p-4">
                    <div className="font-bold text-slate-900">{m.lost_item.item_name}</div>
                    <div className="text-slate-500">vs {m.found_item.item_name}</div>
                  </td>
                  <td className="p-4 font-extrabold text-[#4338CA]">{m.overall_confidence}%</td>
                  <td className="p-4"><StatusBadge label={m.classification} /></td>
                  <td className="p-4"><StatusBadge label={m.status} /></td>
                  <td className="p-4 space-x-1.5">
                    <button
                      onClick={() => reviewMatch(m.id, "approve")}
                      className="px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 font-bold hover:bg-emerald-100"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => reviewMatch(m.id, "reject")}
                      className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 font-bold hover:bg-rose-100"
                    >
                      Reject
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "agents" && (
        <div className="bg-white rounded-3xl border border-slate-200 shadow-soft overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase">
              <tr>
                <th className="p-4">Agent</th>
                <th className="p-4">Workflow</th>
                <th className="p-4">Mode</th>
                <th className="p-4">Input</th>
                <th className="p-4">Output</th>
                <th className="p-4">Duration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.agent_logs.map((l) => (
                <tr key={l.id} className="hover:bg-slate-50/70">
                  <td className="p-4 font-bold text-slate-900 flex items-center gap-1.5">
                    <Bot className="w-3.5 h-3.5 text-[#4338CA]" /> {l.agent_name}
                  </td>
                  <td className="p-4 text-slate-500">{l.workflow_id}</td>
                  <td className="p-4"><AiModeBadge mode={l.ai_mode} /></td>
                  <td className="p-4 text-slate-600 max-w-xs">{l.input_summary}</td>
                  <td className="p-4 text-slate-700 max-w-sm">{l.output_summary}</td>
                  <td className="p-4 font-semibold text-slate-500">{l.duration_ms}ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "users" && (
        <div className="bg-white rounded-3xl border border-slate-200 shadow-soft overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase">
              <tr>
                <th className="p-4">User</th>
                <th className="p-4">Email</th>
                <th className="p-4">Role</th>
                <th className="p-4">Status</th>
                <th className="p-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.users.map((u) => (
                <tr key={u.id}>
                  <td className="p-4 font-bold text-slate-900 flex items-center gap-2">
                    <Users className="w-3.5 h-3.5 text-slate-400" /> {u.name}
                  </td>
                  <td className="p-4 text-slate-600">{u.email}</td>
                  <td className="p-4 uppercase font-bold text-indigo-700">{u.role}</td>
                  <td className="p-4">
                    <span className={`px-2 py-0.5 rounded-full font-bold ${u.is_active ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700"}`}>
                      {u.is_active ? "Active" : "Suspended"}
                    </span>
                  </td>
                  <td className="p-4">
                    <button
                      onClick={() => toggleUserStatus(u)}
                      className="px-3 py-1 rounded-lg border border-slate-200 font-bold hover:bg-slate-100"
                    >
                      {u.is_active ? "Suspend" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
