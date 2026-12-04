"""Roles and what each may do (NFR-017/018).

Roles are assigned only by the server: new accounts are farmers (or admins when listed in ADMIN_EMAILS);
afterwards only an administrator can change a role. Every endpoint checks a permission, never a role name,
so adding a role means editing this table only.
"""
from typing import Literal

Role = Literal["farmer", "staff", "admin"]
ROLES: tuple[Role, ...] = ("farmer", "staff", "admin")
ROLE_LABELS = {"farmer": "Farmer", "staff": "Support staff", "admin": "Administrator"}

PERMISSIONS: dict[str, set[str]] = {
    "admin.view": {"staff", "admin"},      # open the administration area: users, models, health, audit log (read-only)
    "users.manage": {"admin"},             # change roles, deactivate/reactivate accounts, end sessions
    "catalogue.manage": {"admin"},         # enable/disable crops
}


def can(role: str | None, permission: str) -> bool:
    return role in PERMISSIONS.get(permission, set())
