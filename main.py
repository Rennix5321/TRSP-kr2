from fastapi import FastAPI, HTTPException, Request, Response, Cookie, Header, Depends
from pydantic import BaseModel, field_validator
from typing import Optional, List
from uuid import uuid4
import time
from itsdangerous import Signer, BadSignature

app = FastAPI()

SECRET_KEY = "super-secret-key"
signer = Signer(SECRET_KEY)


#3.1


class UserCreate(BaseModel):
    name: str
    email: str
    age: Optional[int] = None
    is_subscribed: Optional[bool] = False

    @field_validator("age")
    def validate_age(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Возраст должен быть положительным")
        return v


@app.post("/create_user")
def create_user(user: UserCreate):
    return user



#3.2


products = [
    {"product_id": 123, "name": "Smartphone", "category": "Electronics", "price": 599.99},
    {"product_id": 456, "name": "Phone Case", "category": "Accessories", "price": 19.99},
    {"product_id": 789, "name": "Iphone", "category": "Electronics", "price": 1299.99},
    {"product_id": 101, "name": "Headphones", "category": "Accessories", "price": 99.99},
    {"product_id": 202, "name": "Smartwatch", "category": "Electronics", "price": 299.99},
]


@app.get("/product/{product_id}")
def get_product(product_id: int):
    for p in products:
        if p["product_id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Product not found")


@app.get("/products/search")
def search_products(keyword: str, category: Optional[str] = None, limit: int = 10):
    result = []

    for p in products:
        if keyword.lower() in p["name"].lower():
            if category is None or p["category"] == category:
                result.append(p)

    return result[:limit]



#5.1–5.2


fake_user = {
    "username": "user123",
    "password": "password123"
}


@app.post("/login")
def login(response: Response, username: str, password: str):
    if username != fake_user["username"] or password != fake_user["password"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user_id = str(uuid4())
    token = signer.sign(user_id.encode()).decode()

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        max_age=300
    )

    return {"message": "Logged in"}


def verify_token(session_token: str):
    try:
        user_id = signer.unsign(session_token.encode()).decode()
        return user_id
    except BadSignature:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/user")
def get_user(session_token: Optional[str] = Cookie(None)):
    if not session_token:
        raise HTTPException(status_code=401, detail="Unauthorized")

    user_id = verify_token(session_token)
    return {"user_id": user_id}



#5.3


SESSION_LIFETIME = 300
REFRESH_THRESHOLD = 180


def create_session_token(user_id: str):
    timestamp = int(time.time())
    data = f"{user_id}.{timestamp}"
    signed = signer.sign(data.encode()).decode()
    return signed


def parse_session_token(token: str):
    try:
        data = signer.unsign(token.encode()).decode()
        user_id, timestamp = data.split(".")
        return user_id, int(timestamp)
    except:
        raise HTTPException(status_code=401, detail="Invalid session")


@app.get("/profile")
def profile(response: Response, session_token: Optional[str] = Cookie(None)):
    if not session_token:
        raise HTTPException(status_code=401, detail="Session expired")

    user_id, timestamp = parse_session_token(session_token)
    now = int(time.time())

    if now - timestamp > SESSION_LIFETIME:
        raise HTTPException(status_code=401, detail="Session expired")

    if REFRESH_THRESHOLD <= now - timestamp < SESSION_LIFETIME:
        new_token = create_session_token(user_id)
        response.set_cookie("session_token", new_token, httponly=True, max_age=300)

    return {"user_id": user_id}



#5.4


@app.get("/headers")
def get_headers(
    user_agent: Optional[str] = Header(None),
    accept_language: Optional[str] = Header(None)
):
    if not user_agent or not accept_language:
        raise HTTPException(status_code=400, detail="Missing headers")

    return {
        "User-Agent": user_agent,
        "Accept-Language": accept_language
    }



#5.5


class CommonHeaders(BaseModel):
    user_agent: str
    accept_language: str


def get_common_headers(
    user_agent: str = Header(...),
    accept_language: str = Header(...)
):
    return CommonHeaders(
        user_agent=user_agent,
        accept_language=accept_language
    )


@app.get("/info")
def info(response: Response, headers: CommonHeaders = Depends(get_common_headers)):
    response.headers["X-Server-Time"] = time.strftime("%Y-%m-%dT%H:%M:%S")

    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": headers.user_agent,
            "Accept-Language": headers.accept_language
        }
    }