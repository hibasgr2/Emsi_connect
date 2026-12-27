import asyncio
import os
import time
from pathlib import Path
import pymupdf
from embedding_service import generate_embeddings
from supabase_service import supabase

PDF_PATH = Path(__file__).parent / "documents" / "Brochure-EMSI.pdf"
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 800))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 150))
BATCH_SIZE = 8

def split_text(text):
    if not 0 <= CHUNK_OVERLAP < CHUNK_SIZE:
        raise ValueError("Chevauchement invalide")
    chunks, start = [], 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = end - CHUNK_OVERLAP
    return chunks

async def main():
    t0 = time.perf_counter()
    records = []

    with pymupdf.open(PDF_PATH) as document:
        for page_number, page in enumerate(document, 1):
            text = " ".join(page.get_text(sort=True).split())
            for chunk in split_text(text):
                records.append({
                    "source": PDF_PATH.name,
                    "page_number": page_number,
                    "content": chunk,
                })

    if not records:
        raise ValueError("Aucun texte extrait")
    print("Nombre de chunks :", len(records))

    for start in range(0, len(records), BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]
        vectors = await generate_embeddings([r["content"] for r in batch])
        for record, vector in zip(batch, vectors):
            record["embedding"] = vector
        print("Embeddings :", start + len(batch), "/", len(records))

    # Remplace l'ancienne indexation
    supabase.table("document_chunks").delete().eq("source", PDF_PATH.name).execute()
    for start in range(0, len(records), BATCH_SIZE):
        supabase.table("document_chunks").insert(records[start:start + BATCH_SIZE]).execute()

    print("Indexation terminée en", round(time.perf_counter() - t0, 2), "secondes")

if __name__ == "__main__":
    asyncio.run(main())