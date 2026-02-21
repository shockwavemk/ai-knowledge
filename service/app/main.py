from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI(title="ai-knowledge RAG service")

class QueryRequest(BaseModel):
    query: str
    top_k: int = 5

@app.post("/query")
def query(req: QueryRequest):
    # Placeholder: in PoC return empty list
    return {"results": [], "query": req.query, "top_k": req.top_k}

@app.post("/sync")
def sync():
    # Placeholder for sync endpoint
    return {"status": "started"}
