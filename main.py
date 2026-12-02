
import hashlib, hmac, os, sqlite3, time
from typing import Optional
import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

SECRET = os.getenv("JWT_SECRET", "change-me")
DB_PATH = os.getenv("DB_PATH", "todos.db")
app = FastAPI(title="Todo API")
bearer = HTTPBearer()


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE, pw TEXT, salt TEXT);
    CREATE TABLE IF NOT EXISTS todos(id INTEGER PRIMARY KEY, user_id INT, title TEXT, done INT DEFAULT 0);
    """)
    return conn


def hash_pw(pw: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100_000).hex()


class Credentials(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=6)


class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False


def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer)) -> int:
    try:
        return int(jwt.decode(cred.credentials, SECRET, algorithms=["HS256"])["sub"])
    except Exception:
        raise HTTPException(401, "Invalid or expired token")


@app.post("/register", status_code=201)
def register(c: Credentials):
    salt = os.urandom(8).hex()
    try:
        with db() as conn:
            conn.execute("INSERT INTO users(email,pw,salt) VALUES(?,?,?)", (c.email, hash_pw(c.password, salt), salt))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email already registered")
    return {"message": "registered"}


@app.post("/login")
def login(c: Credentials):
    with db() as conn:
        u = conn.execute("SELECT * FROM users WHERE email=?", (c.email,)).fetchone()
    if not u or not hmac.compare_digest(u["pw"], hash_pw(c.password, u["salt"])):
        raise HTTPException(401, "Wrong email or password")
    token = jwt.encode({"sub": str(u["id"]), "exp": int(time.time()) + 3600}, SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


@app.get("/todos")
def list_todos(done: Optional[bool] = None, uid: int = Depends(current_user)):
    q, args = "SELECT * FROM todos WHERE user_id=?", [uid]
    if done is not None:
        q += " AND done=?"; args.append(int(done))
    with db() as conn:
        return [dict(r) for r in conn.execute(q, args)]


@app.post("/todos", status_code=201)
def create_todo(t: TodoIn, uid: int = Depends(current_user)):
    with db() as conn:
        cur = conn.execute("INSERT INTO todos(user_id,title,done) VALUES(?,?,?)", (uid, t.title, int(t.done)))
        return {"id": cur.lastrowid, **t.model_dump()}


@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, t: TodoIn, uid: int = Depends(current_user)):
    with db() as conn:
        cur = conn.execute("UPDATE todos SET title=?, done=? WHERE id=? AND user_id=?", (t.title, int(t.done), todo_id, uid))
    if cur.rowcount == 0:
        raise HTTPException(404, "Todo not found")
    return {"id": todo_id, **t.model_dump()}


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int, uid: int = Depends(current_user)):
    with db() as conn:
        cur = conn.execute("DELETE FROM todos WHERE id=? AND user_id=?", (todo_id, uid))
    if cur.rowcount == 0:
        raise HTTPException(404, "Todo not found")
