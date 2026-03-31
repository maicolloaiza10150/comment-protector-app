import os, logging
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.responses import PlainTextResponse
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from database import init_db, save_report, get_reports
from analyzer import analyze_comment
from meta_api import delete_comment, get_comments, get_all_media

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

VERIFY_TOKEN = os.getenv("WEBHOOK_VERIFY_TOKEN", "mi_token_secreto")
THRESHOLD    = float(os.getenv("TOXICITY_THRESHOLD", "0.75"))
scheduler    = AsyncIOScheduler()

async def scan_comments():
    log.info("Escaneando todas las publicaciones...")
    media_list = await get_all_media()
    log.info(f"Publicaciones encontradas: {len(media_list)}")
    for media in media_list:
        comments = await get_comments(media["id"])
        log.info(f"Post {media['id']}: {len(comments)} comentarios")
        for c in comments:
            await process(c["id"], c.get("text",""), c.get("username","?"))

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    scheduler.add_job(scan_comments, "interval", minutes=1)
    scheduler.start()
    log.info("Scheduler iniciado — escaneando todas las publicaciones cada 1 minuto")
    yield
    scheduler.shutdown(wait=False)

app = FastAPI(title="Comment Protector", lifespan=lifespan)

@app.get("/webhook")
async def verify(request: Request):
    p = request.query_params
    if p.get("hub.mode") == "subscribe" and p.get("hub.verify_token") == VERIFY_TOKEN:
        return PlainTextResponse(p.get("hub.challenge"))
    return PlainTextResponse("Token inválido", status_code=403)

@app.post("/webhook")
async def receive(request: Request, bt: BackgroundTasks):
    payload = await request.json()
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") == "comments":
                v = change.get("value", {})
                cid  = v.get("id")
                text = v.get("message", "")
                user = v.get("from", {}).get("name", "desconocido")
                if cid and text:
                    bt.add_task(process, cid, text, user)
    return {"status": "ok"}

@app.post("/test")
async def test_comment(request: Request):
    body   = await request.json()
    text   = body.get("text", "")
    author = body.get("author", "tester")
    score, reasons = await analyze_comment(text)
    action = "ELIMINADO" if score >= THRESHOLD else "APROBADO"
    return {"text": text, "score": score, "reasons": reasons,
            "action": action, "threshold": THRESHOLD}

@app.post("/test_reply")
async def test_reply(request: Request):
    from replier import generate_reply
    body  = await request.json()
    text  = body.get("text", "")
    reply = await generate_reply(text)
    return {"comentario_negativo": text, "respuesta_generada": reply}

@app.get("/reports")
async def reports(limit: int = 50):
    return {"reports": await get_reports(limit)}

@app.get("/debug")
async def debug():
    from analyzer import get_key
    from replier import get_accounts
    key      = get_key()
    accounts = get_accounts()
    return {
        "openai_key_loaded": bool(key),
        "key_preview": key[:12] + "..." if key else "VACÍA",
        "threshold": THRESHOLD,
        "cuentas_configuradas": len(accounts),
        "cuentas": [a["username"] for a in accounts]
    }

@app.get("/health")
async def health():
    return {"status": "online", "threshold": THRESHOLD}

async def process(comment_id, text, author):
    from replier import reply_to_comment
    score, reasons = await analyze_comment(text)
    log.info(f"@{author} | score={score} | {text[:50]}")
    if score >= THRESHOLD:
        reply_result = await reply_to_comment(comment_id, text)
        if reply_result["success"]:
            log.info(f"Respondido por @{reply_result['account']}: {reply_result['reply'][:60]}")
        else:
            log.warning(f"No se pudo responder: {reply_result.get('reason')}")
        deleted = await delete_comment(comment_id)
        await save_report({
            "comment_id": comment_id,
            "author": author,
            "text": text,
            "toxicity_score": score,
            "reasons": ", ".join(reasons),
            "deleted": deleted,
            "timestamp": datetime.utcnow().isoformat()
        })
        log.warning(f"Comentario {'eliminado' if deleted else 'reportado'} — score {score}")