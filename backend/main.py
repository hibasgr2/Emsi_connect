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
#     allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
#     allow_methods=["GET", "POST"],
#     allow_headers=["Content-Type"],
# )

# class ChatMessage(BaseModel):
#     role: Literal["user", "assistant"]
#     content: str = Field(min_length=1, max_length=8000)

# class ChatRequest(BaseModel):
#     messages: list[ChatMessage] = Field(min_length=1, max_length=30)
    
    


# async def rewrite_question(question: str, history: list):
#     """
#     Transforme une question contextuelle en question autonome.
#     """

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

# # @app.post("/chat")
# # async def chat(request: ChatRequest):
#     # try:
#     #     messages = [m.model_dump() for m in request.messages]
#     #     question = messages[-1]["content"].strip()

#     #     if messages[-1]["role"] != "user" or not question:
#     #         raise HTTPException(400, "Question utilisateur attendue")
#     #     if question.lower() == "@emsi":
#     #         raise HTTPException(400, "Question documentaire manquante")

#     #     if question.lower().startswith("@emsi "):
#     #         question = question[6:].strip()
#     #         documents = await retrieve_documents(question)
#     #         if not documents:
#     #             return {"answer": "Aucun passage pertinent trouvé."}

#     #         answer = await generate_answer(
#     #             [{"role": "user", "content": question}],
#     #             context=build_context(documents),
#     #         )
#     #         pages = sorted({d["page_number"] for d in documents})
#     #         answer += ("\n\nPages consultées (Brochure-EMSI.pdf) : "
#     #                    + ", ".join(map(str, pages)))
#     #     else:
#     #         answer = await generate_answer(messages)

#     #     return {"answer": answer}

#     # except HTTPException:
#     #     raise
#     # except httpx.TimeoutException:
#     #     raise HTTPException(504, "Temps de traitement dépassé")
#     # except httpx.ConnectError:
#     #     raise HTTPException(503, "Service indisponible")
#     # except httpx.HTTPError:
#     #     raise HTTPException(502, "Erreur de communication")
#     # except Exception as error:
#     #     print("Erreur backend :", type(error).__name__)
#     #     raise HTTPException(500, "Erreur interne")
    
    

# @app.post("/chat")
# async def chat(request: ChatRequest):
#     try:
#         messages = [m.model_dump() for m in request.messages]

#         question = messages[-1]["content"].strip()

#         if messages[-1]["role"] != "user" or not question:
#             raise HTTPException(400, "Question utilisateur attendue")

#         if question.lower() == "@emsi":
#             raise HTTPException(400, "Question documentaire manquante")

#         # MODE DOCUMENTAIRE EMSI
#         if question.lower().startswith("@emsi "):

#             question = question[6:].strip()

#             # 1. Récupérer l'historique de la conversation
#             history = messages[:-1]

#             # 2. Reformuler la question avec l'historique
#             search_question = await rewrite_question(
#                 question,
#                 history
#             )

#             print("Question originale :", question)
#             print("Question reformulée :", search_question)

#             # 3. Recherche vectorielle avec la question reformulée
#             documents = await retrieve_documents(search_question)

#             if not documents:
#                 return {
#                     "answer": "Aucun passage pertinent trouvé.",
#                     "sources": []
#                 }

#             # 4. Générer la réponse avec le contexte documentaire
#             answer = await generate_answer(
#                 [{"role": "user", "content": question}],
#                 context=build_context(documents),
#             )

#             # 5. Préparer les sources pour Flutter
#             sources = [
#                 {
#                     "source": d["source"],
#                     "page_number": d["page_number"],
#                     "similarity": round(d["similarity"], 3)
#                 }
#                 for d in documents
#             ]

#             pages = sorted({
#                 d["page_number"] for d in documents
#             })

#             answer += (
#                 "\n\nPages consultées (Brochure-EMSI.pdf) : "
#                 + ", ".join(map(str, pages))
#             )

#         # MODE GENERALISTE
#         else:
#             answer = await generate_answer(messages)
#             sources = []

#         return {
#             "answer": answer,
#             "sources": sources
#         }

#     except HTTPException:
#         raise

#     except httpx.TimeoutException:
#         raise HTTPException(504, "Temps de traitement dépassé")

#     except httpx.ConnectError:
#         raise HTTPException(503, "Service indisponible")

#     except httpx.HTTPError:
#         raise HTTPException(502, "Erreur de communication")

#     except Exception as error:
#         print("Erreur backend :", type(error).__name__)
#         raise HTTPException(500, "Erreur interne")




from typing import Literal
import httpx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ollama_service import generate_answer
from rag_service import retrieve_documents, build_context


app = FastAPI(title="EMSI Connect AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=30)


async def rewrite_question(question: str, history: list):
    """Transforme une question contextuelle en question autonome."""

    if not history:
        return question

    history_text = "\n".join(
        f"{message['role']}: {message['content']}"
        for message in history
    )

    prompt = f"""
Tu es un assistant chargé de reformuler des questions.

À partir de l'historique, transforme la nouvelle question
en une question autonome et compréhensible sans historique.

Consignes :
- Remplace les pronoms comme "ses", "elle", "ils" par
  les éléments auxquels ils font référence.
- Conserve exactement le sens de la question.
- N'ajoute aucune information.
- Retourne uniquement la question reformulée.

Historique :
{history_text}

Nouvelle question :
{question}

Question reformulée :
"""

    result = await generate_answer([
        {"role": "user", "content": prompt}
    ])

    return result.strip().strip('"')


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        messages = [
            message.model_dump()
            for message in request.messages
        ]

        question = messages[-1]["content"].strip()

        if messages[-1]["role"] != "user" or not question:
            raise HTTPException(
                status_code=400,
                detail="Question utilisateur attendue",
            )

        if question.lower() == "@emsi":
            raise HTTPException(
                status_code=400,
                detail="Question documentaire manquante",
            )

        # MODE DOCUMENTAIRE EMSI
        if question.lower().startswith("@emsi "):

            original_question = question[6:].strip()

            if not original_question:
                raise HTTPException(
                    status_code=400,
                    detail="Question documentaire manquante",
                )

            history = messages[:-1]

            search_question = await rewrite_question(
                original_question,
                history,
            )

            print("Question originale :", original_question)
            print("Question reformulée :", search_question)

            # Recherche vectorielle
            documents = await retrieve_documents(search_question)

            if not documents:
                return {
                    "answer": "Aucun passage pertinent trouvé dans la brochure EMSI.",
                    "sources": [],
                }

            # Génération de la réponse avec le contexte documentaire
            answer = await generate_answer(
                [
                    {
                        "role": "user",
                        "content": search_question,
                    }
                ],
                context=build_context(documents),
            )

            # Éviter les doublons de sources (même document et même page)
            unique_sources = {}

            for document in documents:
                key = (
                    document["source"],
                    int(document["page_number"]),
                )

                unique_sources[key] = {
                    "source": document["source"],
                    "page_number": int(document["page_number"]),
                    "similarity": round(
                        float(document["similarity"]), 3
                    ),
                }

            sources = list(unique_sources.values())

        # MODE GENERALISTE
        else:
            answer = await generate_answer(messages)
            sources = []

        return {
            "answer": answer,
            "sources": sources,
        }

    except HTTPException:
        raise

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Temps de traitement dépassé",
        )

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Service indisponible",
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Erreur de communication",
        )

    except Exception as error:
        print("Erreur backend :", type(error).__name__)
        raise HTTPException(
            status_code=500,
            detail="Erreur interne",
        )
