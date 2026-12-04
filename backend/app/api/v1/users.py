from fastapi import APIRouter, HTTPException, status

from app.core.deps import DB, CurrentUser, forget_user
from app.core.security import hash_password, verify_password
from app.schemas.common import Message, serialize
from app.schemas.user import PasswordChange, UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return UserOut(**serialize(user))


@router.put("/me", response_model=UserOut)
def update_me(body: UserUpdate, user: CurrentUser, db: DB):
    changes = body.model_dump(exclude_unset=True)
    if changes:
        db.users.update_one({"_id": user["_id"]}, {"$set": changes})
        forget_user(user["_id"])
    return UserOut(**serialize(db.users.find_one({"_id": user["_id"]})))


@router.post("/me/password", response_model=Message)
def change_password(body: PasswordChange, user: CurrentUser, db: DB):
    if not verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    try:
        UserCreate.strong_enough(body.new_password)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    db.users.update_one({"_id": user["_id"]}, {"$set": {"password_hash": hash_password(body.new_password)}})
    forget_user(user["_id"])
    return Message(message="Password changed")
