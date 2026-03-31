import os, random, asyncio, logging
from dotenv import load_dotenv
import httpx

load_dotenv()
log = logging.getLogger(__name__)

GRAPH_URL = "https://graph.instagram.com/v19.0"

def get_accounts():
    accounts = []
    for i in range(1, 11):
        token = os.getenv(f"ACCOUNT_TOKEN_{i}", "")
        name  = os.getenv(f"ACCOUNT_NAME_{i}", f"cuenta_{i}")
        if token:
            accounts.append({"username": name, "token": token})
    return accounts

def get_openai_key():
    return os.getenv("OPENAI_API_KEY", "")

async def generate_reply(negative_comment: str) -> str:
    if not get_openai_key():
        return _fallback_reply()

    prompt = f"""Eres un seguidor leal de un creador de contenido en Instagram.
Alguien dejó este comentario negativo: "{negative_comment}"

Genera UNA respuesta corta en español (máximo 2 oraciones) que:
- Defienda al creador de contenido de forma natural
- Refute la información negativa si aplica
- Suene como un comentario real de una persona, no de un bot
- Sea diferente y única cada vez
- No uses hashtags ni emojis excesivos
- Tono: amigable pero firme

Responde SOLO con el texto del comentario, sin explicaciones ni comillas."""

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            r = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {get_openai_key()}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4o-mini",
                    "max_tokens": 100,
                    "temperature": 0.9,
                    "messages": [
                        {"role": "system", "content": "Eres un seguidor leal que defiende a su creador favorito en Instagram. Respondes de forma natural y humana."},
                        {"role": "user", "content": prompt}
                    ]
                }
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            log.error(f"Error generando respuesta con OpenAI: {e}")
            return _fallback_reply()

def _fallback_reply() -> str:
    respuestas = [
        "No estoy de acuerdo con eso, creo que te equivocas.",
        "Respeta, todos tienen derecho a expresarse sin ataques.",
        "Ese comentario no aporta nada constructivo.",
        "Creo que deberías informarte mejor antes de opinar así.",
        "No comparto esa opinión para nada, hay que ser más respetuoso.",
        "Los comentarios de odio no tienen cabida aquí.",
        "Mejor enfocarse en cosas positivas.",
        "Discrepo completamente, eso no es cierto.",
    ]
    return random.choice(respuestas)

async def reply_to_comment(comment_id: str, negative_text: str) -> dict:
    accounts = get_accounts()
    if not accounts:
        log.warning("No hay cuentas configuradas para responder")
        return {"success": False, "reason": "sin cuentas configuradas"}

    account = random.choice(accounts)
    log.info(f"Cuenta seleccionada: @{account['username']}")

    reply_text = await generate_reply(negative_text)
    log.info(f"Respuesta generada: {reply_text}")

    delay = random.randint(30, 180)
    log.info(f"Esperando {delay} segundos para parecer natural...")
    await asyncio.sleep(delay)

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.post(
                f"{GRAPH_URL}/{comment_id}/replies",
                params={
                    "access_token": account["token"],
                    "message": reply_text
                }
            )
            r.raise_for_status()
            data = r.json()
            log.info(f"Respondido por @{account['username']} — ID: {data.get('id')}")
            return {
                "success": True,
                "account": account["username"],
                "reply": reply_text,
                "reply_id": data.get("id")
            }
        except Exception as e:
            log.error(f"Error publicando respuesta: {e}")
            return {"success": False, "reason": str(e)}