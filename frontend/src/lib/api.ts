const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface DocumentItem {
  id: string;
  filename: string;
  mime_type: string;
  file_size_bytes: number;
  status: string;
}

export interface Citation {
  filename: string;
  page: number | string;
  score: number;
}

export interface QueryResponse {
  answer: string;
  citations: Citation[];
  latency_ms: number;
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Error de conexión con el servidor." }));
    throw new Error(err.detail || "Ocurrió un error inesperado.");
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export async function authRequest(
  endpoint: "login" | "register",
  email: string,
  password: string
): Promise<{ access_token: string }> {
  const res = await fetch(`${API_URL}/auth/${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  return handleResponse(res);
}

export async function listDocuments(token: string): Promise<DocumentItem[]> {
  const res = await fetch(`${API_URL}/documents`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return handleResponse(res);
}

export async function uploadDocument(token: string, file: File): Promise<DocumentItem> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_URL}/documents/upload`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: formData,
  });
  return handleResponse(res);
}

export async function deleteDocument(token: string, docId: string): Promise<void> {
  const res = await fetch(`${API_URL}/documents/${docId}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${token}` },
  });
  return handleResponse(res);
}

export async function queryRag(token: string, question: string): Promise<QueryResponse> {
  const res = await fetch(`${API_URL}/chat/query`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ question }),
  });
  return handleResponse(res);
}
