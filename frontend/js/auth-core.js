
const API_BASE_URL = "http://127.0.0.1:8000";


const AUTH_STORAGE_KEY = "clarityvision_auth";



function saveAuth(token, login, role) {
  const data = { token, login, role };
  try {
    localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(data));
  } catch (e) {
    console.error("saveAuth error", e);
  }
}

function getAuthInternal() {
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const data = JSON.parse(raw);
    if (!data || !data.token) return null;
    return data;
  } catch (e) {
    console.error("getAuthInternal error", e);
    return null;
  }
}

function clearAuthInternal() {
  try {
    localStorage.removeItem(AUTH_STORAGE_KEY);
  } catch (e) {
    console.error("clearAuthInternal error", e);
  }
}



async function apiRequest(path, options = {}) {
  const url = API_BASE_URL + path;

  const auth = getAuthInternal();
  const headers = {
    Accept: "application/json",
    ...(options.headers || {}),
  };

  let body = options.body;
  if (body && typeof body === "object" && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }

  if (auth && auth.token) {
    headers["Authorization"] = `Bearer ${auth.token}`;
  }

  let resp;
  try {
    resp = await fetch(url, {
      method: options.method || "GET",
      headers,
      body,
    });
  } catch (e) {
    console.error("apiRequest network error", e);
    throw new Error("Network error");
  }

  let data = null;
  const ct = resp.headers.get("Content-Type") || "";
  if (ct.includes("application/json")) {
    try {
      data = await resp.json();
    } catch (e) {
      data = null;
    }
  } else {
    try {
      data = await resp.text();
    } catch (e) {
      data = null;
    }
  }

  if (resp.status === 401 || resp.status === 403) {
    clearAuthInternal();
    const msg =
      (data && data.detail) ||
      (typeof data === "string" ? data : "Not authorized");
    throw new Error(msg);
  }

  if (!resp.ok) {
    const msg =
      (data && data.detail) ||
      (typeof data === "string" ? data : "Request failed");
    throw new Error(msg);
  }

  return data;
}



async function loginUser(login, password) {
  const payload = { login, password };
  const data = await apiRequest("/api/auth/login", {
    method: "POST",
    body: payload,
  });

  if (!data || !data.token || !data.user) {
    throw new Error("Invalid login response");
  }

  saveAuth(data.token, data.user.login, data.user.role);
  return data.user;
}

async function registerUser(login, password) {
  const payload = { login, password };
  const user = await apiRequest("/api/auth/register", {
    method: "POST",
    body: payload,
  });
  return user;
}

async function resetPassword(login, password) {
  const payload = { login, password };
  const res = await apiRequest("/api/auth/reset-password", {
    method: "POST",
    body: payload,
  });
  return res;
}

async function fetchCurrentUser() {
  const user = await apiRequest("/api/auth/me", {
    method: "GET",
  });
  return user;
}


async function requireAuth(requiredRole = null) {
  const auth = getAuthInternal();
  if (!auth || !auth.token) {
    window.location.href = "../auth/index.html";
    return null;
  }

  let user;
  try {
    user = await fetchCurrentUser();
  } catch (e) {
    console.error("requireAuth: failed to fetch current user", e);
    clearAuthInternal();
    window.location.href = "../auth/index.html";
    return null;
  }

  if (requiredRole && user.role !== requiredRole) {
    if (user.role === "admin") {
      window.location.href = "../admin/index.html";
    } else {
      window.location.href = "../client/index.html";
    }
    return null;
  }

  return user;
}

async function logoutUser() {
  try {
    await apiRequest("/api/auth/logout", {
      method: "POST",
    });
  } catch (e) {
    console.warn("logoutUser: error during logout", e);
  } finally {
    clearAuthInternal();
    window.location.href = "../auth/index.html";
  }
}


function logout() {
  return logoutUser();
}

const ClarityAuth = {
  API_BASE_URL,
  loginUser,
  registerUser,
  resetPassword,
  fetchCurrentUser,
  requireAuth,
  logoutUser,
  logout, 
  getAuth: getAuthInternal,
  clearAuth: clearAuthInternal,
};

window.ClarityAuth = ClarityAuth;

