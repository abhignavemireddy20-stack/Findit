import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Calendar,
  CheckCircle2,
  KeyRound,
  Lock,
  MapPin,
  MessageSquare,
  PackageCheck,
  Send,
} from "lucide-react";
import { api } from "../api";
import { StatusBadge } from "../components/StatusBadge";

const RECOVERY_STAGES = [
  "Report Submitted",
  "Analysing Report",
  "Potential Match Found",
  "Verification Pending",
  "Verification Successful",
  "Awaiting Handover",
  "Recovered",
  "Closed",
];

export default function RecoveryPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [records, setRecords] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [chatText, setChatText] = useState("");
  const [scheduleForm, setScheduleForm] = useState({
    handover_location: "Campus Security Front Desk",
    handover_time: "Tomorrow at 2:00 PM",
    handover_notes: "Meet at main security counter with handover PIN",
  });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const list = await api.getRecoveries();
      setRecords(list);
      if (id) {
        const rec = list.find((r) => String(r.id) === String(id)) || (await api.getRecovery(id));
        setSelected(rec);
        if (rec?.handover_location) {
          setScheduleForm({
            handover_location: rec.handover_location,
            handover_time: rec.handover_time || "",
            handover_notes: rec.handover_notes || "",
          });
        }
      } else {
        setSelected(null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const handleSchedule = async (e) => {
    e.preventDefault();
    setErr("");
    setBusy(true);
    try {
      const updated = await api.scheduleHandover(selected.id, scheduleForm);
      setSelected(updated);
    } catch (e2) {
      setErr(e2.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatText.trim()) return;
    setBusy(true);
    try {
      const updated = await api.sendRecoveryMessage(selected.id, chatText);
      setSelected(updated);
      setChatText("");
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async () => {
    setErr("");
    setBusy(true);
    try {
      const updated = await api.confirmRecovery(selected.id);
      setSelected(updated);
    } catch (e2) {
      setErr(e2.message);
    } finally {
      setBusy(false);
    }
  };

  if (id && selected) {
    const activeIndex = Math.max(0, RECOVERY_STAGES.indexOf(selected.status));
    const canHandover = ["Verification Successful", "Awaiting Handover"].includes(selected.status);

    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        <button
          onClick={() => navigate("/recovery")}
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Recovery Hub
        </button>

        <div className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 sm:p-8 space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase text-slate-400">Recovery #{selected.id}</span>
                <StatusBadge label={selected.status} />
              </div>
              <h1 className="text-2xl font-extrabold text-slate-900 mt-1">{selected.item_name}</h1>
              <p className="text-xs text-slate-500 mt-0.5">
                Owner: {selected.owner_alias} • Finder: {selected.finder_alias} • Match Confidence: {selected.match_confidence}%
              </p>
            </div>

            {selected.handover_code && (
              <div className="rounded-2xl bg-indigo-50 border border-indigo-200 px-4 py-3 text-center">
                <div className="text-[10px] font-bold uppercase text-indigo-600 flex items-center justify-center gap-1">
                  <KeyRound className="w-3 h-3" /> Safe Handover PIN
                </div>
                <div className="text-xl font-extrabold tracking-widest text-[#4338CA]">{selected.handover_code}</div>
              </div>
            )}
          </div>

          {/* 8-Stage Lifecycle Progress Stepper */}
          <div className="overflow-x-auto pb-2">
            <div className="grid grid-cols-4 lg:grid-cols-8 gap-2 min-w-[640px]">
              {RECOVERY_STAGES.map((stage, idx) => {
                const done = idx <= activeIndex;
                return (
                  <div
                    key={stage}
                    className={`rounded-xl p-2.5 border text-center transition ${
                      done ? "bg-indigo-50 border-indigo-200 text-[#4338CA]" : "bg-slate-50 border-slate-200 text-slate-400"
                    }`}
                  >
                    <div className="text-[10px] font-extrabold mb-0.5">STEP {idx + 1}</div>
                    <div className="text-[11px] font-bold leading-tight">{stage}</div>
                  </div>
                );
              })}
            </div>
          </div>

          {err && <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs">{err}</div>}

          <div className="grid lg:grid-cols-12 gap-6">
            {/* Handover Scheduler + Confirmation */}
            <div className="lg:col-span-5 space-y-4">
              <div className="rounded-2xl border border-slate-200 p-5 space-y-4 bg-slate-50/50">
                <h2 className="font-bold text-slate-900 flex items-center gap-2 text-sm">
                  <MapPin className="w-4 h-4 text-[#4338CA]" />
                  Safe Handover Coordination
                </h2>

                {!canHandover && selected.status !== "Recovered" ? (
                  <div className="space-y-3">
                    <p className="text-xs text-slate-600">
                      Ownership verification must succeed before scheduling a physical handover.
                    </p>
                    <Link
                      to={`/verify/${selected.match_id}`}
                      className="inline-block px-4 py-2 rounded-xl text-xs font-bold text-white bg-[#4338CA]"
                    >
                      Complete Ownership Verification →
                    </Link>
                  </div>
                ) : selected.status === "Recovered" ? (
                  <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4 space-y-1">
                    <div className="flex items-center gap-2 font-bold text-emerald-800 text-sm">
                      <CheckCircle2 className="w-5 h-5" />
                      Successfully Recovered!
                    </div>
                    <p className="text-xs text-emerald-700">
                      Handover completed at {selected.handover_location || "designated safe zone"}.
                    </p>
                  </div>
                ) : (
                  <form onSubmit={handleSchedule} className="space-y-3">
                    <div>
                      <label className="block text-xs font-bold text-slate-700 mb-1">Public Safe Zone</label>
                      <input
                        type="text"
                        required
                        value={scheduleForm.handover_location}
                        onChange={(e) => setScheduleForm({ ...scheduleForm, handover_location: e.target.value })}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-bold text-slate-700 mb-1">Proposed Date &amp; Time</label>
                      <input
                        type="text"
                        required
                        value={scheduleForm.handover_time}
                        onChange={(e) => setScheduleForm({ ...scheduleForm, handover_time: e.target.value })}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-bold text-slate-700 mb-1">Handover Notes</label>
                      <input
                        type="text"
                        value={scheduleForm.handover_notes}
                        onChange={(e) => setScheduleForm({ ...scheduleForm, handover_notes: e.target.value })}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={busy}
                      className="w-full py-2.5 rounded-xl text-xs font-bold text-white bg-[#4338CA] hover:bg-indigo-800"
                    >
                      Save / Update Safe Handover Plan
                    </button>
                  </form>
                )}

                {canHandover && (
                  <button
                    onClick={handleConfirm}
                    disabled={busy}
                    className="w-full py-3 rounded-xl text-xs font-bold text-white bg-emerald-600 hover:bg-emerald-700 flex items-center justify-center gap-2"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    Confirm Successful Recovery
                  </button>
                )}
              </div>
            </div>

            {/* Privacy-Protected Relay Chat */}
            <div className="lg:col-span-7 rounded-2xl border border-slate-200 p-5 flex flex-col justify-between bg-white space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                <div className="flex items-center gap-2 font-bold text-sm text-slate-900">
                  <MessageSquare className="w-4 h-4 text-teal-600" />
                  Privacy-Protected Relay Channel
                </div>
                <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-teal-700 bg-teal-50 px-2.5 py-1 rounded-full">
                  <Lock className="w-3 h-3" /> Phones &amp; Emails Hidden
                </span>
              </div>

              <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
                {selected.messages.map((m) => (
                  <div
                    key={m.id}
                    className={`p-3 rounded-2xl text-xs ${
                      m.sender_role === "system"
                        ? "bg-slate-100 text-slate-700 border border-slate-200"
                        : "bg-indigo-50/70 text-slate-800 border border-indigo-100"
                    }`}
                  >
                    <div className="flex justify-between font-bold text-[11px] mb-1">
                      <span>{m.sender_alias}</span>
                      <span className="text-slate-400 font-normal">
                        {new Date(m.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                    <p>{m.text}</p>
                  </div>
                ))}
              </div>

              <form onSubmit={handleSendChat} className="flex gap-2 pt-2 border-t border-slate-100">
                <input
                  type="text"
                  value={chatText}
                  onChange={(e) => setChatText(e.target.value)}
                  placeholder="Coordinate safely without sharing phone numbers..."
                  className="flex-1 px-3.5 py-2.5 rounded-xl border border-slate-300 text-xs outline-none focus:ring-2 focus:ring-indigo-500"
                />
                <button
                  type="submit"
                  disabled={busy}
                  className="px-4 py-2.5 rounded-xl bg-[#4338CA] text-white text-xs font-bold inline-flex items-center gap-1.5"
                >
                  <Send className="w-3.5 h-3.5" />
                  Send
                </button>
              </form>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 flex items-center gap-2.5">
          <PackageCheck className="w-6 h-6 text-teal-600" />
          Recovery Tracking Hub
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Track every matched item from verification through safe public handover and recovery confirmation.
        </p>
      </div>

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 rounded-2xl bg-slate-200/70 animate-pulse" />
          ))}
        </div>
      ) : records.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-12 text-center text-slate-500">
          No recovery journeys active yet. Inspect your AI matches to begin ownership verification!
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-5">
          {records.map((r) => (
            <div key={r.id} className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-xs font-bold text-slate-400">Recovery #{r.id} • {r.category}</div>
                  <h3 className="font-extrabold text-lg text-slate-900">{r.item_name}</h3>
                </div>
                <StatusBadge label={r.status} />
              </div>
              <div className="text-xs text-slate-600 space-y-1">
                <div>Owner: {r.owner_alias} • Finder: {r.finder_alias}</div>
                {r.handover_location && (
                  <div className="flex items-center gap-1.5 text-indigo-700 font-semibold">
                    <Calendar className="w-3.5 h-3.5" />
                    {r.handover_location} ({r.handover_time})
                  </div>
                )}
              </div>
              <div className="flex justify-between items-center pt-2 border-t border-slate-100">
                <span className="text-xs font-bold text-slate-500">Match Confidence: {r.match_confidence}%</span>
                <Link
                  to={`/recovery/${r.id}`}
                  className="px-4 py-2 rounded-xl text-xs font-bold text-white bg-[#4338CA] hover:bg-indigo-800"
                >
                  Open Recovery Journey →
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
