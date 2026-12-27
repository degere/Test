from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm import embed_texts

_ranker = None
_ranker_unavailable = False


def _get_ranker():
    """Carga perezosa de FlashRank; si falla por incompatibilidad, usa fallback RRF."""
    global _ranker, _ranker_unavailable
    if _ranker_unavailable:
        return None
    if _ranker is None:
        try:
            from flashrank import Ranker

            _ranker = Ranker(model_name="ms-marco-MiniLM-L-12-v2", cache_dir="/tmp/flashrank")
        except Exception:
            _ranker_unavailable = True
            return None
    return _ranker


async def hybrid_search_and_rerank(
    db: AsyncSession,
    user_id: UUID,
    query: str,
    top_k_candidates: int = 15,
    top_n_final: int = 5,
) -> list[dict[str, Any]]:
    """
    Ejecuta búsqueda híbrida (Vectorial + Full-Text en español) aislada por user_id
    y reordena los resultados con FlashRank (o fallback a RRF score).
    """
    query_embedding = embed_texts([query])[0]
    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

    sql = text("""
        WITH vector_search AS (
            SELECT id, content, metadata,
                   ROW_NUMBER() OVER (ORDER BY embedding <=> CAST(:embedding AS vector)) AS rank_v
            FROM document_chunks
            WHERE user_id = :user_id
            ORDER BY embedding <=> CAST(:embedding AS vector)
            LIMIT :limit_k
        ),
        fts_search AS (
            SELECT id, content, metadata,
                   ROW_NUMBER() OVER (
                       ORDER BY ts_rank(to_tsvector('spanish', content), plainto_tsquery('spanish', :query)) DESC
                   ) AS rank_f
            FROM document_chunks
            WHERE user_id = :user_id
              AND to_tsvector('spanish', content) @@ plainto_tsquery('spanish', :query)
            LIMIT :limit_k
        )
        SELECT
            COALESCE(v.id, f.id) AS id,
            COALESCE(v.content, f.content) AS content,
            COALESCE(v.metadata, f.metadata) AS metadata,
            (COALESCE(1.0 / (60 + v.rank_v), 0.0) + COALESCE(1.0 / (60 + f.rank_f), 0.0)) AS rrf_score
        FROM vector_search v
        FULL OUTER JOIN fts_search f ON v.id = f.id
        ORDER BY rrf_score DESC
        LIMIT :limit_k;
    """)

    result = await db.execute(
        sql,
        {"embedding": embedding_str, "user_id": str(user_id), "query": query, "limit_k": top_k_candidates},
    )
    rows = result.mappings().all()

    if not rows:
        return []

    ranker = _get_ranker()
    if ranker is not None:
        from flashrank import RerankRequest

        passages = [{"id": str(r["id"]), "text": r["content"], "meta": r["metadata"]} for r in rows]
        reranked = ranker.rerank(RerankRequest(query=query, passages=passages))
        return [
            {"id": item["id"], "content": item["text"], "metadata": item["meta"], "score": item["score"]}
            for item in reranked[:top_n_final]
        ]

    return [
        {"id": str(r["id"]), "content": r["content"], "metadata": r["metadata"], "score": float(r["rrf_score"])}
        for r in rows[:top_n_final]
    ]
