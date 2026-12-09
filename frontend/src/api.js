const API_BASE = "";

export function getToken() {
  return localStorage.getItem("findit_token") || "";
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("findit_token", token);
  } else {
    localStorage.removeItem("findit_token");
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore json parse error
    }
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export const api = {
  health: () => request("/api/health"),
  register: (body) => request("/api/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body) => request("/api/auth/login", { method: "POST", body: JSON.stringify(body) }),
  demoLogin: (persona) => request(`/api/auth/demo-login/${persona}`, { method: "POST" }),
  me: () => request("/api/auth/me"),

  uploadImage: async (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return request("/api/uploads/image", { method: "POST", body: fd });
  },

  getLostItems: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/lost-items${qs ? `?${qs}` : ""}`);
  },
  createLostItem: (body) => request("/api/lost-items", { method: "POST", body: JSON.stringify(body) }),

  getFoundItems: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/found-items${qs ? `?${qs}` : ""}`);
  },
  createFoundItem: (body) => request("/api/found-items", { method: "POST", body: JSON.stringify(body) }),

  getMatches: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/matches${qs ? `?${qs}` : ""}`);
  },
  getMatch: (id) => request(`/api/matches/${id}`),
  decideMatch: (id, decision) => request(`/api/matches/${id}/decision?decision=${decision}`, { method: "POST" }),

  startVerification: (matchId) => request(`/api/matches/${matchId}/verify/start`, { method: "POST" }),
  getVerificationQuestions: (matchId) => request(`/api/matches/${matchId}/verify/questions`),
  submitVerification: (matchId, answers) =>
    request(`/api/matches/${matchId}/verify/submit`, { method: "POST", body: JSON.stringify({ answers }) }),
  getVerificationHistory: (matchId) => request(`/api/matches/${matchId}/verify/history`),

  getNotifications: () => request("/api/notifications"),
  markNotificationRead: (id) => request(`/api/notifications/${id}/read`, { method: "POST" }),
  markAllNotificationsRead: () => request("/api/notifications/read-all", { method: "POST" }),

  getRecoveries: () => request("/api/recoveries"),
  getRecovery: (id) => request(`/api/recoveries/${id}`),
  scheduleHandover: (id, body) => request(`/api/recoveries/${id}/schedule`, { method: "POST", body: JSON.stringify(body) }),
  sendRecoveryMessage: (id, message) =>
    request(`/api/recoveries/${id}/messages`, { method: "POST", body: JSON.stringify({ message }) }),
  confirmRecovery: (id) => request(`/api/recoveries/${id}/confirm`, { method: "POST" }),
  closeRecovery: (id) => request(`/api/recoveries/${id}/close`, { method: "POST" }),

  getAnalytics: () => request("/api/analytics/overview"),

  getAdminOverview: () => request("/api/admin/overview"),
  adminReviewMatch: (id, body) =>
    request(`/api/admin/matches/${id}/review`, { method: "POST", body: JSON.stringify(body) }),
  adminUpdateUser: (id, body) =>
    request(`/api/admin/users/${id}`, { method: "PATCH", body: JSON.stringify(body) }),

  getDemoAccounts: () => request("/api/demo/accounts"),
  resetDemo: () => request("/api/demo/reset", { method: "POST" }),
  runLaptopScenario: () => request("/api/demo/run-laptop-scenario", { method: "POST" }),
};
