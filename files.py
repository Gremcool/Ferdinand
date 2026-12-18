"""Documents are stored in the database (source of truth) and mirrored to ./static so the
browser can open them directly (PDF viewer, #page=N, print). Rebuilt automatically at start-up."""
import re
from pathlib import Path

from sqlalchemy import select

import db

ROOT = Path(__file__).resolve().parent / "static"


def safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._ ()\-]+", "_", name)[:120] or "file"


def doc_rel(dk: str) -> str:
    return f"docs/{dk}"


def up_rel(upload_id: int, name: str) -> str:
    return f"uploads/{upload_id}_{safe(name)}"


def write_upload(upload_id: int, name: str, data: bytes):
    p = ROOT / up_rel(upload_id, name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def delete_upload(upload_id: int, name: str):
    (ROOT / up_rel(upload_id, name)).unlink(missing_ok=True)


def sync(eng):
    """Write any document / upload that is in the database but not yet on disk."""
    (ROOT / "docs").mkdir(parents=True, exist_ok=True)
    (ROOT / "uploads").mkdir(parents=True, exist_ok=True)
    with eng.connect() as c:
        names = [r[0] for r in c.execute(select(db.documents.c.dk))]
        ups = [(r[0], r[1]) for r in c.execute(
            select(db.uploads.c.id, db.uploads.c.name).where(db.uploads.c.removed.is_(False)))]
    for dk in names:
        p = ROOT / doc_rel(dk)
        if Path(dk).name == dk and not p.exists():
            _, data = db.get_document(eng, dk)
            if data:
                p.write_bytes(data)
    for uid, name in ups:
        if not (ROOT / up_rel(uid, name)).exists():
            _, data, _ = db.get_upload(eng, uid)
            if data:
                write_upload(uid, name, data)
