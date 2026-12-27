
import asyncio
import csv
import os
import time
from pathlib import Path

import fitz

from embedding_service import generate_embeddings, generate_embedding
from supabase_service import supabase


# --------------------------------------------------
# 1. Configuration générale
# --------------------------------------------------

PDF_PATH = Path(__file__).parent / "documents" / "Brochure-EMSI.pdf"

BATCH_SIZE = 8
TOP_K = 5
MATCH_THRESHOLD = 0.45

CONFIGURATIONS = {
    "A": {"chunk_size": 400, "overlap": 50},
    "B": {"chunk_size": 800, "overlap": 150},
    "C": {"chunk_size": 1200, "overlap": 200},
}

QUESTIONS = [
    "Quand l'EMSI a-t-elle été créée ?",
    "Quelles sont les spécialisations IIR ?",
    "Quels sont les débouchés de la filière IIR ?",
    "Quels sont les chiffres clés de l'EMSI ?",
]


# --------------------------------------------------
# 2. Découpage du texte
# --------------------------------------------------

def split_text(text, chunk_size, chunk_overlap):

    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("Chevauchement invalide")

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - chunk_overlap

    return chunks


# --------------------------------------------------
# 3. Extraction et création des chunks
# --------------------------------------------------

def extract_chunks(chunk_size, overlap):

    records = []

    document = fitz.open(PDF_PATH)

    for page_number, page in enumerate(document, 1):

        text = " ".join(page.get_text(sort=True).split())

        page_chunks = split_text(
            text,
            chunk_size,
            overlap
        )

        for chunk in page_chunks:

            records.append({
                "source": PDF_PATH.name,
                "page_number": page_number,
                "content": chunk
            })

    document.close()

    return records


# --------------------------------------------------
# 4. Indexation dans Supabase
# --------------------------------------------------

async def index_documents(records):

    if not records:
        raise ValueError("Aucun chunk généré.")

    # Génération des embeddings par lots
    for start in range(0, len(records), BATCH_SIZE):

        batch = records[start:start + BATCH_SIZE]

        vectors = await generate_embeddings(
            [record["content"] for record in batch]
        )

        for record, vector in zip(batch, vectors):
            record["embedding"] = vector

        print(
            f"Embeddings : {start + len(batch)}/{len(records)}"
        )

    # Suppression uniquement de l'ancienne brochure
    print("\nSuppression de l'ancienne indexation...")

    supabase.table("document_chunks").delete().eq(
        "source", PDF_PATH.name
    ).execute()

    # Insertion des nouveaux chunks
    print("Insertion des nouveaux chunks...")

    for start in range(0, len(records), BATCH_SIZE):

        batch = records[start:start + BATCH_SIZE]

        supabase.table("document_chunks").insert(
            batch
        ).execute()

    print("Indexation terminée.")


# --------------------------------------------------
# 5. Recherche des chunks pertinents
# --------------------------------------------------

async def retrieve_documents(question):

    embedding = await generate_embedding(question)

    response = supabase.rpc(
        "match_documents",
        {
            "query_embedding": embedding,
            "match_count": TOP_K
        }
    ).execute()

    documents = [
        doc for doc in (response.data or [])
        if doc["similarity"] >= MATCH_THRESHOLD
    ]

    return documents


# --------------------------------------------------
# 6. Évaluation de la pertinence
# --------------------------------------------------

def evaluate_relevance(documents, question):

    print("\nQuestion :", question)

    if not documents:
        print("Aucun passage récupéré.")
        return 0.0

    relevant_count = 0

    for index, doc in enumerate(documents, 1):

        print(f"\n--- Passage {index} ---")
        print("Page :", doc["page_number"])
        print("Score :", round(doc["similarity"], 4))
        print("Contenu :", doc["content"][:500])

        answer = input(
            "\nCe passage est-il pertinent ? (o/n) : "
        ).strip().lower()

        if answer == "o":
            relevant_count += 1

    precision = relevant_count / TOP_K

    # Si moins de TOP_K passages sont retournés,
    # les passages manquants sont considérés non pertinents.
    print(
        f"\nPrecision@{TOP_K} : "
        f"{relevant_count}/{TOP_K} = {precision:.2%}"
    )

    return precision


# --------------------------------------------------
# 7. Exécution d'une configuration
# --------------------------------------------------

async def test_configuration(name, parameters):

    chunk_size = parameters["chunk_size"]
    overlap = parameters["overlap"]

    print("\n" + "=" * 55)
    print(f"CONFIGURATION {name}")
    print(f"Chunk size : {chunk_size}")
    print(f"Overlap    : {overlap}")
    print("=" * 55)

    start_time = time.perf_counter()

    # Extraction et découpage
    records = extract_chunks(chunk_size, overlap)

    number_of_chunks = len(records)

    print("\nNombre de chunks :", number_of_chunks)

    # Indexation
    await index_documents(records)

    indexing_time = time.perf_counter() - start_time

    print(
        f"\nTemps d'indexation : {indexing_time:.2f} secondes"
    )

    # Évaluation de la recherche
    precision_scores = []
    quality_scores = []

    for question in QUESTIONS:

        documents = await retrieve_documents(question)

        precision = evaluate_relevance(
            documents,
            question
        )

        precision_scores.append(precision)

        quality = input(
            "\nNote de qualité de la réponse (1 à 5) : "
        ).strip()

        try:
            quality = max(1, min(5, int(quality)))
        except ValueError:
            quality = 0

        quality_scores.append(quality)

    average_precision = (
        sum(precision_scores) / len(precision_scores)
    )

    average_quality = (
        sum(quality_scores) / len(quality_scores)
    )

    print("\nRésultats configuration", name)
    print("Nombre de chunks :", number_of_chunks)
    print("Temps :", round(indexing_time, 2), "secondes")
    print("Precision@5 moyenne :", round(average_precision, 3))
    print("Qualité moyenne :", round(average_quality, 2), "/5")

    return {
        "Configuration": name,
        "Chunk size": chunk_size,
        "Overlap": overlap,
        "Nombre de chunks": number_of_chunks,
        "Temps (secondes)": round(indexing_time, 2),
        "Precision@5 moyenne": round(average_precision, 3),
        "Qualité moyenne (/5)": round(average_quality, 2),
    }


# --------------------------------------------------
# 8. Programme principal
# --------------------------------------------------

async def main():

    if not PDF_PATH.exists():
        raise FileNotFoundError(
            f"PDF introuvable : {PDF_PATH}"
        )

    results = []

    for name, parameters in CONFIGURATIONS.items():

        result = await test_configuration(
            name,
            parameters
        )

        results.append(result)

    # Export CSV
    with open(
        "resultats_chunking.csv",
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 55)
    print("COMPARAISON FINALE")
    print("=" * 55)

    for result in results:
        print(result)

    print("\nRésultats enregistrés dans resultats_chunking.csv")


if __name__ == "__main__":
    asyncio.run(main())
