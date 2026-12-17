import os

from fastapi import APIRouter, UploadFile, File, FastAPI, Response, Depends, Form, Request, HTTPException, Query

from controller.Users import ACCESS_TOKEN_EXPIRE_MINUTES, Users
from fastapi.responses import StreamingResponse
from typing import List
from typing import Optional
from fastapi.responses import JSONResponse
from decimal import Decimal
import json
import time
import asyncio 
from fastapi.responses import FileResponse
import io  ,os
router = APIRouter()
user= Users()
ACCESS_TOKEN_COOKIE = "access_token"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").strip().lower() == "true"
COOKIE_SAMESITE = "strict"


def set_auth_cookie(response: Response, token: str):
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=token,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path="/",
    )

#  ------------  LOGIN  -----------  

# --- SIGNUP ---
@router.post("/signup")
def signup(
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    immatricule: str = Form(...),
):
    return user.signup(username, password, immatricule, email)

# --- SIGNIN ---
@router.post("/signin")
def signin(response: Response, immatricule: str = Form(...), password: str = Form(...)):
    result = user.signin(immatricule, password)
    set_auth_cookie(response, result.pop("access_token"))
    return result

# --- GET CURRENT USER ---
def get_user_from_request(request: Request):
    return user.get_current_user(request)

# --- ROUTE PROTÉGÉE ---
@router.get("/protected")
def protected(request: Request):
    return user.get_current_user(request, allow_password_change=True)


@router.get("/account/me")
def get_my_account(request: Request):
    return user.get_account(request)


@router.put("/account/password")
def change_my_password(
    response: Response,
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
):
    result = user.change_password(request, current_password, new_password)
    set_auth_cookie(response, result.pop("access_token"))
    return result

@router.post("/validate_user")
def validate_user(
    request: Request,
    username: str = Form(...),
    role: str = Form(...),
    admin_password: str = Form(...)
):
    current_user = user.get_current_user(request)

    if current_user.get("privillege") not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Accès refusé")
    
    return user.validate_user(request, username,role,admin_password)


@router.post("/block_user")
def block_user(
    request: Request,
    username: str = Form(...),
    admin_password: str = Form(...)
):
    
    current_user = user.get_current_user(request)
    if current_user.get("privillege") not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Accès refusé")
    
    return user.block_user(request, username, admin_password)


@router.post("/update_user_role")
def update_user_role(
    request: Request,
    username: str = Form(...),
    role: str = Form(...),
    admin_password: str = Form(...)
):
    current_user = user.get_current_user(request)

    if current_user.get("privillege") not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Accès refusé")
    return user.update_user_role(request, username, role, admin_password)

@router.get("/users")
def get_users(request: Request):
    current_user = user.get_current_user(request)

    if current_user.get("privillege") not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Accès refusé")

    return user.getListeUser()

@router.get("/users/pending_count")
def get_pending_count(request: Request):
    user.get_current_user(request)
    return user.get_pending_validation_count()

@router.get("/user/{user_id}")
def get_users(request: Request, user_id: int):
    current_user = user.get_current_user(request)

    if current_user.get("privillege") not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Accès refusé")

    return user.getUserById(user_id)


# --- LOGOUT ---

@router.post("/logout")
def logout(request: Request, response: Response):
    result = user.logout(request)
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE,
        path="/",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
    )
    return result


api_router = router