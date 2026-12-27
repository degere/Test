"use client";

import React, { useEffect, useState } from "react";
import {
  authRequest,
  Citation,
  deleteDocument,
  DocumentItem,
  listDocuments,
  queryRag,
  uploadDocument,
} from "../lib/api";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  latencyMs?: number;
}

type FontScale = "text-sm" | "text-base" | "text-lg";

export default function HomePage() {
  const [darkMode, setDarkMode] = useState(true);
  const [fontScale, setFontScale] = useState<FontScale>("text-base");
  const [token, setToken] = useState<string | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [authLoading, setAuthLoading] = useState(false);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [uploading, setUploading] = useState(false);
  const [docError, setDocError] = useState<string | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    const savedToken = localStorage.getItem("rag_token");
    const savedTheme = localStorage.getItem("rag_theme");
    if (savedTheme === "light") setDarkMode(false);
    if (savedToken) {
      setToken(savedToken);
      loadDocs(savedToken);
    }
  }, []);

  const toggleTheme = () => {
    const next = !darkMode;
    setDarkMode(next);
    localStorage.setItem("rag_theme", next ? "dark" : "light");
  };

  async function loadDocs(jwt: string) {
    try {
      const docs = await listDocuments(jwt);
      setDocuments(docs);
    } catch {
      setToken(null);
      localStorage.removeItem("rag_token");
    }
  }

  async function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    setAuthError(null);
    setAuthLoading(true);
    try {
      const res = await authRequest(authMode, email, password);
      localStorage.setItem("rag_token", res.access_token);
      setToken(res.access_token);
      await loadDocs(res.access_token);
    } catch (err: unknown) {
      setAuthError(err instanceof Error ? err.message : "Error de autenticación.");
    } finally {
      setAuthLoading(false);
    }
  }

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || !token) return;
    setDocError(null);
    setUploading(true);
    try {
      await uploadDocument(token, file);
      await loadDocs(token);
    } catch (err: unknown) {
      setDocError(err instanceof Error ? err.message : "Error al subir archivo.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  }

  async function handleDelete(docId: string) {
    if (!token) return;
    try {
      await deleteDocument(token, docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
    } catch (err: unknown) {
      setDocError(err instanceof Error ? err.message : "No se pudo eliminar.");
    }
  }

  async function handleAsk(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim() || !token || asking) return;
    const userQ = question.trim();
    setQuestion("");
    setMessages((prev) => [...prev, { role: "user", content: userQ }]);
    setAsking(true);
    try {
      const res = await queryRag(token, userQ);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          citations: res.citations,
          latencyMs: res.latency_ms,
        },
      ]);
    } catch (err: unknown) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: err instanceof Error ? err.message : "Error al consultar el asistente.",
        },
      ]);
    } finally {
      setAsking(false);
    }
  }

  function handleLogout() {
    localStorage.removeItem("rag_token");
    setToken(null);
    setDocuments([]);
    setMessages([]);
  }

  const bgMain = darkMode ? "bg-slate-950 text-slate-100" : "bg-slate-50 text-slate-900";
  const bgCard = darkMode ? "bg-slate-900 border-slate-800" : "bg-white border-slate-200";
  const bgInput = darkMode
    ? "bg-slate-800 border-slate-700 text-slate-100 placeholder-slate-400"
    : "bg-white border-slate-300 text-slate-900 placeholder-slate-500";

  return (
    <div className={`min-h-screen flex flex-col transition-colors duration-200 ${bgMain} ${fontScale}`}>
      {/* Header con controles de Accesibilidad y Tema */}
      <header className={`border-b px-6 py-3 flex flex-wrap items-center justify-between gap-4 ${bgCard}`}>
        <div className="flex items-center gap-3">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white font-bold">
            IA
          </span>
          <h1 className="font-semibold tracking-tight">Asistente RAG Seguro</h1>
        </div>

        <nav aria-label="Controles de accesibilidad y sesión" className="flex items-center gap-3">
          <div className="flex items-center gap-1 border rounded-lg px-2 py-1 border-slate-700/40" role="group" aria-label="Tamaño de texto">
            <span className="text-xs opacity-75 mr-1">Texto:</span>
            <button
              type="button"
              onClick={() => setFontScale("text-sm")}
              aria-label="Texto pequeño"
              className={`px-2 py-0.5 rounded text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 ${fontScale === "text-sm" ? "bg-indigo-600 text-white" : ""}`}
            >
              A-
            </button>
            <button
              type="button"
              onClick={() => setFontScale("text-base")}
              aria-label="Texto normal"
              className={`px-2 py-0.5 rounded text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 ${fontScale === "text-base" ? "bg-indigo-600 text-white" : ""}`}
            >
              A
            </button>
            <button
              type="button"
              onClick={() => setFontScale("text-lg")}
              aria-label="Texto grande"
              className={`px-2 py-0.5 rounded text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 ${fontScale === "text-lg" ? "bg-indigo-600 text-white" : ""}`}
            >
              A+
            </button>
          </div>

          <button
            type="button"
            onClick={toggleTheme}
            aria-label={darkMode ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
            className="px-3 py-1.5 rounded-lg border border-slate-700/50 text-xs font-medium hover:bg-indigo-600/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
          >
            {darkMode ? "☀️ Modo Claro" : "🌙 Modo Oscuro"}
          </button>

          {token && (
            <button
              type="button"
              onClick={handleLogout}
              className="px-3 py-1.5 rounded-lg bg-rose-600/90 hover:bg-rose-600 text-white text-xs font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-rose-500"
            >
              Cerrar sesión
            </button>
          )}
        </nav>
      </header>

      {/* Vista de Login / Registro */}
      {!token ? (
        <main className="flex-1 flex items-center justify-center p-6">
          <section className={`w-full max-w-md rounded-2xl border p-6 shadow-xl ${bgCard}`}>
            <h2 className="text-xl font-bold mb-1">
              {authMode === "login" ? "Iniciar sesión" : "Crear cuenta"}
            </h2>
            <p className="text-xs opacity-75 mb-5">
              Tus documentos están aislados por usuario (Ley N° 21.459 y N° 21.719).
            </p>

            <form onSubmit={handleAuth} className="space-y-4">
              <div>
                <label htmlFor="email" className="block text-xs font-medium mb-1">
                  Correo electrónico
                </label>
                <input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className={`w-full rounded-lg border px-3 py-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 ${bgInput}`}
                  placeholder="tu@correo.cl"
                />
              </div>

              <div>
                <label htmlFor="password" className="block text-xs font-medium mb-1">
                  Contraseña (mín. 8 caracteres)
                </label>
                <input
                  id="password"
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className={`w-full rounded-lg border px-3 py-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 ${bgInput}`}
                  placeholder="••••••••"
                />
              </div>

              {authError && (
                <p role="alert" className="text-xs text-rose-400 bg-rose-950/40 border border-rose-800/50 rounded-lg p-2.5">
                  {authError}
                </p>
              )}

              <button
                type="submit"
                disabled={authLoading}
                className="w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium py-2.5 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
              >
                {authLoading ? "Procesando..." : authMode === "login" ? "Entrar" : "Registrarme"}
              </button>
            </form>

            <button
              type="button"
              onClick={() => {
                setAuthMode(authMode === "login" ? "register" : "login");
                setAuthError(null);
              }}
              className="mt-4 w-full text-center text-xs text-indigo-400 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 rounded"
            >
              {authMode === "login"
                ? "¿No tienes cuenta? Regístrate aquí"
                : "¿Ya tienes cuenta? Inicia sesión"}
            </button>
          </section>
        </main>
      ) : (
        /* Workspace Principal */
        <div className="flex-1 grid grid-cols-1 md:grid-cols-12 overflow-hidden">
          {/* Sidebar de Documentos */}
          <aside className={`md:col-span-4 lg:col-span-3 border-r p-4 flex flex-col gap-4 ${bgCard}`}>
            <div>
              <h2 className="font-semibold mb-2">Tus Documentos</h2>
              <label
                htmlFor="file-upload"
                className="flex items-center justify-center w-full rounded-xl border-2 border-dashed border-indigo-500/60 p-3 text-xs font-medium cursor-pointer hover:bg-indigo-600/10 transition focus-within:ring-2 focus-within:ring-indigo-500"
              >
                {uploading ? "Indexando..." : "+ Subir PDF, DOCX, MD o TXT (máx. 10 MB)"}
                <input
                  id="file-upload"
                  type="file"
                  accept=".pdf,.docx,.md,.txt"
                  onChange={handleUpload}
                  disabled={uploading}
                  className="sr-only"
                />
              </label>
            </div>

            {/* Aviso de Privacidad Ley 21.719 */}
            <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-xs opacity-90">
              <strong>Privacidad (Ley 21.719):</strong> Los fragmentos relevantes se envían a Google Gemini API para responder. Puedes eliminar tus archivos y vectores en cualquier momento.
            </div>

            {docError && (
              <p role="alert" className="text-xs text-rose-400 bg-rose-950/40 border border-rose-800/50 rounded-lg p-2">
                {docError}
              </p>
            )}

            <ul className="flex-1 overflow-y-auto space-y-2" aria-label="Lista de documentos subidos">
              {documents.length === 0 ? (
                <li className="text-xs opacity-60">Aún no has subido documentos.</li>
              ) : (
                documents.map((doc) => (
                  <li
                    key={doc.id}
                    className={`flex items-center justify-between gap-2 rounded-lg border p-2.5 text-xs ${bgInput}`}
                  >
                    <div className="truncate">
                      <p className="font-medium truncate">{doc.filename}</p>
                      <p className="opacity-60">{(doc.file_size_bytes / 1024).toFixed(1)} KB</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDelete(doc.id)}
                      aria-label={`Eliminar ${doc.filename}`}
                      className="text-rose-400 hover:text-rose-300 px-2 py-1 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-rose-500"
                    >
                      Eliminar
                    </button>
                  </li>
                ))
              )}
            </ul>
          </aside>

          {/* Área de Chat RAG */}
          <main className="md:col-span-8 lg:col-span-9 flex flex-col h-[calc(100vh-57px)]">
            <div
              className="flex-1 overflow-y-auto p-6 space-y-4"
              aria-live="polite"
              aria-label="Historial de conversación"
            >
              {messages.length === 0 && (
                <div className="h-full flex items-center justify-center text-center opacity-60">
                  <p>Sube un documento en el panel izquierdo y haz una pregunta para comenzar.</p>
                </div>
              )}

              {messages.map((msg, idx) => (
                <article
                  key={idx}
                  className={`max-w-3xl rounded-2xl p-4 border ${
                    msg.role === "user"
                      ? "ml-auto bg-indigo-600 text-white border-indigo-500"
                      : `${bgCard}`
                  }`}
                >
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>

                  {msg.citations && msg.citations.length > 0 && (
                    <div className="mt-3 pt-2 border-t border-slate-700/40 flex flex-wrap gap-2">
                      {msg.citations.map((c, cIdx) => (
                        <span
                          key={cIdx}
                          className="inline-flex items-center rounded-md bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 px-2 py-0.5 text-xs"
                        >
                          📄 {c.filename} (pág. {c.page})
                        </span>
                      ))}
                      {msg.latencyMs !== undefined && (
                        <span className="ml-auto text-xs opacity-60">{msg.latencyMs} ms</span>
                      )}
                    </div>
                  )}
                </article>
              ))}

              {asking && (
                <div className={`max-w-xs rounded-2xl p-3 border text-xs opacity-75 ${bgCard}`}>
                  Buscando evidencia y generando respuesta...
                </div>
              )}
            </div>

            <form onSubmit={handleAsk} className={`border-t p-4 flex gap-3 ${bgCard}`}>
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Pregunta algo sobre tus documentos..."
                aria-label="Escribe tu pregunta"
                className={`flex-1 rounded-xl border px-4 py-2.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 ${bgInput}`}
              />
              <button
                type="submit"
                disabled={asking || !question.trim()}
                className="rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-5 py-2.5 font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
              >
                Enviar
              </button>
            </form>
          </main>
        </div>
      )}
    </div>
  );
}
