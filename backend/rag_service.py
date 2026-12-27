# import asyncio
# from embedding_service import generate_embedding
# from supabase_service import supabase

# MATCH_COUNT = 5
# MATCH_THRESHOLD = 0.45

# async def retrieve_documents(question, match_count=MATCH_COUNT, threshold=MATCH_THRESHOLD):
#     embedding = await generate_embedding(question)

#     def search():
#         return supabase.rpc("match_documents", {
#             "query_embedding": embedding,
#             "match_count": match_count,
#         }).execute()

#     response = await asyncio.to_thread(search)
#     return [d for d in (response.data or []) if d["similarity"] >= threshold]

# def build_context(documents):
#     return "\n\n".join(
#         f"Document : {d['source']}\nPage : {d['page_number']}\nContenu : {d['content']}"
#         for d in documents
#     )


import asyncio

from embedding_service import generate_embedding
from supabase_service import supabase

MATCH_COUNT = 5
MATCH_THRESHOLD = 0.45


async def retrieve_documents(
    question: str,
    match_count: int = MATCH_COUNT,
    threshold: float = MATCH_THRESHOLD,
):
    embedding = await generate_embedding(question)

    def search():
        return supabase.rpc(
            "match_documents",
            {
                "query_embedding": embedding,
                "match_count": match_count,
            },
        ).execute()

    response = await asyncio.to_thread(search)

    return [
        document
        for document in (response.data or [])
        if float(document.get("similarity", 0)) >= threshold
    ]


def build_context(documents):
    return "\n\n".join(
        (
            f"Document : {document['source']}\n"
            f"Page : {document['page_number']}\n"
            f"Contenu : {document['content']}"
        )
        for document in documents
    )
