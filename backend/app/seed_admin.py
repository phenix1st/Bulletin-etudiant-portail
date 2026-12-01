from datetime import UTC, datetime
import os
import uuid

from app.core.security import generate_temporary_password, hash_password
from app.db.firebase import get_rtdb_ref


def seed_initial_admin() -> None:
    username = os.getenv("INITIAL_ADMIN_USERNAME", "aziz123").strip()
    password = os.getenv("INITIAL_ADMIN_PASSWORD") or generate_temporary_password(14)

    existing_id = get_rtdb_ref(f"indexes/adminByUsername/{username}").get()
    if existing_id:
        print(f"Admin '{username}' already exists.")
        return

    admin_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()
    get_rtdb_ref("/").update(
        {
            f"admins/{admin_id}": {
                "username": username,
                "password_hash": hash_password(password),
                "role": "super_admin",
                "is_active": True,
                "is_deleted": False,
                "must_change_password": False,
                "last_login": None,
                "created_at": now,
            },
            f"indexes/adminByUsername/{username}": admin_id,
        }
    )
    print("=== Initial Super Admin Created ===")
    print(f"Username: {username}")
    print(f"Password: {password}")


if __name__ == "__main__":
    seed_initial_admin()
