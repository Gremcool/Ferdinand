"""Database layer (SQLite)."""
import datetime as dt
import os

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, LargeBinary,
    MetaData, String, Table, Text, create_engine, event, func, insert, select, update,
)

metadata = MetaData()

# One row per audit line (the auditors' list + the editable tracking fields).
rows = Table(
    "rows", metadata,
    Column("id", String(80), primary_key=True),
    Column("pos", Integer, nullable=False),            # original order
    Column("app", String(4)), Column("sec", String(80)), Column("sn", Integer),
    Column("doc", String(40)), Column("ref", String(40)), Column("doc_date", String(20)),
    Column("amt", Float), Column("plant", String(10)), Column("pname", String(80)),
    Column("mat", String(40)), Column("descr", Text), Column("mvt", String(10)),
    Column("batch", String(40)), Column("qty", Float), Column("val", Float),
    Column("wbs", String(60)), Column("typ", String(80)), Column("cat", Text),
    # editable fields
    Column("cmt", Text), Column("st", Text), Column("grp", String(8)),
    Column("miss", Text), Column("resp", Text), Column("dept", String(120)),
    Column("updated_by", String(200)), Column("updated_at", DateTime),
)

# Supporting documents supplied with the original file, linked to lines.
row_docs = Table(
    "row_docs", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("row_id", String(80), ForeignKey("rows.id"), index=True),
    Column("dk", String(300)),                       # file name in the documents table
    Column("pg", Integer), Column("label", Text),
    Column("mime", String(60)), Column("src", String(20)),   # src: package | uploaded
    Column("cp", Integer),                           # page in the compiled PDF (info only)
)

# The original document files (PDF / PNG).
documents = Table(
    "documents", metadata,
    Column("dk", String(300), primary_key=True),
    Column("mime", String(60)), Column("size", Integer),
    Column("data", LargeBinary),
)

# Documents uploaded by users in the app.
uploads = Table(
    "uploads", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("row_id", String(80), ForeignKey("rows.id"), index=True),
    Column("name", String(300)), Column("mime", String(80)), Column("size", Integer),
    Column("data", LargeBinary),
    Column("uploaded_by", String(200)), Column("uploaded_at", DateTime),
    Column("removed", Boolean, default=False, nullable=False),
    Column("removed_by", String(200)), Column("removed_at", DateTime),
    Column("reason", Text),
)

# Audit trail of every edit, upload and removal.
history = Table(
    "history", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("ts", DateTime, nullable=False),
    Column("who", String(200)), Column("action", String(40)),
    Column("row_id", String(80)), Column("detail", Text),
)

EDITABLE = {
    "grp": "Status", "st": "Status note", "miss": "Missing document",
    "resp": "Responsible", "dept": "Department", "cmt": "Comment",
}
GRP_LABEL = {"ok": "Supported", "part": "Partly supported", "open": "Still to support"}


def database_path() -> str:
    """SQLite file. On Railway mount a Volume at /data so it survives redeploys."""
    p = os.environ.get("DB_PATH", "").strip()
    if p:
        return p
    return "/data/oag_batch1.db" if os.path.isdir("/data") else "local.db"


def make_engine():
    path = database_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    eng = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False, "timeout": 30})

    @event.listens_for(eng, "connect")
    def _pragmas(conn, _):
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    metadata.create_all(eng)
    return eng


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)  # naive UTC


def _log(conn, who, action, row_id, detail):
    conn.execute(insert(history).values(
        ts=_now(), who=who, action=action, row_id=row_id, detail=detail))


# ---------- reads ----------
def load_rows(eng) -> list[dict]:
    with eng.connect() as c:
        return [dict(r._mapping) for r in c.execute(select(rows).order_by(rows.c.pos))]


def upload_counts(eng) -> dict:
    with eng.connect() as c:
        q = (select(uploads.c.row_id, func.count())
             .where(uploads.c.removed.is_(False)).group_by(uploads.c.row_id))
        return {r[0]: r[1] for r in c.execute(q)}


def doc_counts(eng) -> dict:
    with eng.connect() as c:
        q = select(row_docs.c.row_id, func.count()).group_by(row_docs.c.row_id)
        return {r[0]: r[1] for r in c.execute(q)}


def load_all_row_docs(eng) -> dict:
    with eng.connect() as c:
        out = {}
        for r in c.execute(select(row_docs).order_by(row_docs.c.id)):
            out.setdefault(r.row_id, []).append(dict(r._mapping))
        return out


def load_all_uploads(eng) -> dict:
    """Active uploads (metadata only) grouped by line."""
    cols = [c for c in uploads.c if c.name != "data"]
    with eng.connect() as c:
        out = {}
        for r in c.execute(select(*cols).where(uploads.c.removed.is_(False)).order_by(uploads.c.id)):
            out.setdefault(r.row_id, []).append(dict(r._mapping))
        return out


def load_row_docs(eng, row_id) -> list[dict]:
    with eng.connect() as c:
        q = select(row_docs).where(row_docs.c.row_id == row_id).order_by(row_docs.c.id)
        return [dict(r._mapping) for r in c.execute(q)]


def load_uploads(eng, row_id) -> list[dict]:
    """Upload metadata only (no file bytes)."""
    cols = [c for c in uploads.c if c.name != "data"]
    with eng.connect() as c:
        q = select(*cols).where(uploads.c.row_id == row_id).order_by(uploads.c.id)
        return [dict(r._mapping) for r in c.execute(q)]


def get_document(eng, dk):
    with eng.connect() as c:
        r = c.execute(select(documents.c.mime, documents.c.data).where(documents.c.dk == dk)).first()
    return (r[0], bytes(r[1])) if r and r[1] else (None, None)


def get_upload(eng, upload_id):
    with eng.connect() as c:
        r = c.execute(select(uploads.c.mime, uploads.c.data, uploads.c.name)
                      .where(uploads.c.id == upload_id, uploads.c.removed.is_(False))).first()
    return (r[0], bytes(r[1]), r[2]) if r and r[1] else (None, None, None)


def load_history(eng, limit=300) -> list[dict]:
    with eng.connect() as c:
        q = select(history).order_by(history.c.id.desc()).limit(limit)
        return [dict(r._mapping) for r in c.execute(q)]


# ---------- writes ----------
def update_row(eng, row_id, changes: dict, who: str) -> bool:
    """Save edited fields; log old -> new for each field that really changed."""
    with eng.begin() as c:
        cur = c.execute(select(rows).where(rows.c.id == row_id)).first()
        if cur is None:
            return False
        cur = cur._mapping
        diffs = {k: v for k, v in changes.items() if (cur[k] or "") != (v or "")}
        if not diffs:
            return False
        c.execute(update(rows).where(rows.c.id == row_id)
                  .values(**diffs, updated_by=who, updated_at=_now()))
        lines = []
        for k, v in diffs.items():
            old, new = cur[k] or "", v or ""
            if k == "grp":
                old, new = GRP_LABEL.get(old, old), GRP_LABEL.get(new, new)
            lines.append(f"{EDITABLE[k]}: '{old[:150]}' -> '{new[:150]}'")
        _log(c, who, "Edited", row_id, "\n".join(lines))
    return True


def add_uploads(eng, row_id, files, who):
    """files: iterable of (name, mime, bytes). Returns [(upload_id, name), ...]."""
    out = []
    with eng.begin() as c:
        for name, mime, data in files:
            res = c.execute(insert(uploads).values(
                row_id=row_id, name=name[:300], mime=(mime or "")[:80], size=len(data), data=data,
                uploaded_by=who, uploaded_at=_now(), removed=False))
            out.append((res.inserted_primary_key[0], name))
            _log(c, who, "Uploaded", row_id, name)
    return out


def remove_upload(eng, upload_id, who, reason=""):
    """Delete the file bytes but keep who/when in the record and the history."""
    with eng.begin() as c:
        r = c.execute(select(uploads.c.row_id, uploads.c.name)
                      .where(uploads.c.id == upload_id)).first()
        if not r:
            return
        c.execute(update(uploads).where(uploads.c.id == upload_id).values(
            removed=True, removed_by=who, removed_at=_now(), reason=reason, data=None))
        _log(c, who, "Removed", r[0], r[1] + (f" ({reason})" if reason else ""))
