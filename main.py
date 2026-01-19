import os
from mcp.server.fastmcp import FastMCP
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

# 1. Initialize the MCP Server
mcp = FastMCP("SecondBrain")

# Config
VAULT_PATH = os.getenv("OBSIDIAN_PATH", "./notes")
DB_DIR = "./chroma_db"

# 2. Connect to the Existing Vector Database
embeddings = OpenAIEmbeddings()
vectorstore = Chroma(persist_directory=DB_DIR, embedding_function=embeddings)

# 3. Tools

@mcp.tool()
def search_notes(query: str) -> str:
    """
    Search Obsidian notes for relevant concepts using semantic search.
    Use this tool when the user asks questions about their personal notes.
    """
    results = vectorstore.similarity_search(query, k=5)
    
    response = []
    for doc in results:
        source = doc.metadata.get('source', 'unknown')
        response.append(f"---\nSource: {source}\n\n{doc.page_content}")
    
    return "\n".join(response)

@mcp.tool()
def read_note(path: str) -> str:
    """
    Read the full content of a note given its path.
    Use this when you need the full context of a note found via search.
    """
    # Safety: ensure path is within vault
    full_path = os.path.abspath(path if os.path.isabs(path) else os.path.join(VAULT_PATH, path))
    vault_abs = os.path.abspath(VAULT_PATH)
    
    if not full_path.startswith(vault_abs):
        return "Error: Access denied. Path is outside of vault."
    
    if not os.path.exists(full_path):
        return f"Error: File not found at {path}"

    with open(full_path, 'r', encoding='utf-8') as f:
        return f.read()

@mcp.tool()
def append_to_note(path: str, content: str) -> str:
    """
    Append content to a note. Creates the note if it doesn't exist.
    Useful for capturing ideas, logging thoughts, or adding information.
    """
    full_path = os.path.abspath(path if os.path.isabs(path) else os.path.join(VAULT_PATH, path))
    vault_abs = os.path.abspath(VAULT_PATH)
    
    if not full_path.startswith(vault_abs):
        return "Error: Access denied. Path is outside of vault."
    
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    
    with open(full_path, 'a', encoding='utf-8') as f:
        f.write(f"\n{content}")
    
    return f"Successfully appended content to {path}"

@mcp.tool()
def get_open_tasks() -> str:
    """
    Scan all notes in the vault and return a list of unchecked tasks (- [ ]).
    Use this to help the user track their to-dos.
    """
    tasks = []
    for root, dirs, files in os.walk(VAULT_PATH):
        for file in files:
            if file.endswith(".md"):
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, VAULT_PATH)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        for line in f:
                            if line.strip().startswith("- [ ]"):
                                tasks.append(f"[{rel_path}]: {line.strip()}")
                except Exception:
                    continue
    
    return "\n".join(tasks) if tasks else "No open tasks found."

if __name__ == "__main__":
    mcp.run()
