import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Bell,
  Bot,
  LayoutDashboard,
  LogOut,
  Menu,
  PackageCheck,
  PlusCircle,
  SearchCheck,
  ShieldAlert,
  Sparkles,
  UserCheck,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { AiModeBadge } from "./StatusBadge";

export default function Navbar() {
  const { user, aiMode, unreadCount, logout, demoLogin } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = user
    ? [
        { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
        { to: "/report-lost", label: "Report Lost", icon: PlusCircle },
        { to: "/report-found", label: "Report Found", icon: SearchCheck },
        { to: "/matches", label: "AI Matches", icon: Sparkles },
        { to: "/recovery", label: "Recovery", icon: PackageCheck },
        ...(user.role === "admin" ? [{ to: "/admin", label: "Admin", icon: ShieldAlert }] : []),
      ]
    : [];

  const handleDemoSwitch = async (persona) => {
    await demoLogin(persona);
    navigate(persona === "admin" ? "/admin" : "/dashboard");
  };

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/85 backdrop-blur-lg">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="w-9 h-9 rounded-xl gradient-primary flex items-center justify-center text-white shadow-glow">
              <Bot className="w-5 h-5" />
            </div>
            <div className="leading-tight">
              <span className="font-extrabold text-lg tracking-tight text-slate-900">FindIt</span>
              <span className="font-extrabold text-lg tracking-tight text-[#4338CA]"> AI</span>
            </div>
          </Link>

          <nav className="hidden lg:flex items-center gap-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = location.pathname === item.to || (item.to !== "/dashboard" && location.pathname.startsWith(item.to));
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-sm font-medium transition-colors ${
                    active
                      ? "bg-indigo-50 text-[#4338CA]"
                      : "text-slate-600 hover:text-slate-900 hover:bg-slate-100/80"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-2.5">
          <div className="hidden md:block">
            <AiModeBadge mode={aiMode} />
          </div>

          {user ? (
            <>
              <Link
                to="/demo"
                className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-teal-50 text-teal-700 border border-teal-200 hover:bg-teal-100 transition"
              >
                <Sparkles className="w-3.5 h-3.5" />
                Live Demo
              </Link>

              <Link
                to="/notifications"
                className="relative p-2 rounded-xl text-slate-600 hover:text-slate-900 hover:bg-slate-100 transition"
                aria-label="Notifications"
              >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-rose-600 text-white text-[10px] font-bold flex items-center justify-center">
                    {unreadCount}
                  </span>
                )}
              </Link>

              {/* Quick Demo Persona Switcher for Judges */}
              <div className="hidden xl:flex items-center gap-1 bg-slate-100 p-1 rounded-xl">
                {["owner", "finder", "admin"].map((p) => {
                  const isCurrent =
                    (p === "owner" && user.email === "maya@findit.ai") ||
                    (p === "finder" && user.email === "liam@findit.ai") ||
                    (p === "admin" && user.email === "admin@findit.ai");
                  return (
                    <button
                      key={p}
                      onClick={() => handleDemoSwitch(p)}
                      className={`px-2.5 py-1 rounded-lg text-xs font-semibold capitalize transition ${
                        isCurrent ? "bg-white text-[#4338CA] shadow-sm" : "text-slate-600 hover:text-slate-900"
                      }`}
                    >
                      {p}
                    </button>
                  );
                })}
              </div>

              <div className="hidden sm:flex items-center gap-2 pl-2 border-l border-slate-200">
                <div
                  className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold"
                  style={{ backgroundColor: user.avatar_color || "#4338CA" }}
                >
                  {user.name
                    .split(" ")
                    .map((s) => s[0])
                    .join("")
                    .slice(0, 2)
                    .toUpperCase()}
                </div>
                <div className="leading-tight">
                  <div className="text-xs font-semibold text-slate-900">{user.name}</div>
                  <div className="text-[11px] text-slate-500 capitalize">{user.role}</div>
                </div>
                <button
                  onClick={() => {
                    logout();
                    navigate("/");
                  }}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition"
                  title="Log out"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                to="/demo"
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs sm:text-sm font-semibold text-teal-700 bg-teal-50 border border-teal-200 hover:bg-teal-100 transition"
              >
                <Sparkles className="w-4 h-4" />
                Try Live Demo
              </Link>
              <Link
                to="/login"
                className="px-3.5 py-2 rounded-xl text-sm font-semibold text-slate-700 hover:bg-slate-100 transition"
              >
                Log in
              </Link>
              <Link
                to="/register"
                className="px-4 py-2 rounded-xl text-sm font-semibold text-white bg-[#4338CA] hover:bg-indigo-800 shadow-sm transition"
              >
                Get Started
              </Link>
            </div>
          )}

          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="lg:hidden p-2 rounded-xl text-slate-600 hover:bg-slate-100"
            aria-label="Menu"
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="lg:hidden border-t border-slate-200 bg-white px-4 py-3 space-y-2">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100">
            <AiModeBadge mode={aiMode} />
            {user && (
              <span className="text-xs font-medium text-slate-600 flex items-center gap-1">
                <UserCheck className="w-3.5 h-3.5 text-teal-600" /> {user.name}
              </span>
            )}
          </div>
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium text-slate-700 hover:bg-indigo-50 hover:text-[#4338CA]"
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </Link>
            );
          })}
          {user && (
            <div className="pt-2 border-t border-slate-100 flex items-center justify-between gap-2">
              <div className="flex gap-1">
                {["owner", "finder", "admin"].map((p) => (
                  <button
                    key={p}
                    onClick={() => {
                      handleDemoSwitch(p);
                      setMobileOpen(false);
                    }}
                    className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-slate-100 text-slate-700 capitalize"
                  >
                    Demo: {p}
                  </button>
                ))}
              </div>
              <button
                onClick={() => {
                  logout();
                  setMobileOpen(false);
                  navigate("/");
                }}
                className="px-3 py-1 rounded-lg text-xs font-semibold text-rose-600 bg-rose-50"
              >
                Logout
              </button>
            </div>
          )}
        </div>
      )}
    </header>
  );
}
