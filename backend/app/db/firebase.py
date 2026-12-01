import json
from pathlib import Path

import firebase_admin
from firebase_admin import credentials, db

from app.core.config import get_settings

settings = get_settings()


def init_firebase() -> None:
    if firebase_admin._apps:
        return
    sa_val = settings.firebase_service_account_json.strip()
    if sa_val:
        if sa_val.startswith("{"):
            cred = credentials.Certificate(json.loads(sa_val))
        else:
            cred = credentials.Certificate(str(Path(sa_val)))
        firebase_admin.initialize_app(
            cred,
            {"databaseURL": settings.firebase_database_url},
        )
    else:
        firebase_admin.initialize_app(
            options={"databaseURL": settings.firebase_database_url},
        )


def get_rtdb_ref(path: str = "/") -> db.Reference:
    init_firebase()
    return db.reference(path)
