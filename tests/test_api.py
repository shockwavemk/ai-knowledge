import os
import sys
import pytest
from fastapi.testclient import TestClient

# Ensure service app is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'service'))
from app.main import app

client = TestClient(app)


def test_query_endpoint_empty():
    resp = client.post('/query', json={'query': 'hello', 'top_k': 3})
    assert resp.status_code == 200
    data = resp.json()
    assert 'results' in data
    assert data['query'] == 'hello'
    assert data['top_k'] == 3


def test_sync_endpoint():
    resp = client.post('/sync')
    assert resp.status_code == 200
    data = resp.json()
    assert data.get('status') == 'started'
