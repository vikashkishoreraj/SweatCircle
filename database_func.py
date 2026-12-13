from argon2.exceptions import VerifyMismatchError
import sqlite3
from argon2 import PasswordHasher

DB_PATH = "users.db"
ph = PasswordHasher()

def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
            """
        )
        conn.commit()


def register_user(username: str, password: str) -> bool:
    password_hash = ph.hash(password)
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # Username already exists


def verify_login(username: str, password: str) -> bool:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    if row is None:
        return False

    stored_hash = row[0]
    try:
        ph.verify(stored_hash, password)
        # Rehash automatically if Argon2 parameters were upgraded
        if ph.check_needs_rehash(stored_hash):
            new_hash = ph.hash(password)
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    "UPDATE users SET password_hash = ? WHERE username = ?",
                    (new_hash, username),
                )
                conn.commit()
        return True
    except VerifyMismatchError:
        return False
