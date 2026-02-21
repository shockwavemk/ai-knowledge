import os
import sys
import tempfile
from scripts.chunk_and_embed import chunk_text


def test_chunk_text_splits_by_paragraphs():
    text = """Paragraph one.

Paragraph two is a bit longer and goes on.

Paragraph three."""
    chunks = chunk_text(text, max_chars=50)
    assert len(chunks) >= 2
    # Ensure each chunk is non-empty and contains paragraph boundaries preserved
    for c in chunks:
        assert '\n\n' not in c.strip() or c.strip().count('\n\n') < 2
        assert len(c.strip()) > 0


def test_chunk_text_small_max_chars():
    text = "A\n\nB\n\nC\n\nD"
    chunks = chunk_text(text, max_chars=1)
    # With tiny max_chars, each paragraph becomes its own chunk
    assert chunks == ['A', 'B', 'C', 'D']
