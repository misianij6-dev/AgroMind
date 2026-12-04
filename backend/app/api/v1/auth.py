import logging
import smtplib
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status
from pymongo.errors import DuplicateKeyError

from app.core import ratelimit
from app.core.config import get_settings
from app.core.deps import DB, CurrentUser, client_ip, forget_user
from app.core.security import (create_access_token, hash_password, hash_reset_token, new_reset_token,
                               verify_password)
from app.schemas.common import Message, serialize
from app.schemas.user import (LoginRequest, PasswordResetConfirm, PasswordResetRequest, TokenOut, UserCreate,
                              UserOut)
from app.services import audit

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger(__name__)
_DUMMY_HASH = hash_password("timing-equaliser-1")


def _token_response(user: dict) -> TokenOut:
    token = create_access_token(str(user["_id"]), user["role"], user.get("token_version", 0))
    return TokenOut(access_token=token, user=UserOut(**serialize(user)))


def _too_many(seconds: int) -> HTTPException:
    minutes = max(1, round(seconds / 60))
    return HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                         f"Too many attempts. Please wait {minutes} minute{'s' if minutes > 1 else ''} and try again.",
                         headers={"Retry-After": str(seconds)})


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: UserCreate, db: DB):
    email = body.email.lower()
    role = "admin" if email in get_settings().admin_email_set else "farmer"
    doc = {"name": body.name.strip(), "email": email, "password_hash": hash_password(body.password), "role": role,
           "phone": body.phone, "user_type": body.user_type, "active": True, "token_version": 0,
           "created_at": datetime.now(UTC)}
    try:
        doc["_id"] = db.users.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists") from None
    return _token_response(doc)


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, db: DB, request: Request):
    email, ip = body.email.lower(), client_ip(request)
    wait = max(ratelimit.login_failures_by_email.blocked_for(email), ratelimit.login_failures_by_ip.blocked_for(ip))
    if wait:
        raise _too_many(wait)
    user = db.users.find_one({"email": email})
    ok = verify_password(body.password, user["password_hash"] if user else _DUMMY_HASH)
    if not user or not ok or user.get("active") is False:
        ratelimit.login_failures_by_email.hit(email)
        ratelimit.login_failures_by_ip.hit(ip)
        if user and ratelimit.login_failures_by_email.blocked_for(email):
            audit.record(db, "login.locked", target=user, ip=ip)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    ratelimit.login_failures_by_email.reset(email)
    db.users.update_one({"_id": user["_id"]}, {"$set": {"last_login_at": datetime.now(UTC)}})
    return _token_response(user)


@router.post("/logout", response_model=Message)
def logout(_: CurrentUser):
    # Tokens are stateless; the client discards its token. Endpoint exists for a uniform client flow.
    return Message(message="Logged out")


def _send_reset_email(to: str, link: str) -> None:
    s = get_settings()
    if not s.smtp_host:
        if s.environment == "development":
            log.info("Password reset link (dev, no SMTP configured) for %s: %s", to, link)
        return
    msg = EmailMessage()
    msg["Subject"] = "Reset your AgroMind password"
    msg["From"] = s.smtp_from or s.smtp_user
    msg["To"] = to
    msg.set_content(f"Use this link within {s.password_reset_minutes} minutes to reset your password:\n{link}\n\n"
                    "If you did not request this, ignore this email.")
    try:
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
            smtp.starttls()
            if s.smtp_user:
                smtp.login(s.smtp_user, s.smtp_password)
            smtp.send_message(msg)
    except Exception:
        log.exception("password reset email failed")


@router.post("/password-reset/request", response_model=Message)
def request_reset(body: PasswordResetRequest, db: DB, tasks: BackgroundTasks, request: Request):
    s = get_settings()
    email, ip = body.email.lower(), client_ip(request)
    wait = max(ratelimit.reset_requests_by_email.blocked_for(email), ratelimit.reset_requests_by_ip.blocked_for(ip))
    if wait:
        raise _too_many(wait)
    ratelimit.reset_requests_by_email.hit(email)
    ratelimit.reset_requests_by_ip.hit(ip)
    user = db.users.find_one({"email": email, "active": {"$ne": False}})
    if user:
        raw, hashed = new_reset_token()
        db.password_resets.delete_many({"user_id": user["_id"]})
        db.password_resets.insert_one({"user_id": user["_id"], "token_hash": hashed,
                                       "expires_at": datetime.now(UTC) + timedelta(minutes=s.password_reset_minutes)})
        tasks.add_task(_send_reset_email, user["email"], f"{s.frontend_url}/reset-password?token={raw}")
    # Same answer whether or not the account exists (no account enumeration)
    return Message(message="If an account exists for this email, a reset link has been sent.")


@router.post("/password-reset/confirm", response_model=Message)
def confirm_reset(body: PasswordResetConfirm, db: DB):
    rec = db.password_resets.find_one({"token_hash": hash_reset_token(body.token)})
    if not rec or rec["expires_at"].replace(tzinfo=rec["expires_at"].tzinfo or UTC) < datetime.now(UTC):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This reset link is invalid or has expired")
    UserCreate.strong_enough(body.new_password)
    # new password ends every existing session
    db.users.update_one({"_id": rec["user_id"]}, {"$set": {"password_hash": hash_password(body.new_password)},
                                                  "$inc": {"token_version": 1}})
    db.password_resets.delete_many({"user_id": rec["user_id"]})
    forget_user(rec["user_id"])
    return Message(message="Password updated. You can now sign in.")
