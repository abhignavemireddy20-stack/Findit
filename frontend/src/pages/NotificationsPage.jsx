import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, CheckCheck, ExternalLink, MailCheck } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../context/AuthContext";

export default function NotificationsPage() {
  const { refreshNotifications } = useAuth();
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const data = await api.getNotifications();
      setItems(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id) => {
    await api.markNotificationRead(id);
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    refreshNotifications();
  };

  const markAllRead = async () => {
    await api.markAllNotificationsRead();
    setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
    refreshNotifications();
  };

  const shown = filter === "unread" ? items.filter((n) => !n.is_read) : items;

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 flex items-center gap-2.5">
            <Bell className="w-6 h-6 text-[#4338CA]" />
            Notification Center
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Real-time alerts from NotificationAgent for matches, verifications, reviews, and handovers.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="bg-white border border-slate-200 rounded-xl p-1 flex">
            {["all", "unread"].map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold capitalize ${
                  filter === f ? "bg-[#4338CA] text-white" : "text-slate-600"
                }`}
              >
                {f}
              </button>
            ))}
          </div>
          <button
            onClick={markAllRead}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-900 text-white hover:bg-slate-800"
          >
            <CheckCheck className="w-3.5 h-3.5" />
            Mark All Read
          </button>
        </div>
      </div>

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 rounded-2xl bg-slate-200/70 animate-pulse" />
          ))}
        </div>
      ) : shown.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-12 text-center text-slate-500">
          No notifications to display.
        </div>
      ) : (
        <div className="space-y-3">
          {shown.map((n) => (
            <div
              key={n.id}
              className={`rounded-2xl border p-5 transition flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
                n.is_read ? "bg-white border-slate-200/80" : "bg-indigo-50/40 border-indigo-200 shadow-soft"
              }`}
            >
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  {!n.is_read && <span className="w-2 h-2 rounded-full bg-[#4338CA]" />}
                  <span className="font-bold text-sm text-slate-900">{n.title}</span>
                  {n.confidence_score != null && (
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-indigo-100 text-[#4338CA]">
                      {n.confidence_score}%
                    </span>
                  )}
                  {n.email_simulated && (
                    <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                      <MailCheck className="w-3 h-3" /> Email alert logged
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-600">{n.message}</p>
                <div className="text-[11px] text-slate-400">{new Date(n.created_at).toLocaleString()}</div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {!n.is_read && (
                  <button
                    onClick={() => markRead(n.id)}
                    className="px-3 py-2 rounded-xl text-xs font-semibold border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                  >
                    Mark Read
                  </button>
                )}
                {n.action_url && (
                  <Link
                    to={n.action_url}
                    onClick={() => {
                      if (!n.is_read) markRead(n.id);
                    }}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold text-white bg-[#4338CA] hover:bg-indigo-800"
                  >
                    Open
                    <ExternalLink className="w-3.5 h-3.5" />
                  </Link>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
