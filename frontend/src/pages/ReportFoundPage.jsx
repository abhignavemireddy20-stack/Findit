import React, { useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, Bot, CheckCircle2, Image as ImageIcon, ShieldCheck, Sparkles, Upload } from "lucide-react";
import { api } from "../api";
import LocationPicker from "../components/LocationPicker";
import { StatusBadge } from "../components/StatusBadge";

const CATEGORIES = ["Electronics", "Documents", "Accessories", "Bags", "Clothing", "Jewellery", "Other"];

export default function ReportFoundPage() {
  const nowLocal = new Date().toISOString().slice(0, 16);
  const [form, setForm] = useState({
    item_name: "",
    category: "Bags",
    description: "",
    image_url: "",
    found_at: nowLocal,
    location_name: "Science Library Atrium",
    latitude: 37.8721,
    longitude: -122.2583,
    distinctive_features: "",
    current_status: "Safely held by finder",
    handover_preference: "Science Library Info Desk",
  });
  const [previewUrl, setPreviewUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleImageChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setPreviewUrl(URL.createObjectURL(file));
    setUploading(true);
    try {
      const res = await api.uploadImage(file);
      setForm((f) => ({ ...f, image_url: res.image_url }));
    } catch (err) {
      setError(err.message || "Image upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const payload = {
        ...form,
        found_at: new Date(form.found_at).toISOString(),
        image_url: form.image_url || null,
      };
      const res = await api.createFoundItem(payload);
      setResult(res);
    } catch (err) {
      setError(err.message || "Failed to submit found report");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div>
        <span className="text-xs font-bold uppercase tracking-wider text-teal-700">Found Item Report</span>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1">Report a Found Item</h1>
        <p className="text-sm text-slate-600 mt-1">
          Help reunite a lost item safely. Avoid posting private serial numbers or inner wallet/bag contents publicly so ownership verification stays reliable.
        </p>
      </div>

      {result ? (
        <div className="bg-white rounded-3xl border border-teal-200 shadow-soft p-6 sm:p-8 space-y-6">
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-2xl bg-teal-50 text-teal-600 flex items-center justify-center">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <div>
                <h2 className="text-xl font-extrabold text-slate-900">Found Report Logged &amp; Matched</h2>
                <p className="text-xs text-slate-500">Workflow ID: {result.workflow_id}</p>
              </div>
            </div>
            <StatusBadge label={result.item.status} />
          </div>

          <div className="space-y-2.5">
            <div className="text-xs font-bold uppercase tracking-wider text-slate-500">Autonomous Agent Trace</div>
            {result.agent_logs.map((log) => (
              <div key={log.id} className="flex items-start justify-between gap-3 p-3.5 rounded-2xl bg-slate-50 border border-slate-200/70">
                <div className="flex items-start gap-2.5">
                  <Bot className="w-4 h-4 text-teal-600 mt-0.5 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-slate-900">{log.agent_name}</div>
                    <div className="text-xs text-slate-600 mt-0.5">{log.output_summary}</div>
                  </div>
                </div>
                <span className="text-[11px] font-semibold text-slate-400 shrink-0">{log.duration_ms}ms</span>
              </div>
            ))}
          </div>

          <div className="space-y-3">
            <h3 className="font-bold text-slate-900 flex items-center gap-1.5">
              <Sparkles className="w-4 h-4 text-teal-600" />
              Matched Lost Reports ({result.matches.length})
            </h3>
            {result.matches.length === 0 ? (
              <p className="text-sm text-slate-500 bg-slate-50 p-4 rounded-xl">
                No lost report matches yet — our MatchingAgent will alert you as soon as the owner files a matching report.
              </p>
            ) : (
              result.matches.map((m) => (
                <div key={m.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-2xl border border-teal-200 bg-teal-50/40">
                  <div>
                    <div className="font-bold text-sm text-slate-900">
                      {m.lost_item.item_name} — {m.overall_confidence}% ({m.classification})
                    </div>
                    <div className="text-xs text-slate-600 mt-0.5">
                      Lost near {m.lost_item.location_name} ({m.distance_km} km away)
                    </div>
                  </div>
                  <Link
                    to={`/matches/${m.id}`}
                    className="px-4 py-2 rounded-xl text-xs font-bold text-white bg-teal-600 hover:bg-teal-700 text-center shrink-0"
                  >
                    Inspect Match
                  </Link>
                </div>
              ))
            )}
          </div>

          <div className="flex gap-3">
            <button
              onClick={() => {
                setResult(null);
                setPreviewUrl("");
              }}
              className="px-4 py-2.5 rounded-xl text-sm font-semibold border border-slate-300 text-slate-700 hover:bg-slate-50"
            >
              Submit Another Found Report
            </button>
            <Link to="/dashboard" className="px-4 py-2.5 rounded-xl text-sm font-bold text-white bg-slate-900 hover:bg-slate-800">
              Back to Dashboard
            </Link>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="bg-white rounded-3xl border border-slate-200/90 shadow-soft p-6 sm:p-8 space-y-6">
          {error && (
            <div className="flex items-center gap-2 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
              <AlertCircle className="w-4 h-4 shrink-0" />
              {error}
            </div>
          )}

          <div className="rounded-2xl bg-teal-50/70 border border-teal-200 p-3.5 flex items-center gap-2.5 text-xs font-medium text-teal-900">
            <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0" />
            Privacy Protection: Never reveal sensitive IDs, passwords, or hidden inner contents publicly. Keep descriptions visual so genuine owners can prove ownership.
          </div>

          <div className="grid sm:grid-cols-2 gap-5">
            <div>
              <label className="block text-sm font-semibold text-slate-800 mb-1.5">
                Item Name <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={form.item_name}
                onChange={(e) => setForm({ ...form, item_name: e.target.value })}
                placeholder="e.g., Black Padded Laptop Bag"
                className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm outline-none focus:ring-2 focus:ring-teal-500"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-slate-800 mb-1.5">
                Category <span className="text-rose-500">*</span>
              </label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm bg-white outline-none focus:ring-2 focus:ring-teal-500"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-800 mb-1.5">
              General Description <span className="text-rose-500">*</span>
            </label>
            <textarea
              required
              minLength={10}
              rows={3}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe color, outer material, approximate size, and where you found it..."
              className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm outline-none focus:ring-2 focus:ring-teal-500"
            />
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-800 mb-1.5">
              Distinctive Visible Features <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              required
              minLength={3}
              value={form.distinctive_features}
              onChange={(e) => setForm({ ...form, distinctive_features: e.target.value })}
              placeholder="e.g., Silver front zipper with red fabric pull tag"
              className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm outline-none focus:ring-2 focus:ring-teal-500"
            />
          </div>

          <div className="grid sm:grid-cols-2 gap-5 items-start">
            <div>
              <label className="block text-sm font-semibold text-slate-800 mb-1.5">Upload Photo (Optional)</label>
              <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-300 rounded-2xl p-5 cursor-pointer hover:border-teal-400 hover:bg-teal-50/30 transition">
                {previewUrl || form.image_url ? (
                  <img
                    src={previewUrl || form.image_url}
                    alt="Preview"
                    className="h-32 w-full object-contain rounded-xl mb-2"
                  />
                ) : (
                  <ImageIcon className="w-8 h-8 text-slate-400 mb-2" />
                )}
                <span className="text-xs font-semibold text-teal-700 flex items-center gap-1.5">
                  <Upload className="w-3.5 h-3.5" />
                  {uploading ? "Uploading..." : "Click to upload PNG/JPG/WEBP (max 5MB)"}
                </span>
                <input type="file" accept=".png,.jpg,.jpeg,.webp" onChange={handleImageChange} className="hidden" />
              </label>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1.5">
                  Date &amp; Time Found <span className="text-rose-500">*</span>
                </label>
                <input
                  type="datetime-local"
                  required
                  value={form.found_at}
                  onChange={(e) => setForm({ ...form, found_at: e.target.value })}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1.5">Current Item Status</label>
                <select
                  value={form.current_status}
                  onChange={(e) => setForm({ ...form, current_status: e.target.value })}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm bg-white outline-none focus:ring-2 focus:ring-teal-500"
                >
                  <option value="Safely held by finder">Safely held by finder</option>
                  <option value="Dropped at Campus Security">Dropped at Campus Security</option>
                  <option value="At Transit Lost & Found Desk">At Transit Lost &amp; Found Desk</option>
                  <option value="Held at Library Front Desk">Held at Library Front Desk</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1.5">Safe Handover Preference</label>
                <input
                  type="text"
                  required
                  value={form.handover_preference}
                  onChange={(e) => setForm({ ...form, handover_preference: e.target.value })}
                  placeholder="e.g., Science Library Info Desk"
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>
            </div>
          </div>

          <LocationPicker
            locationName={form.location_name}
            latitude={form.latitude}
            longitude={form.longitude}
            onChange={(loc) => setForm({ ...form, ...loc })}
          />

          <button
            type="submit"
            disabled={submitting || uploading}
            className="w-full py-3.5 rounded-2xl text-sm font-bold text-white bg-gradient-to-r from-[#14B8A6] to-[#2563EB] shadow-sm hover:opacity-95 transition disabled:opacity-60"
          >
            {submitting ? "Running AI Analysis & Matching Agents..." : "Submit Found Report & Find Owner"}
          </button>
        </form>
      )}
    </div>
  );
}
