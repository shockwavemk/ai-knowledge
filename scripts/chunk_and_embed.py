#!/usr/bin/env python3
"""Simple chunking + embedding helper (PoC).
Usage: python scripts/chunk_and_embed.py path/to/file.md
Produces embeddings for simple newline-split chunks using sentence-transformers.
"""
import sys
from sentence_transformers import SentenceTransformer

MODEL = "all-MiniLM-L6-v2"

def chunk_text(text, max_chars=2000):
    # naive split by paragraphs
    paras = [p.strip() for p in text.split('\n\n') if p.strip()]
    chunks = []
    cur = ''
    for p in paras:
        if len(cur) + len(p) + 2 <= max_chars:
            cur = (cur + '\n\n' + p).strip()
        else:
            if cur:
                chunks.append(cur)
            cur = p
    if cur:
        chunks.append(cur)
    return chunks

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('usage: chunk_and_embed.py file.md')
        sys.exit(1)
    path = sys.argv[1]
    text = open(path, 'r', encoding='utf-8').read()
    chunks = chunk_text(text)
    model = SentenceTransformer(MODEL)
    embeddings = model.encode(chunks, show_progress_bar=True)
    for i,(c,e) in enumerate(zip(chunks, embeddings)):
        print(f'CHUNK {i}: len={len(c)} embed_dim={len(e)}')
