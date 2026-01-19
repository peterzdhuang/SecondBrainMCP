import os
import hashlib
import json
from langchain_community.document_loaders import ObsidianLoader
from langchain_huggingface import HuggingFaceEmbeddings 
from langchain_chroma import Chroma

# Config
VAULT_PATH = os.getenv("OBSIDIAN_PATH", "./notes")
DB_DIR = "./chroma_db"
HASH_FILE = "file_hashes.json"
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vectorstore = Chroma(persist_directory=DB_DIR, embedding_function=embeddings)

def get_file_hash(text):
    return hashlib.md5(text.encode('utf-8')).hexdigest()

# Load tracker
if os.path.exists(HASH_FILE):
    with open(HASH_FILE, 'r') as f:
        processed_hashes = json.load(f)
else:
    processed_hashes = {}

# Ingest
loader = ObsidianLoader(VAULT_PATH)
documents = loader.load()

new_docs = []
for doc in documents:
    source = doc.metadata.get('source', 'unknown')
    current_hash = get_file_hash(doc.page_content)
    
    if processed_hashes.get(source) != current_hash:
        new_docs.append(doc)
        processed_hashes[source] = current_hash

if new_docs:
    print(f"Syncing {len(new_docs)} updated notes...")
    vectorstore.add_documents(new_docs)
    with open(HASH_FILE, 'w') as f:
        json.dump(processed_hashes, f)
else:
    print("Everything is up to date.")