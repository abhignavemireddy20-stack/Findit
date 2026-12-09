import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { CheckCircle2, Play, RotateCcw, Sparkles, UserCheck } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../context/AuthContext";
import { AiModeBadge } from "../components/StatusBadge";

export default function DemoPage() {
  const { user, aiMode, demoLogin, refreshNotifications } = useAuth();
  const navigate = useNavigate();
  const [scenarioResult, setScenarioResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");

  const switchPersona = async (persona, target = "/dashboard") => {
    await demoLogin(persona);
    navigate(target);
  };

  const runScenario = async () => {
    setRunning(true);
    setStatusMsg("");
    try {
      if (!user) {
        await demoLogin("owner");
      }
      const res = await api.runLaptopScenario();
      setScenarioResult(res);
      await refreshNotifications();
    } finally {
      setRunning(false);
    }
  };

  const handleReset = async () => {
    setResetting(true);
    try {
      await api.resetDemo();
      setScenarioResult(null);
      await demoLogin("owner");
      setStatusMsg("Demo database restored to fresh initial state (6 lost, 6 found, matches & alerts).");
    } finally {
      setResetting(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 sm:p-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-teal-700">Hackathon Live Demo</span>
              <AiModeBadge mode={aiMode} />
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1">
              Interactive End-to-End Demo Console
            </h1>
            <p className="text-sm text-slate-600 mt-1">
              Test every role and execute the complete 10-step Black Laptop Bag recovery flow against the live database without paid API keys.
            </p>
          </div>
          <button
            onClick={handleReset}
            disabled={resetting}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-xs font-bold border border-slate-300 text-slate-700 hover:bg-slate-50 shrink-0"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            {resetting ? "Resetting..." : "Reset Demo Data"}
          </button>
        </div>

        {statusMsg && (
          <div className="p-3.5 rounded-xl bg-teal-50 border border-teal-200 text-teal-800 text-xs font-semibold">
            {statusMsg}
          </div>
        )}

        {/* 1-Click Role Switcher */}
        <div className="grid md:grid-cols-3 gap-4">
          {[
            {
              persona: "owner",
              name: "Maya Chen (Owner)",
              desc: "Inspect lost reports, strong matches, answer verification questions, and confirm recovery.",
              target: "/matches",
            },
            {
              persona: "finder",
              name: "Liam Patel (Finder)",
              desc: "View found item alerts, coordinate safe handover zones, and chat via privacy relay.",
              target: "/recovery",
            },
            {
              persona: "admin",
              name: "Dr. Elena Vance (Admin)",
              desc: "Investigate suspicious wallet claim, review matches, and inspect live agent logs.",
              target: "/admin",
            },
          ].map((card) => (
            <div key={card.persona} className="rounded-2xl border border-slate-200 bg-slate-50/70 p-4 flex flex-col justify-between space-y-3">
              <div>
                <div className="flex items-center gap-1.5 font-bold text-sm text-slate-900">
                  <UserCheck className="w-4 h-4 text-[#4338CA]" />
                  {card.name}
                </div>
                <p className="text-xs text-slate-600 mt-1">{card.desc}</p>
              </div>
              <button
                onClick={() => switchPersona(card.persona, card.target)}
                className="w-full py-2 rounded-xl text-xs font-bold text-[#4338CA] bg-indigo-50 border border-indigo-200 hover:bg-indigo-100 transition"
              >
                Enter as {card.persona.toUpperCase()} →
              </button>
            </div>
          ))}
        </div>

        {/* 10-Step Black Laptop Bag Scenario Runner */}
        <div className="rounded-3xl border border-indigo-200 bg-gradient-to-br from-indigo-50/70 via-white to-teal-50/60 p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-extrabold text-slate-900 flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-[#4338CA]" />
                10-Step Black Laptop Bag Live Scenario
              </h2>
              <p className="text-xs text-slate-600 mt-1">
                Executes real DB inserts, image analysis, weighted matching, notifications, protected verification, handover PIN scheduling, and recovery confirmation.
              </p>
            </div>
            <button
              onClick={runScenario}
              disabled={running}
              className="inline-flex items-center gap-2 px-5 py-3 rounded-2xl text-sm font-bold text-white gradient-primary shadow-glow hover:opacity-95 transition shrink-0 disabled:opacity-60"
            >
              <Play className="w-4 h-4" />
              {running ? "Executing 5-Agent Pipeline..." : "Run Live 10-Step Demo"}
            </button>
          </div>

          {scenarioResult && (
            <div className="space-y-4 pt-2">
              <div className="flex flex-wrap items-center gap-3 text-xs font-bold">
                <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-800">
                  Match Confidence: {scenarioResult.overall_confidence}%
                </span>
                <span className="px-3 py-1 rounded-full bg-teal-100 text-teal-800">
                  Verification Score: {scenarioResult.verification_score}%
                </span>
                <span className="px-3 py-1 rounded-full bg-indigo-100 text-[#4338CA]">
                  Final Status: {scenarioResult.final_status}
                </span>
              </div>

              <div className="grid sm:grid-cols-2 gap-2.5">
                {scenarioResult.steps.map((s, idx) => (
                  <motion.div
                    key={s.step}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: idx * 0.04 }}
                    className="flex items-start gap-2.5 p-3 rounded-xl bg-white border border-slate-200/80"
                  >
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                    <div>
                      <div className="text-xs font-bold text-slate-900">
                        Step {s.step}: {s.title}
                      </div>
                      <div className="text-[11px] text-slate-600">{s.detail}</div>
                    </div>
                  </motion.div>
                ))}
              </div>

              <div className="flex flex-wrap gap-3 pt-2">
                <Link
                  to={`/matches/${scenarioResult.match_id}`}
                  className="px-4 py-2 rounded-xl text-xs font-bold text-white bg-[#4338CA]"
                >
                  Inspect Generated Match #{scenarioResult.match_id}
                </Link>
                <Link
                  to={`/recovery/${scenarioResult.recovery_id}`}
                  className="px-4 py-2 rounded-xl text-xs font-bold text-white bg-teal-600"
                >
                  View Completed Recovery #{scenarioResult.recovery_id}
                </Link>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
