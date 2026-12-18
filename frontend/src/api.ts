export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const requestPath = path.startsWith("/") ? path : `/${path}`;
  const response = await fetch(`/api${requestPath}`, {
    ...options,
    headers: {"Content-Type": "application/json", "X-Alaav-Key": "", ...options.headers},
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}
