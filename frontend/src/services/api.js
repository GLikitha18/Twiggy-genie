const API_BASE =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '');

export async function api(path, { token, ...options } = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch (issue) {
    if (issue instanceof TypeError) {
      throw new Error(`Could not reach the API at ${API_BASE}. Check that the backend is running and CORS allows this app origin.`);
    }
    throw issue;
  }
  let payload = null;
  if (response.status !== 204) {
    try {
      payload = await response.json();
    } catch {
      if (response.ok) throw new Error('The API returned an invalid JSON response.');
    }
  }
  if (!response.ok) {
    const message = payload?.detail || `Request failed (${response.status})`;
    throw new Error(message);
  }
  return payload;
}

export { API_BASE };
