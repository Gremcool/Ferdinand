"""Load the OAG Batch one package (dashboard HTML + Supporting_documents) into the database.

    python seed.py "OAG_Batch_one_dashboard_FINAL.zip"      (or the extracted folder)

The app can also do this itself from its first-run screen. Safe to re-run: existing lines
and documents are skipped, so edits made in the app are never overwritten.
"""
import json
import os
import sys
import zipfile

from sqlalchemy import insert, select

import db


def _open_package(path):
    """Return (html_text, {filename: reader}) for a zip file or an extracted folder."""
    files = {}
    if os.path.isdir(path):
        html = None
        for root, _, names in os.walk(path):
            for n in names:
                full = os.path.join(root, n)
                if n.lower().endswith(".html") and html is None:
                    html = full
                if os.path.basename(root) == "Supporting_documents":
                    files[n] = (lambda p=full: open(p, "rb").read())
        if html is None:
            raise ValueError("No .html dashboard found in the folder")
        return open(html, encoding="utf-8").read(), files, None
    z = zipfile.ZipFile(path)
    html = None
    for info in z.infolist():
        if info.is_dir():
            continue
        parts = info.filename.replace("\\", "/").split("/")
        if parts[-1].lower().endswith(".html") and html is None:
            html = info.filename
        if len(parts) > 1 and parts[-2] == "Supporting_documents":
            files[parts[-1]] = (lambda i=info: z.read(i))
    if html is None:
        raise ValueError("No .html dashboard found in the zip")
    return z.read(html).decode("utf-8"), files, z


def parse_rows(html):
    i = html.index("const ROWS=") + len("const ROWS=")
    rows, _ = json.JSONDecoder().raw_decode(html[i:])
    return rows


def load(path, eng, log=print):
    html, files, z = _open_package(path)
    lines = parse_rows(html)
    need = {d["f"] for r in lines for d in r["docs"]}
    missing = sorted(need - set(files))
    if missing:
        raise ValueError(f"{len(missing)} document(s) referenced by the dashboard are not in the "
                         f"Supporting_documents folder, e.g. {missing[0]}")
    log(f"{len(lines)} lines, {len(need)} documents")

    with eng.begin() as c:
        have = {r[0] for r in c.execute(select(db.rows.c.id))}
        links = {(r[0], r[1], r[2]) for r in c.execute(
            select(db.row_docs.c.row_id, db.row_docs.c.dk, db.row_docs.c.label))}
        n = nd = 0
        for pos, r in enumerate(lines):
            if r["id"] not in have:                      # new line: insert it; existing lines are never changed
                c.execute(insert(db.rows).values(
                    id=r["id"], pos=pos, app=r["app"], sec=r["sec"], sn=r["sn"], doc=r["doc"],
                    ref=r["ref"], doc_date=r["date"], amt=r["amt"], plant=r["plant"],
                    pname=r["pname"], mat=r["mat"], descr=r["desc"], mvt=r["mvt"],
                    batch=r["batch"], qty=r["qty"], val=r["val"], wbs=r["wbs"], typ=r["typ"],
                    cat=r["cat"], cmt=r["cmt"], st=r["st"], grp=r["grp"], miss=r["miss"],
                    resp=r["resp"], dept=r["dept"]))
                n += 1
            for d in r["docs"]:                          # add document links that are not there yet
                if (r["id"], d["f"], d["dl"]) not in links:
                    c.execute(insert(db.row_docs).values(
                        row_id=r["id"], dk=d["f"], pg=d["pg"], label=d["dl"],
                        mime=d["mime"], src=d["src"], cp=d.get("cp")))
                    nd += 1
        log(f"Added {n} new lines and {nd} new document links; existing lines were not changed")

    mime_of = {d["f"]: d["mime"] for r in lines for d in r["docs"]}
    for name in sorted(need):                      # one transaction per file
        with eng.begin() as c:
            if c.execute(select(db.documents.c.dk).where(db.documents.c.dk == name)).first():
                continue
            data = files[name]()
            c.execute(insert(db.documents).values(
                dk=name, mime=mime_of[name], size=len(data), data=data))
    log("Done.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    load(sys.argv[1], db.make_engine())
