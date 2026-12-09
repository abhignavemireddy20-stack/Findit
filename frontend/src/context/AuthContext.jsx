import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api, getToken, setToken } from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [unreadCount, setUnreadCount] = useState(0);
  const [aiMode, setAiMode] = useState("simulation");

  const refreshNotifications = useCallback(async () => {
    if (!getToken()) {
      setUnreadCount(0);
      return;
    }
    try {
      const notifs = await api.getNotifications();
      setUnreadCount(notifs.filter((n) => !n.is_read).length);
    } catch {
      // ignore
    }
  }, []);

  const loadSession = useCallback(async () => {
    try {
      const health = await api.health();
      setAiMode(health.ai_mode || "simulation");
    } catch {
      // ignore
    }
    const tok = getToken();
    if (!tok) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
      await refreshNotifications();
    } catch {
      setToken("");
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [refreshNotifications]);

  useEffect(() => {
    loadSession();
  }, [loadSession]);

  const loginWithToken = async (res) => {
    setToken(res.access_token);
    setUser(res.user);
    await refreshNotifications();
    return res.user;
  };

  const login = async (email, password) => {
    const res = await api.login({ email, password });
    return loginWithToken(res);
  };

  const register = async (payload) => {
    const res = await api.register(payload);
    return loginWithToken(res);
  };

  const demoLogin = async (persona) => {
    const res = await api.demoLogin(persona);
    return loginWithToken(res);
  };

  const logout = () => {
    setToken("");
    setUser(null);
    setUnreadCount(0);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        aiMode,
        unreadCount,
        login,
        register,
        demoLogin,
        logout,
        refreshNotifications,
        reloadSession: loadSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
