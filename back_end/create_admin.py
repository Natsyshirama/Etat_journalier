import os

import bcrypt
from sqlalchemy import text

from db.db import DB

username = os.getenv("INITIAL_ADMIN_USERNAME")
email = os.getenv("INITIAL_ADMIN_EMAIL")
password = os.getenv("INITIAL_ADMIN_PASSWORD")
immatricule = os.getenv("INITIAL_ADMIN_IMMATRICULE")

if not all((username, email, password, immatricule)):
    raise RuntimeError(
        "INITIAL_ADMIN_USERNAME, INITIAL_ADMIN_EMAIL, INITIAL_ADMIN_PASSWORD "
        "et INITIAL_ADMIN_IMMATRICULE doivent être définis dans back_end/.env"
    )

if len(password) < 12 or len(password.encode("utf-8")) > 72:
    raise RuntimeError("Le mot de passe initial doit contenir 12 à 72 octets")

hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

conn = DB().connect()
try:
    conn.execute(
        text("""
            INSERT IGNORE INTO users (
                username, email, password, immatricule, privillege,
                validate_status, is_blocked, validate_by, validate_at
            )
            VALUES (
                :username, :email, :password, :immatricule, :privillege,
                TRUE, FALSE, 'script', NOW()
            )
        """),
        {
            "username": username,
            "email": email.strip().lower(),
            "password": hashed_password,
            "immatricule": immatricule,
            "privillege": "admin",
        },
    )
    conn.commit()
except Exception:
    conn.rollback()
    raise
finally:
    conn.close()

print("Compte administrateur créé ou déjà existant.")