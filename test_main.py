import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def auth():
    client.post("/register", json={"email": "a@b.com", "password": "secret1"})
    r = client.post("/login", json={"email": "a@b.com", "password": "secret1"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_requires_auth():
    assert client.get("/todos").status_code in (401, 403)


def test_crud_flow():
    h = auth()
    r = client.post("/todos", json={"title": "Write tests"}, headers=h)
    assert r.status_code == 201
    tid = r.json()["id"]
    assert len(client.get("/todos", headers=h).json()) == 1
    assert client.put(f"/todos/{tid}", json={"title": "Write tests", "done": True}, headers=h).status_code == 200
    assert client.get("/todos?done=true", headers=h).json()[0]["done"] == 1
    assert client.delete(f"/todos/{tid}", headers=h).status_code == 204
    assert client.get("/todos", headers=h).json() == []


def test_duplicate_register():
    client.post("/register", json={"email": "d@d.com", "password": "secret1"})
    assert client.post("/register", json={"email": "d@d.com", "password": "secret1"}).status_code == 409
