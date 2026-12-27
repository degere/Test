# Contexto del Proyecto: Asistente de IA con RAG, Seguridad y Trazabilidad

> **Instrucción obligatoria para el Agente de IA:**
> Cada vez que tengas una duda, ambigüedad técnica, falta de definición funcional o decisión de arquitectura/seguridad por tomar, **NO asumas ni inventes**. Detente y **realiza preguntas claras y concretas** al usuario antes de continuar o generar código.

---

## 1. Objetivo del Proyecto
Construir un **Asistente de IA con RAG (Retrieval-Augmented Generation)** orientado a portafolio de **AI Engineer**. El sistema debe permitir subir documentos (PDF, Markdown, TXT), indexarlos de forma segura y responder preguntas únicamente con base en la evidencia recuperada, entregando citas verificables y métricas de evaluación automatizada.

---

## 2. Stack Tecnológico (100% Gratuito / Free Tier)
* **Backend:** Python + FastAPI (respuestas en *streaming*, arquitectura modular).
* **LLM y Embeddings:** Google Gemini API (*free tier* vía Google AI Studio) con interfaz desacoplada para poder alternar con Ollama (local) o Groq.
* **Base de Datos Relacional y Vectorial:** PostgreSQL + `pgvector` en **Supabase** (o **Neon**) en su plan gratuito.
* **Búsqueda y Reranking:** Búsqueda híbrida (Vectorial + Full-Text/BM25) + **FlashRank** (o `sentence-transformers` ligero en CPU, sin costo de API).
* **Evaluación de RAG:** `ragas` / `deepeval` o pipeline propio sobre un *dataset* dorado (midiendo *faithfulness*, *context recall*, *answer relevance* y latencia).
* **Frontend:** Next.js / React (desplegado en **Vercel** o **Cloudflare Pages**).
* **Hosting Backend:** **Hugging Face Spaces** (Docker gratuito) o **Render** (free tier).

---

## 3. Decisiones de Arquitectura Confirmadas
* **Autenticación:** JWT propio implementado en FastAPI (aislamiento estricto por `user_id` / *tenant*).
* **Proveedor de IA:** Google Gemini API (*free tier*).
* **Base de Datos:** Supabase (PostgreSQL + `pgvector`).
* **Formatos soportados:** PDF, Markdown (`.md`), TXT (`.txt`) y Word (`.docx`), con límite máximo de **10 MB** por archivo.
* **Separación de repositorios/capas:** Backend y Frontend completamente separados. Se inicia construyendo el **Backend**.

---

## 4. Requisitos Funcionales del MVP
1. **Ingesta segura de documentos:** Carga de PDF/MD/TXT/DOCX (máx. 10 MB), extracción de metadatos (nombre, página, sección) y *chunking* con solapamiento.
2. **Búsqueda Híbrida + Reranking:** Combinación de similitud semántica + búsqueda léxica y reordenamiento local.
3. **Generación con Grounding y Citas:** El modelo debe citar la fuente exacta (`[Fuente: archivo, pág. X]`) y responder *"No tengo información suficiente en los documentos"* si no hay contexto relevante.
4. **Evaluación Automatizada:** Script/pipeline reproducible para medir la calidad del RAG ante cambios de *chunking* o *prompts*.
5. **Observabilidad:** Registro de latencia, consumo de tokens y trazabilidad de consultas (sin almacenar datos sensibles en texto plano).

---

## 4. Seguridad y Cumplimiento Normativo (Leyes de Chile)
El diseño, código, manejo de datos y despliegue deben regirse por el marco legal chileno vigente:

* **Ley N° 21.663 (Ley Marco de Ciberseguridad):**
  * Aplicar **seguridad por diseño** y gestión de riesgos desde la arquitectura.
  * Implementar **logs de auditoría** (accesos, subida/eliminación de documentos, errores de autenticación) sin exponer secretos ni contenido sensible.
  * Contar con manejo controlado de errores (sin filtrar *stack traces* al cliente) y *rate limiting* básico.
* **Ley N° 21.459 (Ley sobre Delitos Informáticos):**
  * Control estricto de acceso y autorización (**aislamiento por usuario/tenant** en base de datos y vectores para evitar acceso ilícito a documentos ajenos).
  * Validación y sanitización estricta de archivos subidos (tipo MIME, tamaño máximo, prevención de *path traversal* e inyección de *prompts* / *SQL injection*).
* **Ley N° 19.628 y Ley N° 21.719 (Protección de Datos Personales):**
  * **Minimización de datos:** almacenar solo lo estrictamente necesario.
  * **Cifrado en tránsito (HTTPS/TLS)** y uso de variables de entorno/secretos seguros (nunca *hardcodear* API keys).
  * **Derecho de supresión:** al eliminar un documento o usuario, deben eliminarse efectivamente tanto el archivo como sus *chunks* y *embeddings* asociados en `pgvector`.
  * **Transparencia:** advertir al usuario cuando se envían fragmentos de texto a APIs externas de IA (ej. Gemini API) y evitar enviar PII innecesaria.

---

## 5. Reglas de Trabajo para el Agente
1. **Pregunta primero ante cualquier duda:** si falta definir un esquema de BD, método de autenticación, formato de respuesta o criterio de seguridad, pregunta antes de implementar.
2. **Código limpio y verificable:** prioriza tipado estricto, pruebas unitarias/integración en lógica crítica (permisos, ingesta, evaluación) y documentación clara.
3. **Sin costos ocultos:** cualquier librería o servicio propuesto debe respetar el presupuesto $0.
