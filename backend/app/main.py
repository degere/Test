from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers import auth, chat, documents

settings = get_settings()

app = FastAPI(
    title="RAG Assistant API",
    description="Asistente de IA con RAG, búsqueda híbrida, citas y cumplimiento de seguridad.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)


@app.get("/health", tags=["Sistema"])
async def health_check() -> dict[str, str]:
    """Verifica que el servicio esté operativo."""
    return {"status": "ok"}
