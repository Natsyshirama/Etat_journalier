from sqlalchemy import inspect, text

from db.db import DB


CREATE_USERS_TABLE = """
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(255) UNIQUE NOT NULL,
        email VARCHAR(255) NULL UNIQUE,
        password VARCHAR(255) NOT NULL,
        immatricule VARCHAR(50) NOT NULL,
        privillege VARCHAR(50) NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        validate_at TIMESTAMP NULL,
        validate_by VARCHAR(255) NULL,
        validate_status BOOLEAN DEFAULT FALSE,
        block_by VARCHAR(255) NULL,
        block_at TIMESTAMP NULL,
        is_blocked BOOLEAN DEFAULT FALSE,
        must_change_password BOOLEAN NOT NULL DEFAULT FALSE,
        session_version INT NOT NULL DEFAULT 0
    )
"""

ALTER_USERS_TABLE = (
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS email VARCHAR(255) NOT NULL UNIQUE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS validate_at TIMESTAMP NULL",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS validate_by VARCHAR(255) NULL",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS validate_status BOOLEAN DEFAULT FALSE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS block_by VARCHAR(255) NULL",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS block_at TIMESTAMP NULL",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_blocked BOOLEAN DEFAULT FALSE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS session_version INT NOT NULL DEFAULT 0",
)


def migrate_users():
    conn = DB().connect()
    try:
        conn.execute(text(CREATE_USERS_TABLE))
        for query in ALTER_USERS_TABLE:
            conn.execute(text(query))
        email_index_exists = any(
            index.get("unique") and index.get("column_names") == ["email"]
            for index in inspect(conn).get_indexes("users")
        )
        if not email_index_exists:
            conn.execute(text("CREATE UNIQUE INDEX uq_users_email ON users (email)"))
        conn.commit()
        print("Migration de la table users terminée.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    migrate_users()