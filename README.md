# Todo REST API (FastAPI + JWT)
Register, log in, then manage your own todos. Passwords are hashed with PBKDF2; tokens expire after 1 hour.

```bash
pip install -r requirements.txt
uvicorn main:app --reload      # docs at http://localhost:8000/docs
pytest
```
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | /register | no | Create account |
| POST | /login | no | Get JWT |
| GET | /todos?done=true | yes | List (filter optional) |
| POST/PUT/DELETE | /todos[/id] | yes | Create / update / delete |

Next steps: swap SQLite for PostgreSQL (SQLAlchemy), add refresh tokens, add Docker.
