import secrets

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from passlib.context import CryptContext

from .db import Account, Order, SessionLocal
from .schemas import LoginIn, OrderIn, SignupIn

app = FastAPI()
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
TOKENS: dict[str, int] = {}


def current_account_id(authorization: str = Header(...)) -> int:
    account_id = TOKENS.get(authorization.removeprefix("Bearer "))
    if account_id is None:
        raise HTTPException(status_code=401)
    return account_id


@app.get("/privacy")
def privacy_notice():
    return FileResponse("static/privacy.html")


@app.post("/api/signup", status_code=201)
def signup(body: SignupIn):
    with SessionLocal() as db:
        account = Account(
            email=body.email,
            full_name=body.full_name,
            mobile_number=body.mobile_number,
            delivery_address=body.delivery_address,
            password_hash=pwd.hash(body.password),
        )
        db.add(account)
        db.commit()
        return {"id": account.id}


@app.post("/api/login")
def login(body: LoginIn):
    with SessionLocal() as db:
        account = db.query(Account).filter_by(email=body.email).first()
        if not account or not pwd.verify(body.password, account.password_hash):
            raise HTTPException(status_code=401)
        token = secrets.token_urlsafe(32)
        TOKENS[token] = account.id
        return {"token": token}


@app.post("/api/orders", status_code=201)
def create_order(body: OrderIn, account_id: int = Depends(current_account_id)):
    with SessionLocal() as db:
        order = Order(account_id=account_id, total=body.total)
        db.add(order)
        db.commit()
        return {"id": order.id}
