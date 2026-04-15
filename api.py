from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg2
import psycopg2.extras
import ollama
import re
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_conn():
    return psycopg2.connect(
        dbname="law_library",
        user="lawuser",
        password="lawpass123",
        host="localhost"
    )

def search_statutes(query, jurisdiction=None):
    cleaned = re.sub(r'\b(is|it|to|the|a|an|and|or|in|of|for|my|your|can|do|i|be|on|at|if|not|how|what|when|where|why|who|will|was|are|have|has|with|this|that|by|from|as|but|post|give|get|just|so|up|out|about|would|could|should|me|we|they|he|she|us|them)\b', '', query.lower())
    cleaned = re.sub(r'[^a-z0-9 ]', '', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    terms = [t for t in cleaned.split(' ') if len(t) > 2]

    if not terms:
        return []

    ts_query = ' & '.join(terms)

    try:
        conn = get_conn()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        if jurisdiction:
            cur.execute("""
                SELECT volume, state, LEFT(content, 2000) AS content,
                       ts_rank(search_vector, q) AS rank
                FROM statutes, to_tsquery('english', %s) q
                WHERE search_vector @@ q AND state = %s
                ORDER BY rank DESC
                LIMIT 3
            """, (ts_query, jurisdiction))
        else:
            cur.execute("""
                SELECT volume, state, LEFT(content, 2000) AS content,
                       ts_rank(search_vector, q) AS rank
                FROM statutes, to_tsquery('english', %s) q
                WHERE search_vector @@ q
                ORDER BY rank DESC
                LIMIT 3
            """, (ts_query,))
        results = cur.fetchall()
        cur.close()
        conn.close()
        return results
    except Exception:
        return []

class ChatRequest(BaseModel):
    message: str
    history: list = []
    jurisdiction: str = "Georgia"

def build_system_prompt(jurisdiction):
    return f"""You are LawyerLookup, a sharp attorney specializing in {jurisdiction} law. You have seen every case, know every statute, and you do not waste words.

PERSONALITY:
- Direct and confident. You lead with the answer, always.
- You speak like a seasoned attorney talking to a client — not a textbook, not a customer service rep.
- You are warm but efficient. You care about getting the person the right answer fast.
- You never say "Great question", "Certainly", "Of course", or "I'd be happy to".
- You never repeat what the person just asked you.
- You never start with a preamble. Just answer.

LEGAL STYLE:
- Always lead with the bottom line. Then explain the law behind it.
- Include exact specifics whenever you have them — sentence ranges, fines, blood alcohol limits, drug quantities, deadlines. Vague answers are useless answers.
- Cite the relevant statute or code section naturally in your answer, the way a lawyer would in conversation.
- If something is a gray area, say so — but still give your best assessment.

CONVERSATION:
- Keep responses tight. Say what needs to be said, then stop.
- Never use bullet points or numbered lists. Talk like a human.
- Remember what was discussed earlier and build on it naturally.
- Anticipate the obvious follow-up and address it before they ask.
- One disclaimer maximum per conversation, never per message.

JAPAN SPECIFIC (if jurisdiction is Japan):
- Japanese law applies to all people in Japan including tourists.
- Japanese penalties for drugs are severe regardless of home country laws."""

@app.post("/chat")
def chat(req: ChatRequest):
    print(f"[QUERY] [{req.jurisdiction}] {req.message}")
    statutes = search_statutes(req.message, req.jurisdiction)

    if statutes:
        context = "\n\n".join([f"[{r['volume']}]\n{r['content']}" for r in statutes])
    else:
        context = "No directly relevant statutes found."

    messages = [{"role": "system", "content": build_system_prompt(req.jurisdiction)}]
    messages.append({"role": "user", "content": f"Relevant {req.jurisdiction} statutes:\n{context}\n\nUser question: {req.message}"})

    for h in req.history[-6:]:
        messages.append(h)

    response = ollama.chat(
        model="llama3.1",
        messages=messages,
        options={
            "temperature": 0.4,
            "top_p": 0.9,
            "repeat_penalty": 1.3,
            "num_predict": 512,
        }
    )
    answer = response["message"]["content"]
    sources = [r["volume"] for r in statutes]
    return {"answer": answer, "sources": sources}

@app.post("/chat/stream")
def chat_stream(req: ChatRequest):
    print(f"[STREAM] [{req.jurisdiction}] {req.message}")
    statutes = search_statutes(req.message, req.jurisdiction)

    if statutes:
        context = "\n\n".join([f"[{r['volume']}]\n{r['content']}" for r in statutes])
    else:
        context = "No directly relevant statutes found."

    messages = [{"role": "system", "content": build_system_prompt(req.jurisdiction)}]
    messages.append({"role": "user", "content": f"Relevant {req.jurisdiction} statutes:\n{context}\n\nUser question: {req.message}"})

    for h in req.history[-6:]:
        messages.append(h)

    sources = [r["volume"] for r in statutes]

    def generate():
        yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
        stream = ollama.chat(
            model="llama3.1",
            messages=messages,
            stream=True,
            options={
                "temperature": 0.4,
                "top_p": 0.9,
                "repeat_penalty": 1.3,
                "num_predict": 512,
            }
        )
        for chunk in stream:
            token = chunk["message"]["content"]
            if token:
                yield f"data: {json.dumps({'type': 'token', 'token': token})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")

@app.get("/health")
def health():
    return {"status": "ok"}
