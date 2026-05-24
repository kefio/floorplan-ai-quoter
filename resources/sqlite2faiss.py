import os
import sqlite3
from openai import OpenAI
import numpy as np
import pandas as pd
import faiss
from dotenv import load_dotenv

load_dotenv()

# Configura il client OpenAI
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is not set")
client = OpenAI(api_key=api_key)

# Nome della tabella del database
TABLE_NAME = "dwg2quotation_product"

# Percorso al database SQLite
DB_PATH = "db.sqlite3"

# Funzione per generare embedding con la nuova API OpenAI
def generate_embedding_openai(text):
    response = client.embeddings.create(
        model="text-embedding-ada-002",
        input=text
    )
    return response.data[0].embedding

# Funzione per generare e salvare embedding in FAISS
def create_faiss_index(conn):
    # Carica i prodotti dal database
    df = pd.read_sql_query(f"SELECT id, name, description FROM {TABLE_NAME}", conn)

    # Dimensione degli embedding OpenAI (1536 per text-embedding-ada-002)
    embedding_dim = 1536
    index = faiss.IndexFlatL2(embedding_dim)  # FAISS con ricerca esatta

    product_ids = []
    embeddings = []

    for _, row in df.iterrows():
        text = f"{row['name']} {row['description']}"
        embedding = generate_embedding_openai(text)
        product_ids.append(row['id'])
        embeddings.append(embedding)
        index.add(np.array(embedding).reshape(1, -1))  # Aggiungi a FAISS

    # Salva indice FAISS e mapping prodotto
    faiss.write_index(index, "faiss_index.bin")
    np.save("product_ids.npy", product_ids)

    print(f"Generati e salvati {len(product_ids)} embedding in FAISS.")

# Funzione per cercare prodotti simili con FAISS
def search_with_faiss(query, top_k=5):
    # Carica indice FAISS e mapping prodotto
    index = faiss.read_index("faiss_index.bin")
    product_ids = np.load("product_ids.npy")

    # Genera embedding della query
    query_embedding = np.array(generate_embedding_openai(query), dtype=np.float32).reshape(1, -1)

    # Trova i top_k prodotti più simili
    distances, indices = index.search(query_embedding, top_k)

    # Recupera gli ID dei prodotti corrispondenti
    top_product_ids = [product_ids[i] for i in indices[0]]
    return top_product_ids, distances[0]

# Main: genera gli embedding e cerca prodotti simili
if __name__ == "__main__":
    # Connessione al database
    conn = sqlite3.connect(DB_PATH)

    # Genera e salva gli embedding (eseguire una volta)
    create_faiss_index(conn)

    # Esempio di ricerca
    query = "meeting table 6"  # Query esempio
    product_ids, scores = search_with_faiss(query)

    # Recupera i dettagli dei prodotti originali dal database
    query = f"SELECT * FROM {TABLE_NAME} WHERE id IN ({','.join(map(str, product_ids))})"
    results = pd.read_sql_query(query, conn)

    print("\nRisultati della ricerca:")
    for i, row in results.iterrows():
        print(f"{i+1}. Nome: {row['name']}, Descrizione: {row['description']}, Similarità: {scores[i]}")

    # Chiudi connessione al database
    conn.close()
