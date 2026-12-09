import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BellRing,
  Bot,
  CheckCircle2,
  Eye,
  Lock,
  MapPin,
  PackageCheck,
  SearchCheck,
  ShieldCheck,
  Sparkles,
  Upload,
} from "lucide-react";
import { api } from "../api";
import { useAuth } from "../context/AuthContext";

const AGENTS = [
  {
    num: "01",
    name: "Report Analysis Agent",
    desc: "Extracts visual color histograms, object types, brand markers, and semantic embeddings from images & text.",
    icon: Eye,
    color: "from-indigo-500 to-blue-600",
  },
  {
    num: "02",
    name: "Matching Agent",
    desc: "Scores every pair using Image (30%), Description (30%), Location (20%), Time (10%), and Category (10%).",
    icon: Sparkles,
    color: "from-blue-600 to-cyan-500",
  },
  {
    num: "03",
    name: "Ownership Verification Agent",
    desc: "Generates 3–5 non-leading questions from protected owner attributes, evaluates answers & flags suspicious claims.",
    icon: ShieldCheck,
    color: "from-teal-500 to-emerald-500",
  },
  {
    num: "04",
    name: "Notification Agent",
    desc: "Dispatches real-time in-app alerts & match confidence summaries with direct action links to both parties.",
    icon: BellRing,
    color: "from-violet-600 to-indigo-600",
  },
  {
    num: "05",
    name: "Recovery Coordination Agent",
    desc: "Manages privacy-shielded messaging, safe handover scheduling, PIN verification & recovery confirmation.",
    icon: PackageCheck,
    color: "from-emerald-500 to-teal-600",
  },
];

export default function LandingPage() {
  const { user, demoLogin } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState({
    total_lost: 6,
    total_found: 6,
    potential_matches: 5,
    recovered_items: 1,
    recovery_success_rate: 16.7,
  });

  useEffect(() => {
    api
      .getAnalytics()
      .then((d) => {
        if (d?.metrics) setStats(d.metrics);
      })
      .catch(() => {});
  }, []);

  const handleTryDemo = async () => {
    if (!user) {
      await demoLogin("owner");
    }
    navigate("/demo");
  };

  return (
    <div className="min-h-screen">
      {/* Hero */}
      <section className="relative overflow-hidden pt-12 pb-20 lg:pt-20 lg:pb-28">
        <div className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_top_right,_rgba(67,56,202,0.12),_transparent_50%),radial-gradient(ellipse_at_bottom_left,_rgba(20,184,166,0.12),_transparent_50%)]" />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-12 gap-12 items-center">
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="lg:col-span-7 space-y-6"
            >
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-indigo-50 border border-indigo-200 text-[#4338CA] text-xs font-bold uppercase tracking-wider">
                <Bot className="w-4 h-4" />
                5-Agent Autonomous Lost &amp; Found Platform
              </div>

              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 leading-[1.08]">
                Reunite belongings with{" "}
                <span className="bg-gradient-to-r from-[#4338CA] via-[#2563EB] to-[#14B8A6] bg-clip-text text-transparent">
                  Multi-Modal AI
                </span>{" "}
                &amp; Zero-Trust Verification.
              </h1>

              <p className="text-lg text-slate-600 max-w-2xl leading-relaxed">
                FindIt AI automates the entire recovery lifecycle — analyzing item photos, semantic descriptions,
                geocoordinates, and timelines, then protecting true owners with AI-generated hidden attribute
                verification before any handover occurs.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-2">
                <button
                  onClick={handleTryDemo}
                  className="inline-flex items-center gap-2 px-6 py-3.5 rounded-2xl text-sm font-bold text-white gradient-primary shadow-glow hover:opacity-95 transition"
                >
                  <Sparkles className="w-4 h-4" />
                  Try Live Demo
                  <ArrowRight className="w-4 h-4" />
                </button>
                <Link
                  to={user ? "/report-lost" : "/login"}
                  className="inline-flex items-center gap-2 px-5 py-3.5 rounded-2xl text-sm font-bold text-white bg-slate-900 hover:bg-slate-800 shadow-sm transition"
                >
                  <Upload className="w-4 h-4" />
                  Report Lost Item
                </Link>
                <Link
                  to={user ? "/report-found" : "/login"}
                  className="inline-flex items-center gap-2 px-5 py-3.5 rounded-2xl text-sm font-bold text-slate-800 bg-white border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50/40 shadow-sm transition"
                >
                  <SearchCheck className="w-4 h-4 text-teal-600" />
                  Report Found Item
                </Link>
              </div>

              {/* Live DB Stat Pills */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-4">
                {[
                  { label: "Lost Reports", value: stats.total_lost },
                  { label: "Found Reports", value: stats.total_found },
                  { label: "AI Matches", value: stats.potential_matches },
                  { label: "Recovered Items", value: stats.recovered_items },
                ].map((s) => (
                  <div key={s.label} className="bg-white/90 border border-slate-200/80 rounded-2xl p-3.5 shadow-soft">
                    <div className="text-2xl font-extrabold text-slate-900">{s.value}</div>
                    <div className="text-xs font-medium text-slate-500">{s.label}</div>
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Right Interactive Preview Card */}
            <motion.div
              initial={{ opacity: 0, scale: 0.97 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.55, delay: 0.1 }}
              className="lg:col-span-5"
            >
              <div className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 space-y-5">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">
                      AI Match Engine Preview
                    </span>
                    <h3 className="text-lg font-bold text-slate-900">Black Laptop Bag Match</h3>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-bold">
                    91.4% Strong Match
                  </span>
                </div>

                <div className="space-y-2.5">
                  {[
                    { label: "Image Similarity (30%)", val: 92, color: "bg-[#4338CA]" },
                    { label: "Description Semantics (30%)", val: 89, color: "bg-[#2563EB]" },
                    { label: "Location Proximity (20%)", val: 98, color: "bg-[#14B8A6]" },
                    { label: "Timestamp Compatibility (10%)", val: 95, color: "bg-emerald-500" },
                    { label: "Category Match (10%)", val: 100, color: "bg-violet-500" },
                  ].map((bar) => (
                    <div key={bar.label}>
                      <div className="flex justify-between text-xs font-semibold text-slate-600 mb-1">
                        <span>{bar.label}</span>
                        <span>{bar.val}%</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                        <div className={`h-full rounded-full ${bar.color}`} style={{ width: `${bar.val}%` }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="rounded-2xl bg-slate-50 border border-slate-200/70 p-4 space-y-2">
                  <div className="flex items-center gap-2 text-xs font-bold text-slate-800">
                    <Lock className="w-3.5 h-3.5 text-teal-600" />
                    Zero-Leak Ownership Verification
                  </div>
                  <p className="text-xs text-slate-600 leading-relaxed">
                    Similarity scores never grant automatic ownership. Agent 3 challenges claimants with protected
                    questions (stickers, inner tags, contents) invisible in public listings.
                  </p>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* 5-Agent Architecture */}
      <section className="py-16 bg-white border-y border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">Agentic Architecture</span>
            <h2 className="text-3xl font-extrabold text-slate-900 mt-1">How FindIt AI Works</h2>
            <p className="text-slate-600 mt-2 text-sm sm:text-base">
              Five specialized autonomous agents collaborate through a centralized orchestrator, logging every decision.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-5 gap-4">
            {AGENTS.map((ag) => {
              const Icon = ag.icon;
              return (
                <div
                  key={ag.num}
                  className="rounded-2xl border border-slate-200/90 bg-slate-50/50 p-5 hover:bg-white hover:shadow-soft transition flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${ag.color} text-white flex items-center justify-center shadow-sm`}>
                        <Icon className="w-5 h-5" />
                      </div>
                      <span className="text-xs font-extrabold text-slate-400">AGENT {ag.num}</span>
                    </div>
                    <h3 className="font-bold text-slate-900 text-sm mb-2">{ag.name}</h3>
                    <p className="text-xs text-slate-600 leading-relaxed">{ag.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Security & Features */}
      <section className="py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid md:grid-cols-3 gap-6">
          {[
            {
              icon: Lock,
              title: "Privacy-First Masked Relay",
              desc: "Phone numbers, exact addresses, and private identifying clues are never exposed publicly. Parties coordinate via masked aliases and safe public zones.",
            },
            {
              icon: MapPin,
              title: "Geospatial & Temporal Ranking",
              desc: "Haversine distance calculations and lost-to-found timeline compatibility prioritize realistic nearby recoveries.",
            },
            {
              icon: CheckCircle2,
              title: "Human-in-the-Loop Escalation",
              desc: "Uncertain or suspicious verification attempts are automatically flagged and routed to administrators before handover.",
            },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-soft">
                <div className="w-10 h-10 rounded-xl bg-indigo-50 text-[#4338CA] flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-bold text-slate-900 mb-2">{f.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
