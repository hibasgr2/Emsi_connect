import asyncio
import time
from rag_service import retrieve_documents

async def main():
    question = input("Votre question : ")
    start = time.perf_counter()
    documents = await retrieve_documents(question)

    for d in documents:
        print("\nPage :", d["page_number"], "| Similarité :", round(d["similarity"], 3))
        print(d["content"])

    if not documents:
        print("Aucun passage pertinent.")
    print("\nTemps de recherche :", round(time.perf_counter() - start, 2), "secondes")

asyncio.run(main())