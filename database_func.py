import sqlite3
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

DB_PATH = "users.db"
ph = PasswordHasher()


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS circles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                owner_id INTEGER NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS circle_members (
                circle_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                PRIMARY KEY (circle_id, user_id),
                FOREIGN KEY (circle_id) REFERENCES circles (id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()


def register_user(username: str, password: str) -> int | None:
    password_hash = ph.hash(password)
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            cur = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
            conn.commit()
            return cur.lastrowid
    except sqlite3.IntegrityError:
        return None


def verify_login(username: str, password: str) -> int | None:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    if row is None:
        return None

    user_id, stored_hash = row
    try:
        ph.verify(stored_hash, password)
        if ph.check_needs_rehash(stored_hash):
            new_hash = ph.hash(password)
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (new_hash, user_id),
                )
                conn.commit()
        return user_id
    except VerifyMismatchError:
        return None


def create_circle(circle_name: str, owner_id: int) -> int | None:
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            cur = conn.execute(
                "INSERT INTO circles (name, owner_id) VALUES (?, ?)",
                (circle_name, owner_id),
            )
            circle_id = cur.lastrowid
            conn.execute(
                "INSERT INTO circle_members (circle_id, user_id, role) VALUES (?, ?, 'owner')",
                (circle_id, owner_id),
            )
            conn.commit()
            return circle_id
    except sqlite3.IntegrityError:
        return None


def add_user_to_circle(circle_id: int, user_id: int, role: str = "member") -> bool:
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO circle_members (circle_id, user_id, role) VALUES (?, ?, ?)",
                (circle_id, user_id, role),
            )
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # Already a member or invalid circle_id/user_id


def get_circle_members(circle_id: int) -> list[tuple[int, str, str]]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT u.id, u.username, cm.role
            FROM circle_members cm
            JOIN users u ON u.id = cm.user_id
            WHERE cm.circle_id = ?
            ORDER BY u.username
            """,
            (circle_id,),
        ).fetchall()
    return rows

def get_user_circles(user_id: int) -> list[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT c.id, c.name, c.owner_id, cm.role
            FROM circle_members cm
            JOIN circles c ON c.id = cm.circle_id
            WHERE cm.user_id = ?
            ORDER BY c.name
            """,
            (user_id,),
        ).fetchall()
    return [
        {"id": r[0], "name": r[1], "owner_id": r[2], "role": r[3]}
        for r in rows
    ]

def get_user_by_username(username: str) -> int | None:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    return row[0] if row else None

# if __name__ == "__main__":
#     init_db()
#     alice_id = register_user("alice", "S3cur3P@ssword!")
#     bob_id = register_user("bob", "An0therStr0ngP@ss!")
#     if verify_login("alice", "S3cur3P@ssword!") and alice_id and bob_id:
#         circle_id = create_circle("Close Friends", alice_id)
#         if circle_id:
#             add_user_to_circle(circle_id, bob_id)
#             print("Members:", get_circle_members(circle_id))