import pymupdf
from pathlib import Path 
PDF_PATH = ( Path(__file__).parent / "documents" / "Brochure-EMSI.pdf" )
with pymupdf.open(PDF_PATH) as document: 
    print("Nombre de pages :", len(document)) 
    page = document[3] 
    text = page.get_text(sort=True) 
    print(text) 