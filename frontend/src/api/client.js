const API_BASE = process.env.REACT_APP_API_URL || 'http://127.0.0.1:8000/api';

export const getMediaUrl = (path) => {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://') || path.startsWith('data:')) return path;
  const hostRoot = API_BASE.replace(/\/api\/?$/, '');
  return `${hostRoot}${path.startsWith('/') ? '' : '/'}${path}`;
};

const getTokens = () => {
  try {
    return JSON.parse(localStorage.getItem('cc_tokens') || 'null');
  } catch {
    return null;
  }
};

export const setTokens = (tokens) => {
  if (tokens) {
    localStorage.setItem('cc_tokens', JSON.stringify(tokens));
  } else {
    localStorage.removeItem('cc_tokens');
  }
};

async function refreshAccessToken() {
  const tokens = getTokens();
  if (!tokens?.refresh) return null;
  try {
    const res = await fetch(`${API_BASE}/auth/token/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: tokens.refresh }),
    });
    if (!res.ok) return null;
    const data = await res.json();
    const updated = { ...tokens, access: data.access, ...(data.refresh ? { refresh: data.refresh } : {}) };
    setTokens(updated);
    return updated.access;
  } catch {
    return null;
  }
}

export async function apiRequest(endpoint, { method = 'GET', body = null, isFormData = false, auth = true } = {}) {
  const url = `${API_BASE}${endpoint}`;
  const buildHeaders = (accessToken) => {
    const headers = {};
    if (!isFormData) headers['Content-Type'] = 'application/json';
    if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`;
    return headers;
  };

  let tokens = getTokens();
  let res = await fetch(url, {
    method,
    headers: buildHeaders(tokens?.access),
    body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
  });

  if (res.status === 401 && auth && tokens?.refresh) {
    const newAccess = await refreshAccessToken();
    if (newAccess) {
      res = await fetch(url, {
        method,
        headers: buildHeaders(newAccess),
        body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
      });
    }
  }

  let data = null;
  const text = await res.text();
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (!res.ok) {
    const msg =
      data?.error ||
      data?.detail ||
      (typeof data === 'object' && data ? Object.values(data).flat().join(' ') : '') ||
      `Request failed (${res.status})`;
    const err = new Error(msg);
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
}

export const api = {
  get: (endpoint, opts) => apiRequest(endpoint, { ...opts, method: 'GET' }),
  post: (endpoint, body, opts) => apiRequest(endpoint, { ...opts, method: 'POST', body }),
  put: (endpoint, body, opts) => apiRequest(endpoint, { ...opts, method: 'PUT', body }),
  patch: (endpoint, body, opts) => apiRequest(endpoint, { ...opts, method: 'PATCH', body }),
  del: (endpoint, body, opts) => apiRequest(endpoint, { ...opts, method: 'DELETE', body }),
};
