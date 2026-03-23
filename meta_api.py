import os, httpx, logging

log = logging.getLogger(__name__)
TOKEN = os.getenv("META_ACCESS_TOKEN", "")
URL   = "https://graph.instagram.com/v19.0"

async def delete_comment(comment_id: str) -> bool:
    if not TOKEN:
        log.warning("META_ACCESS_TOKEN no configurado")
        return False
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.delete(f"{URL}/{comment_id}", params={"access_token": TOKEN})
            r.raise_for_status()
            return r.json().get("success", False)
        except Exception as e:
            log.error(f"Error eliminando comentario: {e}")
            return False

async def get_comments(media_id: str, limit=50):
    if not TOKEN:
        return []
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            r = await client.get(f"{URL}/{media_id}/comments",
                params={"access_token": TOKEN,
                        "fields": "id,text,username,timestamp",
                        "limit": limit})
            r.raise_for_status()
            return r.json().get("data", [])
        except Exception as e:
            log.error(f"Error obteniendo comentarios: {e}")
            return []