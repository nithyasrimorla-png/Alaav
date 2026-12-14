const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {"Content-Type": "application/json", "X-Alaav-Key": "", ...options.headers},
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}
