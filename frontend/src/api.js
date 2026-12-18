const API_BASE = import.meta.env.VITE_API_URL || "";

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (options.token) {
    headers.Authorization = `Bearer ${options.token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method || "GET",
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.detail || `Request failed (${response.status})`);
  }
  return payload;
}

export function getConfig() {
  return request("/api/config");
}

export function login(username, password) {
  return request("/api/auth/login", {
    method: "POST",
    body: { username, password },
  });
}

export function register(username, fullName, password) {
  return request("/api/auth/register", {
    method: "POST",
    body: {
      username,
      full_name: fullName,
      password,
      confirm_password: password,
    },
  });
}

export function getMe(token) {
  return request("/api/me", { token });
}

export function getCatalog() {
  return request("/api/catalog");
}

export function getOrders(token) {
  return request("/api/orders", { token });
}

export function createOrder(token, deliveryArea, items) {
  return request("/api/orders", {
    method: "POST",
    token,
    body: { delivery_area: deliveryArea, items },
  });
}
