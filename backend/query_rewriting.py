import httpx

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL_NAME = "qwen2.5:1.5b"


async def rewrite_question(question: str, history: list):
    """
    Reformule une question en utilisant l'historique
    pour obtenir une requête autonome.
    """

    if not history:
        return question

    history_text = "\n".join(
        f"{message['role']}: {message['content']}"
        for message in history
    )

    prompt = f"""
Tu es un assistant chargé de reformuler les questions.

À partir de l'historique et de la nouvelle question,
reformule cette dernière en une question autonome.

Règles :
- Conserve le sens de la question.
- Remplace les pronoms ambigus par leurs références.
- N'ajoute aucune information.
- Retourne uniquement la question reformulée.

Historique :
{history_text}

Nouvelle question :
{question}

Question reformulée :
"""

    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "options": {
            "temperature": 0
        }
    }

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            OLLAMA_URL,
            json=payload
        )

        response.raise_for_status()

        rewritten = response.json()["message"]["content"]

    return rewritten.strip()
