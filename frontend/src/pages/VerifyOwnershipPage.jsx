import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Lock, ShieldCheck, Sparkles } from "lucide-react";
import { api } from "../api";
import { AiModeBadge, StatusBadge } from "../components/StatusBadge";

export default function VerifyOwnershipPage() {
  const { matchId } = useParams();
  const [match, setMatch] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [recoveryId, setRecoveryId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    api
      .startVerification(matchId)
      .then((res) => {
        setMatch(res.match);
        setQuestions(res.questions || []);
      })
      .catch((err) => setError(err.message || "Unable to initiate verification"))
      .finally(() => setLoading(false));
  }, [matchId]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const payload = questions.map((q) => ({
        question_id: q.id,
        answer: answers[q.id] || "",
      }));
      const res = await api.submitVerification(matchId, payload);
      setResult(res.result);
      setRecoveryId(res.recovery_id);
    } catch (err) {
      setError(err.message || "Verification submission failed");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-12 space-y-4">
        <div className="h-28 rounded-3xl bg-slate-200/70 animate-pulse" />
        <div className="h-64 rounded-3xl bg-slate-200/70 animate-pulse" />
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 sm:p-8 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-10 h-10 rounded-xl bg-teal-50 text-teal-600 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-xl sm:text-2xl font-extrabold text-slate-900">Ownership Verification Challenge</h1>
              <p className="text-xs text-slate-500">
                Agent 3 generated protected questions from non-public owner attributes.
              </p>
            </div>
          </div>
          {match && <StatusBadge label={match.status} />}
        </div>

        <div className="rounded-2xl bg-indigo-50/70 border border-indigo-200 p-4 flex items-start gap-2.5 text-xs text-indigo-900">
          <Lock className="w-4 h-4 text-[#4338CA] shrink-0 mt-0.5" />
          <div>
            <strong>Zero-Leak Security Protocol:</strong> Expected answers are strictly protected inside the backend. Questions never reference details visible in the public found-item listing.
          </div>
        </div>

        {error && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">{error}</div>
        )}

        {result ? (
          <div className="space-y-5 pt-2">
            <div
              className={`rounded-2xl border p-5 space-y-2 ${
                result.ai_verdict === "Approved"
                  ? "bg-emerald-50/80 border-emerald-200"
                  : "bg-amber-50/80 border-amber-200"
              }`}
            >
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div className="flex items-center gap-2 font-extrabold text-lg text-slate-900">
                  {result.ai_verdict === "Approved" ? (
                    <CheckCircle2 className="w-6 h-6 text-emerald-600" />
                  ) : (
                    <AlertTriangle className="w-6 h-6 text-amber-600" />
                  )}
                  Verdict: {result.ai_verdict}
                </div>
                <div className="flex items-center gap-2">
                  <AiModeBadge mode={result.ai_mode} />
                  <span className="text-xl font-extrabold text-slate-900">{result.overall_verification_score}%</span>
                </div>
              </div>
              <p className="text-sm text-slate-700">{result.evaluator_reasoning}</p>
              {result.suspicious_flags?.length > 0 && (
                <div className="pt-2 space-y-1">
                  <div className="text-xs font-bold text-rose-700">Suspicious Flags Raised:</div>
                  {result.suspicious_flags.map((f, i) => (
                    <div key={i} className="text-xs text-rose-700">
                      • {f}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="space-y-2.5">
              <h3 className="font-bold text-sm text-slate-900">Per-Question Assessment</h3>
              {result.answers_evaluation.map((item, idx) => (
                <div key={idx} className="p-4 rounded-2xl bg-slate-50 border border-slate-200/70 space-y-1">
                  <div className="flex justify-between gap-2 text-xs font-bold text-slate-800">
                    <span>Q{idx + 1}: {item.question_text}</span>
                    <span className="text-[#4338CA] shrink-0">{item.score}%</span>
                  </div>
                  <div className="text-xs text-slate-600">Your answer: &quot;{item.answer}&quot;</div>
                  <div className="text-xs font-medium text-slate-500">{item.assessment}</div>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap gap-3 pt-2">
              {result.ai_verdict === "Approved" && recoveryId ? (
                <Link
                  to={`/recovery/${recoveryId}`}
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-2xl text-sm font-bold text-white gradient-primary shadow-glow"
                >
                  <Sparkles className="w-4 h-4" />
                  Proceed to Safe Handover Coordination →
                </Link>
              ) : (
                <Link
                  to="/matches"
                  className="px-5 py-2.5 rounded-xl text-sm font-bold text-white bg-slate-900"
                >
                  Escalated to Admin — Return to Matches
                </Link>
              )}
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-5">
            {questions.map((q) => (
              <div key={q.id} className="space-y-1.5">
                <label className="block text-sm font-bold text-slate-800">
                  Question {q.question_index}: {q.question_text}
                </label>
                <input
                  type="text"
                  required
                  value={answers[q.id] || ""}
                  onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })}
                  placeholder="Enter specific details only the owner would know..."
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>
            ))}

            <button
              type="submit"
              disabled={submitting || questions.length === 0}
              className="w-full py-3.5 rounded-2xl text-sm font-bold text-white gradient-primary shadow-glow hover:opacity-95 transition disabled:opacity-60"
            >
              {submitting ? "Evaluating Answers via OwnershipVerificationAgent..." : "Submit Ownership Answers"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
