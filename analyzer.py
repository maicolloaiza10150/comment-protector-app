import os
import httpx
from dotenv import load_dotenv

load_dotenv()

KEYWORD_GROUPS = {
    "insulto": ["idiota","estúpido","imbécil","inútil","basura","maldito","hdp","hp","animal","bruto","tonto","estupida","maldita"],
    "amenaza": ["te voy a","te mato","vas a pagar","te arrepentirás","cuidado con"],
    "odio":    ["odio","asco","repugnante","horrible","detestable","lo peor","basura de"],
}

def get_key():
    return os.getenv("OPENAI_API_KEY", "")

async def analyze_comment(text: str):
    if get_key():
        return await _openai_analysis(text)
    return _basic_analysis(text)

async def _openai_analysis(text: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.post(
                "https://api.openai.com/v1/moderations",
                headers={"Authorization": f"Bearer {get_key()}"},
                json={"input": text},
            )
            r.raise_for_status()
            result = r.json()["results"][0]
            scores = result["category_scores"]
            max_score = max(scores.values())
            reasons = [k for k, v in scores.items() if v > 0.5]
            return round(max_score, 4), reasons
        except Exception as e:
            print(f"Error OpenAI DETALLE: {type(e).__name__}: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Respuesta OpenAI: {e.response.text}")
            return _basic_analysis(text)

def _basic_analysis(text: str):
    t = text.lower()
    found, hits = [], 0
    for reason, keywords in KEYWORD_GROUPS.items():
        for kw in keywords:
            if kw in t:
                found.append(reason)
                hits += 1
                break
    score = min(0.35 * hits + 0.1, 1.0) if hits else 0.05
    return round(score, 4), found