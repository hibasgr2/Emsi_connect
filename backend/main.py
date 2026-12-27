# from typing import Literal
# import httpx

# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel, Field

# from ollama_service import generate_answer
# from rag_service import retrieve_documents, build_context


# app = FastAPI(title="EMSI Connect AI API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=[
#         "http://localhost:3000",
#         "http://127.0.0.1:3000",
#     ],
#     allow_methods=["GET", "POST"],
#     allow_headers=["Content-Type"],
# )


# class ChatMessage(BaseModel):
#     role: Literal["user", "assistant"]
#     content: str = Field(min_length=1, max_length=8000)


# class ChatRequest(BaseModel):
#     messages: list[ChatMessage] = Field(min_length=1, max_length=30)


# async def rewrite_question(question: str, history: list):
#     """Transforme une question contextuelle en question autonome."""

#     if not history:
#         return question

#     history_text = "\n".join(
#         f"{message['role']}: {message['content']}"
#         for message in history
#     )

#     prompt = f"""
# Tu es un assistant chargé de reformuler des questions.

# À partir de l'historique, transforme la nouvelle question
# en une question autonome et compréhensible sans historique.

# Consignes :
# - Remplace les pronoms comme "ses", "elle", "ils" par
#   les éléments auxquels ils font référence.
# - Conserve exactement le sens de la question.
# - N'ajoute aucune information.
# - Retourne uniquement la question reformulée.

# Historique :
# {history_text}

# Nouvelle question :
# {question}

# Question reformulée :
# """

#     result = await generate_answer([
#         {"role": "user", "content": prompt}
#     ])

#     return result.strip().strip('"')


# @app.get("/health")
# def health():
#     return {"status": "ok"}


# @app.post("/chat")
# async def chat(request: ChatRequest):
#     try:
#         messages = [
#             message.model_dump()
#             for message in request.messages
#         ]

#         question = messages[-1]["content"].strip()

#         if messages[-1]["role"] != "user" or not question:
#             raise HTTPException(
#                 status_code=400,
#                 detail="Question utilisateur attendue",
#             )

#         if question.lower() == "@emsi":
#             raise HTTPException(
#                 status_code=400,
#                 detail="Question documentaire manquante",
#             )

#         # MODE DOCUMENTAIRE EMSI
#         if question.lower().startswith("@emsi "):

#             original_question = question[6:].strip()

#             if not original_question:
#                 raise HTTPException(
#                     status_code=400,
#                     detail="Question documentaire manquante",
#                 )

#             history = messages[:-1]

#             search_question = await rewrite_question(
#                 original_question,
#                 history,
#             )

#             print("Question originale :", original_question)
#             print("Question reformulée :", search_question)

#             # Recherche vectorielle
#             documents = await retrieve_documents(search_question)

#             if not documents:
#                 return {
#                     "answer": "Aucun passage pertinent trouvé dans la brochure EMSI.",
#                     "sources": [],
#                 }

#             # Génération de la réponse avec le contexte documentaire
#             answer = await generate_answer(
#                 [
#                     {
#                         "role": "user",
#                         "content": search_question,
#                     }
#                 ],
#                 context=build_context(documents),
#             )

#             # Éviter les doublons de sources (même document et même page)
#             unique_sources = {}

#             for document in documents:
#                 key = (
#                     document["source"],
#                     int(document["page_number"]),
#                 )

#                 unique_sources[key] = {
#                     "source": document["source"],
#                     "page_number": int(document["page_number"]),
#                     "similarity": round(
#                         float(document["similarity"]), 3
#                     ),
#                 }

#             sources = list(unique_sources.values())

#         # MODE GENERALISTE
#         else:
#             answer = await generate_answer(messages)
#             sources = []

#         return {
#             "answer": answer,
#             "sources": sources,
#         }

#     except HTTPException:
#         raise

#     except httpx.TimeoutException:
#         raise HTTPException(
#             status_code=504,
#             detail="Temps de traitement dépassé",
#         )

#     except httpx.ConnectError:
#         raise HTTPException(
#             status_code=503,
#             detail="Service indisponible",
#         )

#     except httpx.HTTPError:
#         raise HTTPException(
#             status_code=502,
#             detail="Erreur de communication",
#         )

#     except Exception as error:
#         print("Erreur backend :", type(error).__name__)
#         raise HTTPException(
#             status_code=500,
#             detail="Erreur interne",
#         )


import asyncio
import logging
import re
from typing import Literal

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ollama_service import generate_answer
from planning_agent import NO, YES, handle
from planning_nlp import intent, norm
from planning_store import PlanningStore
from rag_service import build_context, retrieve_documents

# Traçabilité : tout s'affiche dans le terminal uvicorn (jamais le jeton)
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s", datefmt="%H:%M:%S")
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("emsi")

app = FastAPI(title="EMSI Connect AI API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

# État du dialogue, isolé par (étudiant, conversation). Perdu au redémarrage : rien n'est alors exécuté.
STATES: dict = {}


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=30)
    mode: Literal["auto", "general", "emsi", "planning"] = "auto"
    conversation_id: str = ""


def reply(answer, sources=None, choices=None):
    return {"answer": answer[:7900], "sources": sources or [], "choices": choices or []}


async def rewrite_question(question, history):
    if not history:
        return question
    text = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:])
    prompt = ("Reformule la nouvelle question en une question autonome, sans rien ajouter. "
              f"Réponds uniquement par la question.\nHistorique :\n{text}\nQuestion : {question}")
    result = await generate_answer([{"role": "user", "content": prompt}])
    return result.strip().strip('"')


async def answer_emsi(question, history):
    search = await rewrite_question(question, history)
    log.info("EMSI | question originale : %s", question)
    log.info("EMSI | question reformulée : %s", search)
    documents = await retrieve_documents(search)
    log.info("EMSI | passages (page, similarité) : %s",
             [(d["page_number"], round(float(d["similarity"]), 3)) for d in documents])
    if not documents:
        return reply("Aucun passage pertinent trouvé dans la brochure EMSI.")
    answer = await generate_answer([{"role": "user", "content": search}],
                                   context=build_context(documents))
    sources = {(d["source"], int(d["page_number"])): {
        "source": d["source"], "page_number": int(d["page_number"]),
        "similarity": round(float(d["similarity"]), 3)} for d in documents}
    return reply(answer, list(sources.values()))


async def answer_planning(question, authorization, conversation_id):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Connexion requise")
    try:
        store = await asyncio.to_thread(PlanningStore, authorization[7:])
    except Exception:
        log.exception("PLANNING | jeton refusé ou Supabase injoignable")
        raise HTTPException(401, "Session invalide ou expirée")
    state = STATES.setdefault((store.user_id, conversation_id), {})
    try:
        text, choices = await asyncio.to_thread(handle, question, store, state)
        log.info("PLANNING | utilisateur=%s intention=%s choix=%s",
                 store.user_id[:8], intent(question), choices)
    except Exception:
        log.exception("PLANNING | échec")
        raise HTTPException(502, "Erreur de communication avec le planning")
    return reply(text, choices=choices)


def waiting(authorization, conversation_id, question):
    """Un dialogue planning est-il en cours dans cette conversation ?"""
    t = norm(question).strip(" .!")
    states = [s for (_, cid), s in STATES.items() if cid == conversation_id]
    if t.startswith("et "):
        return any("last" in s for s in states)
    if not any({"pending", "choose", "draft", "reco"} & s.keys() for s in states):
        return False
    return bool(t.isdigit() or re.fullmatch(YES, t) or re.fullmatch(NO, t)
                or (len(t.split()) <= 6 and not t.startswith(("explique", "qu"))))


def forget(conversation_id):
    """Changement de sujet : « Et ... ? » ne doit plus viser le planning."""
    for (_, cid), s in STATES.items():
        if cid == conversation_id:
            s.pop("last", None)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
async def chat(request: ChatRequest, authorization: str | None = Header(default=None)):
    try:
        messages = [m.model_dump() for m in request.messages]
        question = messages[-1]["content"].strip()
        if messages[-1]["role"] != "user" or not question:
            raise HTTPException(400, "Question utilisateur attendue")
        mode, cid = request.mode, request.conversation_id
        log.info("REQUÊTE | mode=%s conversation=%s question=%r", mode, cid[:8], question)

        if question.lower().startswith("@emsi"):
            question = question[5:].strip()
            if not question:
                raise HTTPException(400, "Question documentaire manquante")
            return await answer_emsi(question, messages[:-1])
        if mode == "planning":
            return await answer_planning(question, authorization, cid)
        if mode == "general":
            log.info("ROUTE | généraliste")
            return reply(await generate_answer(messages))

        # MODE UNIFIÉ (bonus)
        t = norm(question)
        mixed = re.split(r"\s+(?:et|puis)\s+(?=(?:trouve|propose|organise|planifie|ajoute))",
                         question, maxsplit=1)
        if len(mixed) == 2 and re.search(r"explique|c'est quoi|definis", t):
            topic = re.sub(r"(?i)^.*?(?:explique(?:-moi)?|c'est quoi|d[ée]finis)\s+(?:l[ea]s?\s+|l['’])?", "", mixed[0])
            action = re.sub(r"(?i)\ble r[ée]viser", f"réviser {topic}", mixed[1])
            log.info("ROUTE | mixte : explication puis planning (%s)", action)
            explanation = await generate_answer([{"role": "user", "content": mixed[0]}])
            plan = await answer_planning(action, authorization, cid)
            return reply(f"{explanation}\n\n{plan['answer']}", choices=plan["choices"])
        if intent(question) or waiting(authorization, cid, question):
            return await answer_planning(question, authorization, cid)
        forget(cid)
        if "emsi" in t:
            return await answer_emsi(question, messages[:-1])
        log.info("ROUTE | généraliste")
        return reply(await generate_answer(messages))

    except HTTPException:
        raise
    except httpx.TimeoutException:
        raise HTTPException(504, "Temps de traitement dépassé")
    except httpx.ConnectError:
        raise HTTPException(503, "Service indisponible")
    except httpx.HTTPError:
        raise HTTPException(502, "Erreur de communication")
    except Exception:
        log.exception("ERREUR | backend")
        raise HTTPException(500, "Erreur interne")