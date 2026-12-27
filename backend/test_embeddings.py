import asyncio
from embedding_service import generate_embedding

async def main():
    for text in ["IA", "Intelligence artificielle",
                 "L'EMSI forme des ingénieurs en informatique et réseaux."]:
        vector = await generate_embedding(text)
        print(text, "| Dimension :", len(vector), "|", vector[:5])

asyncio.run(main())