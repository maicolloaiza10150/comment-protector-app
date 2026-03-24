import os, httpx, logging
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger(__name__)
URL = "https://graph.instagram.com/v19.0"

def get_token():
    return os.getenv("META_ACCESS_TOKEN", "")

def get_user_id():
    return os.getenv("INSTAGRAM_USER_ID", "17841466411634313")

async def delete_comment(comment_id: str) -> bool:
    if not get_token():
        log.warning("META_ACCESS_TOKEN no configurado")
        return False
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.delete(
                f"{URL}/{comment_id}",
                params={"access_token": get_token()}
            )
            r.raise_for_status()
            return r.json().get("success", False)
        except Exception as e:
            log.error(f"Error eliminando comentario: {e}")
            return False

async def get_comments(media_id: str, limit=50):
    if not get_token():
        return []
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            r = await client.get(
                f"{URL}/{media_id}/comments",
                params={
                    "access_token": get_token(),
                    "fields": "id,text,username,timestamp",
                    "limit": limit
                }
            )
            r.raise_for_status()
            return r.json().get("data", [])
        except Exception as e:
            log.error(f"Error obteniendo comentarios de {media_id}: {e}")
            return []

async def get_all_media(limit=20):
    if not get_token():
        return []
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            r = await client.get(
                f"{URL}/{get_user_id()}/media",
                params={
                    "access_token": get_token(),
                    "fields": "id,caption,timestamp",
                    "limit": limit
                }
            )
            r.raise_for_status()
            return r.json().get("data", [])
        except Exception as e:
            log.error(f"Error obteniendo publicaciones: {e}")
            return []