import bcrypt
import secrets
import re
from datetime import datetime, timedelta
from fastapi import HTTPException, Response,Request
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
import os
from pathlib import Path
from dotenv import load_dotenv
from db.db import DB
from jose import jwt
from jose.exceptions import ExpiredSignatureError, JWTError


load_dotenv(Path(__file__).resolve().parents[1] / ".env")

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY doit être défini dans back_end/.env")

if len(SECRET_KEY) < 32:
    raise RuntimeError("JWT_SECRET_KEY doit contenir au moins 32 caractères")


MIN_PASSWORD_LENGTH = 12
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _validate_password(password: str):
    if len(password) < MIN_PASSWORD_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Le mot de passe doit contenir au moins {MIN_PASSWORD_LENGTH} caractères",
        )
    if len(password.encode("utf-8")) > 72:
        raise HTTPException(status_code=400, detail="Le mot de passe est trop long")


def _create_access_token(user):
    token_data = {
        "sub": user["username"],
        "id": user["id"],
        "privillege": user["privillege"],
        "must_change_password": bool(user["must_change_password"]),
        "session_version": user["session_version"],
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(token_data, SECRET_KEY, algorithm=ALGORITHM)


class Users: 
    def __init__(self):
        self.db = DB()
    
            
    # --- SIGN UP --- 
    def signup(self, username: str, password: str, immatricule: str, email: str):
        username = username.strip()
        immatricule = immatricule.strip()
        email = email.strip().lower()
        if not EMAIL_PATTERN.fullmatch(email):
            raise HTTPException(status_code=400, detail="Adresse e-mail invalide")
        _validate_password(password)

        conn = None
        try:
            conn = self.db.connect()

            query_check = text(
                "SELECT id FROM users WHERE username = :username OR email = :email"
            )
            result = conn.execute(query_check, {"username": username, "email": email})
            existing = result.mappings().first()
            if existing:
                raise HTTPException(status_code=409, detail="Nom d'utilisateur ou e-mail déjà utilisé")

            hashed_pw = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

            query_insert = text("""
                INSERT INTO users (username, email, password, immatricule, privillege)
                VALUES (:username, :email, :password, :immatricule, '')
            """)
            conn.execute(query_insert, {
                "username": username,
                "email": email,
                "password": hashed_pw,
                "immatricule": immatricule
            })
            conn.commit()

            return {"message": "Utilisateur créé avec succès"}

        except HTTPException as http_err:
            raise http_err
        except IntegrityError:
            raise HTTPException(status_code=409, detail="Nom d'utilisateur ou e-mail déjà utilisé")
        except Exception as e:
            raise HTTPException(status_code=500, detail="Erreur serveur")
        finally:
            if conn:
                conn.close()

    # --- SIGN IN ---
    
    def signin(self, immatricule: str, password: str):
        conn = None
        try:
            conn = self.db.connect()

            # Vérifier si l'utilisateur existe
            query = text("""
            SELECT *
            FROM users
            WHERE immatricule = :immatricule
        """)
            result = conn.execute(query, {"immatricule": immatricule})
            user = result.mappings().first()

            if not user:
                raise HTTPException(status_code=401, detail="Matricule introuvable")

            if user["is_blocked"]:
                raise HTTPException(status_code=403, detail="Compte bloqué")

            # Vérifier le mot de passe
            if not bcrypt.checkpw(password.encode("utf-8"), user["password"].encode("utf-8")):
                raise HTTPException(status_code=401, detail="Mot de passe incorrect")
            # Vérifier si l'utilisateur est validé
            if not user["validate_status"]:
                raise HTTPException(status_code=403, detail="Compte en attente de validation par un administrateur")

            token = _create_access_token(user)

            return {
                "message": "Connexion réussie",
                "access_token": token,
                "id": user["id"],
                "token_type": "bearer",
                "user": {"username": user["username"]},
                "privilege": user["privillege"],
                "must_change_password": bool(user["must_change_password"]),
            }

        except HTTPException as http_err:
            raise http_err
        except Exception as e:
            print(e)
            raise HTTPException(status_code=500, detail="Erreur serveur")
        finally:
            if conn:
                conn.close()

    
    def validate_user(self, request: Request, username: str, role: str,admin_password: str):
        conn = None
        try:
            current_user = self.get_current_user(request)
            admin_name = current_user.get("username")
            admin_id = current_user.get("id")

            if current_user.get("privillege") not in ["admin", "superadmin"]:
                raise HTTPException(status_code=403, detail="Accès refusé : privilège insuffisant")

            admin_data = self.getUserById(admin_id)["user"]

            if not bcrypt.checkpw(admin_password.encode("utf-8"), admin_data["password"].encode("utf-8")):
                raise HTTPException(status_code=401, detail="Mot de passe administrateur incorrect")

            conn = self.db.connect()
            query = text("""
                UPDATE users
                SET privillege = :role,
                    validate_status = TRUE,
                    validate_by = :admin_name,
                    validate_at = NOW(),
                    is_blocked = FALSE

                WHERE username = :username
            """)
            result = conn.execute(query, {
            "username": username,
            "admin_name": admin_name,
            "role": role
        })
            conn.commit()

            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Utilisateur introuvable")

            return {"message": f"Utilisateur {username} validé avec succès par {admin_name}"}

        except HTTPException as e:
            raise e
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            if conn:
                conn.close()
                
                
    def  block_user(self, request: Request, username: str,admin_password: str):
        conn = None
        try:
            current_user = self.get_current_user(request)
            admin_name = current_user.get("username")
            admin_id = current_user.get("id")

            if current_user.get("privillege") not in ["admin", "superadmin"]:
                raise HTTPException(status_code=403, detail="Accès refusé : privilège insuffisant")

            admin_data = self.getUserById(admin_id)["user"]

            if not bcrypt.checkpw(admin_password.encode("utf-8"), admin_data["password"].encode("utf-8")):
                raise HTTPException(status_code=401, detail="Mot de passe administrateur incorrect")

            conn = self.db.connect()
            query = text("""
                UPDATE users
                SET 
                    validate_status = FALSE,
                    block_by = :admin_name,
                    block_at = NOW(),
                    is_blocked = TRUE
                WHERE username = :username
            """)
            result = conn.execute(query, {
            "username": username,
            "admin_name": admin_name,
           
        })
            conn.commit()

            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Utilisateur introuvable")

            return {"message": f"Utilisateur {username} Bloqué avec succès par {admin_name}"}

        except HTTPException as e:
            raise e
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            if conn:
                conn.close()
                
                
    def update_user_role(self, request: Request, username: str, role: str, admin_password: str):
        conn = None
        try:
            current_user = self.get_current_user(request)
            admin_name = current_user.get("username")
            admin_id = current_user.get("id")

            if current_user.get("privillege") not in ["admin", "superadmin"]:
                raise HTTPException(status_code=403, detail="Accès refusé : privilège insuffisant")

            admin_data = self.getUserById(admin_id)["user"]
            if not bcrypt.checkpw(admin_password.encode("utf-8"), admin_data["password"].encode("utf-8")):
                raise HTTPException(status_code=401, detail="Mot de passe administrateur incorrect")

            conn = self.db.connect()
            query = text("""
                UPDATE users
                SET privillege = :role
                WHERE username = :username
            """)
            result = conn.execute(query, {"username": username, "role": role})
            conn.commit()

            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Utilisateur introuvable")

            return {"message": f"Rôle de {username} modifié avec succès par {admin_name}"}

        except HTTPException as e:
            raise e
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            if conn:
                conn.close()


    #liste des users
    def getListeUser(self):
        conn = None
        try:
            conn = self.db.connect()
            query = text("""
                SELECT 
                    id,
                    username,
                    immatricule,
                    privillege,
                    validate_status,
                    validate_by,
                    validate_at,
                    created_at,
                    block_by,
                    block_at,
                    is_blocked
                FROM users
                ORDER BY created_at DESC
            """)
            result = conn.execute(query)
            users = [dict(row._mapping) for row in result] 
            
            return {"users": users}

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération des utilisateurs : {e}")
        finally:
            if conn:
                conn.close()
                
                
    def getUserById(self,user_id: int ):
        conn = None
        try:
            conn = self.db.connect()
            query = text("""
                SELECT id, username, password,immatricule, privillege, created_at, validate_by, validate_at,validate_status, block_by, block_at, is_blocked
                FROM users
                WHERE id = :user_id
            """)
            result = conn.execute(query, {"user_id": user_id}).fetchone()

            if not result:
                raise HTTPException(status_code=404, detail="Utilisateur introuvable")

            user_data = dict(result._mapping)

            return {"user": user_data}

        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            if conn:
                conn.close()

    def get_current_user(self, request: Request, allow_password_change: bool = False):
        token = request.cookies.get("access_token")
        if not token:
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:].strip()
        if not token:
            raise HTTPException(status_code=401, detail="Non authentifié")

        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        except ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Session expirée")
        except JWTError:
            raise HTTPException(status_code=401, detail="Token invalide")

        conn = self.db.connect()
        try:
            user = conn.execute(text("""
                SELECT id, username, email, immatricule, privillege, created_at,
                      validate_status, is_blocked, must_change_password, session_version
                FROM users
                WHERE id = :user_id
            """), {"user_id": payload.get("id")}).mappings().first()
        finally:
            conn.close()

        if not user:
            raise HTTPException(status_code=401, detail="Utilisateur introuvable")
        if payload.get("session_version", 0) != user["session_version"]:
            raise HTTPException(status_code=401, detail="Session révoquée")
        if user["is_blocked"]:
            raise HTTPException(status_code=403, detail="Compte bloqué")
        if not user["validate_status"]:
            raise HTTPException(status_code=403, detail="Compte en attente de validation")

        user_data = dict(user)
        user_data["must_change_password"] = bool(user_data["must_change_password"])
        if user_data["must_change_password"] and not allow_password_change:
            raise HTTPException(status_code=403, detail="PASSWORD_CHANGE_REQUIRED")
        return user_data

    def get_account(self, request: Request):
        user = self.get_current_user(request, allow_password_change=True)
        return {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "immatricule": user["immatricule"],
            "privillege": user["privillege"],
            "created_at": user["created_at"],
            "validate_status": bool(user["validate_status"]),
            "must_change_password": user["must_change_password"],
        }

    def change_password(self, request: Request, current_password: str, new_password: str):
        current_user = self.get_current_user(request, allow_password_change=True)
        _validate_password(new_password)
        conn = self.db.connect()
        try:
            row = conn.execute(
                text("SELECT password FROM users WHERE id = :user_id"),
                {"user_id": current_user["id"]},
            ).mappings().first()
            if not row or not bcrypt.checkpw(
                current_password.encode("utf-8"), row["password"].encode("utf-8")
            ):
                raise HTTPException(status_code=400, detail="Mot de passe actuel incorrect")
            if bcrypt.checkpw(new_password.encode("utf-8"), row["password"].encode("utf-8")):
                raise HTTPException(status_code=400, detail="Choisissez un nouveau mot de passe")

            hashed_password = bcrypt.hashpw(
                new_password.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")
            conn.execute(text("""
                UPDATE users
                SET password = :password,
                    must_change_password = FALSE,
                    session_version = session_version + 1
                WHERE id = :user_id
            """), {"password": hashed_password, "user_id": current_user["id"]})
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        current_user["must_change_password"] = False
        current_user["session_version"] += 1
        return {
            "message": "Mot de passe modifié avec succès",
            "access_token": _create_access_token(current_user),
            "token_type": "bearer",
            "must_change_password": False,
        }

            
    # --- LOGOUT ---
    def logout(self, request: Request):
        current_user = self.get_current_user(request, allow_password_change=True)
        conn = self.db.connect()
        try:
            conn.execute(text("""
                UPDATE users
                SET session_version = session_version + 1
                WHERE id = :user_id
            """), {"user_id": current_user["id"]})
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        return {"message": "Déconnexion réussie"}
    
    #user non valider
    def get_pending_validation_count(self):
        conn = None
        try:
            conn = self.db.connect()
            query = text("SELECT COUNT(*) AS count FROM users WHERE validate_status = FALSE")
            result = conn.execute(query).fetchone()
            return {"count": result[0] if result else 0}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erreur lors du comptage des validations : {e}")
        finally:
            if conn:
                conn.close()

    def reset_user_password(self, request: Request, username: str, admin_password: str):
        conn = None

        try:
            current_user = self.get_current_user(request)
            admin_id = current_user.get("id")

            if current_user.get("privillege") not in ["admin", "superadmin"]:
                raise HTTPException(
                    status_code=403,
                    detail="Accès refusé : privilège insuffisant"
                )

            admin_data = self.getUserById(admin_id)["user"]

            if not bcrypt.checkpw(
                admin_password.encode("utf-8"),
                admin_data["password"].encode("utf-8")
            ):
                raise HTTPException(
                    status_code=401,
                    detail="Mot de passe administrateur incorrect"
                )

            new_password = secrets.token_urlsafe(24)
            hashed_password = bcrypt.hashpw(
                new_password.encode("utf-8"),
                bcrypt.gensalt()
            ).decode("utf-8")

            conn = self.db.connect()

            query = text("""
                UPDATE users
                SET password = :password,
                    must_change_password = TRUE,
                    session_version = session_version + 1
                WHERE username = :username
            """)

            result = conn.execute(query, {
                "username": username,
                "password": hashed_password
            })

            conn.commit()

            if result.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail="Utilisateur introuvable"
                )

            return {
            "message": f"Mot de passe de {username} réinitialisé avec succès",
            "temporary_password": new_password
        }

        except HTTPException:
            raise
        except Exception as error:
            if conn:
                conn.rollback()
            raise HTTPException(status_code=500, detail=str(error))

        finally:
            if conn:
                conn.close()
