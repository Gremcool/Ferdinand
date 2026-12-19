import base64
import datetime as dt
import html
import json
import os
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from PIL import Image

import db
import files

HERE = Path(__file__).parent
st.set_page_config(page_title="OAG Batch one – RMS", page_icon=Image.open(HERE / "assets" / "rms_mark.png"),
                   layout="wide")

APPS = {
    "A1": "Appendix 1 - Inventory",
    "A2": "Appendix 2 - Other operating expenses",
    "A3": "Appendix 3 - Sales revenue",
}
LBL = db.GRP_LABEL
TZ = ZoneInfo("Africa/Kigali")
REFRESH = "30s"
esc = html.escape
LOGO = base64.b64encode((HERE / "assets" / "rms_logo.png").read_bytes()).decode()

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Lexend:wght@300;400;500;600&display=swap');
:root{--blue:#0072D0;--deep:#0B4F96;--ink:#1B2733;--mut:#5E6E80;--gold:#C99A2E;--gold-bg:#E5F0FB;--gold-ink:#0B4F96;--amber:#C99A2E;--amber-ink:#7A5400;
--tint:#E5F0FB;--bg:#EEF3F8;--ok:#177A4F;--ok-bg:#DDF1E6}
html,body,.stApp,.stApp button,.stApp input,.stApp textarea,.stApp [data-baseweb]{font-family:'Lexend','Segoe UI',system-ui,sans-serif!important}
[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
[data-testid="stHeader"]{background:transparent;height:0}
.block-container{padding:1rem 2rem 2rem;max-width:1440px}
[data-testid="stVerticalBlock"]{gap:.55rem}
[data-testid="stMarkdownContainer"]{margin-bottom:0!important}
h1,h2,h3,h4{letter-spacing:-.01em}
h5{font-size:.95rem!important;font-weight:600!important;margin:0!important;padding:0!important}

/* header */
.top{display:flex;align-items:center;gap:16px;background:#fff;border-radius:20px;padding:10px 20px}
.top img{height:44px;display:block}
.top .tt{display:flex;flex-direction:column;margin-right:auto;line-height:1.25}
.top .tt b{font-size:1.05rem;font-weight:600}
.top .tt span{font-size:.8rem;color:var(--mut)}
.top .lv{display:flex;align-items:center;gap:7px;font-size:.8rem;color:var(--mut)}
.top .lv i{width:8px;height:8px;border-radius:50%;background:#2DB36F;animation:beat 2.4s ease-in-out infinite}
@keyframes beat{50%{opacity:.35}}

/* tab bar */
[data-testid="stButtonGroup"]{background:#DCEAF8;border-radius:999px;padding:4px;width:fit-content}
[data-testid="stButtonGroup"] button{border:0!important;background:transparent!important;border-radius:999px!important;color:#3F5B78!important;padding:.3rem 1.05rem!important;font-weight:500!important;min-height:0!important}
[data-testid="stButtonGroup"] button[aria-checked="true"],[data-testid="stButtonGroup"] button[kind$="Active"]{background:var(--blue)!important;color:#fff!important;font-weight:600!important}

/* hero + tiles */
.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
.tile{padding:12px 18px;border-radius:18px;background:#fff}
.tile b{display:block;font-size:1.4rem;font-weight:600;line-height:1.15;font-variant-numeric:tabular-nums}
.tile span{font-size:.76rem;color:var(--mut)}
.tile:nth-child(1){background:#DDEBF9}.tile:nth-child(1) b{color:#0B4F96}
.tile:nth-child(2){background:#DCF0E6}.tile:nth-child(2) b{color:#157049}
.tile:nth-child(3){background:#E7E4F5}.tile:nth-child(3) b{color:#4B3FA0}
.tile:nth-child(4){background:#D8EEF1}.tile:nth-child(4) b{color:#0E6574}
.tile:nth-child(5){background:#E4E9EF}.tile:nth-child(5) b{color:#3E5367}
.tile span{color:#53657A}
.apg .row b{display:flex;justify-content:space-between;gap:10px;font-weight:500;font-size:.84rem;margin-bottom:5px}
.apg .row b span:last-child{color:var(--mut)}
.apg .row+.row{margin-top:11px}
.apg .trk{height:7px;border-radius:99px;background:#E7EDF4;display:flex;overflow:hidden}
.apg .trk i{display:block;height:100%;background:var(--blue)}
.apg .trk i.up{background:#8FC0EC}
.upd{font-size:.74rem;color:var(--mut);text-align:right}

/* panels */
.st-key-appg,.st-key-sheets,.st-key-ranks{background:#fff;border-radius:22px;padding:16px 20px 18px}
.st-key-sheets [data-testid="stVerticalBlock"],.st-key-ranks [data-testid="stVerticalBlock"]{gap:.4rem}
.st-key-appg{margin-bottom:0}
.rh{display:flex;flex-direction:column;margin:8px 0 2px}
.rh:first-child{margin-top:0}
.rh b{font-size:.95rem;font-weight:600}.rh span{font-size:.76rem;color:var(--mut)}
.sheet{position:relative;background:#F4F8FC;padding:9px 40px 10px 14px;border-radius:5px 0 5px 5px;clip-path:polygon(0 0,calc(100% - 18px) 0,100% 18px,100% 100%,0 100%)}
.sheet::after{content:"";position:absolute;top:0;right:0;width:18px;height:18px;background:#DCEAF8;border-radius:0 0 0 6px}
.sheet .r1{display:flex;justify-content:space-between;gap:12px}
.sheet .r1 b{font-weight:600;font-size:.88rem}.sheet .r1 em{font-style:normal;font-weight:600;font-size:.9rem;font-variant-numeric:tabular-nums}
.sheet .need{font-size:.8rem;color:var(--mut);margin-top:1px}
.sheet .who{margin-top:5px;display:flex;gap:8px;align-items:center;font-size:.75rem;color:var(--mut)}
.tag{background:var(--tint);color:var(--deep);font-weight:600;padding:1px 9px;border-radius:99px;font-size:.73rem}
.rk .t{display:flex;justify-content:space-between;gap:10px}
.rk .t b{font-weight:500;font-size:.84rem}.rk .t em{font-style:normal;font-weight:600;font-size:.84rem;font-variant-numeric:tabular-nums}
.rk .s{font-size:.72rem;color:var(--mut);margin:0 0 3px}
.rk .bar{height:6px;border-radius:99px;background:#E7EDF4}
.rk .bar i{display:block;height:100%;border-radius:99px;background:var(--blue);opacity:.85}

/* controls */
.stApp button[kind="secondary"],.stApp button[kind="secondaryFormSubmit"]{background:var(--tint);color:var(--deep);border:0;border-radius:99px;padding:.2rem .9rem;min-height:0;font-weight:600;font-size:.8rem}
.stApp button[kind="primary"],.stApp button[kind="primaryFormSubmit"]{background:var(--blue);color:#fff;border:0;border-radius:99px;font-weight:600}
.stApp [data-testid="stWidgetLabel"] p{font-size:.8rem;font-weight:500;color:var(--mut)}
[data-testid="stFileUploaderDropzone"]{background:#fff;border-radius:18px}
[data-testid="stForm"]{background:#fff;border-radius:20px;border:0;padding:16px 18px}
[data-testid="stForm"] [data-baseweb="input"],[data-testid="stForm"] [data-baseweb="base-input"],[data-testid="stForm"] [data-baseweb="textarea"],[data-testid="stForm"] [data-baseweb="select"]>div,[data-testid="stForm"] textarea,[data-testid="stForm"] input{background:#EEF3F8!important}
iframe{border:0;border-radius:20px}
a.abtn{display:inline-block;font-size:.76rem;font-weight:600;padding:3px 12px;border-radius:99px;background:var(--blue);color:#fff!important;text-decoration:none}

/* update view */
.facts{background:#fff;border-radius:20px;padding:14px 18px;display:grid;grid-template-columns:auto 1fr;gap:6px 16px;font-size:.84rem}
.facts dt{color:var(--mut)}.facts dd{margin:0;font-weight:500}
.chip{display:inline-flex;align-items:center;gap:6px;font-weight:600;font-size:.82rem}
.chip::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor}
.chip.ok{color:var(--ok)}.chip.part{color:var(--blue)}.chip.open{color:var(--amber-ink)}
.chip.open::before{background:var(--amber)}
.chip.up{color:var(--blue)}
.dline{background:#fff;border-radius:14px;padding:8px 14px;font-size:.84rem}
.dline small{color:var(--mut);display:block;font-size:.74rem}

/* help + history */
.note{background:#fff;border-radius:18px;padding:12px 18px;margin-bottom:8px;max-width:980px;font-size:.86rem}
.note b.h{display:block;font-size:.92rem;margin-bottom:3px}.note ol{margin:5px 0 0 18px;padding:0}
.hl{background:rgba(255,235,0,.55);padding:0 3px}
table.h{border-collapse:separate;border-spacing:0 4px;width:100%;font-size:.8rem}
table.h th{text-align:left;color:var(--mut);font-weight:600;padding:4px 10px}
table.h td{background:#fff;padding:8px 10px;vertical-align:top}
table.h th,table.h td{border:0!important}
table.h thead tr{background:transparent!important}
table.h tbody tr{background:transparent!important}
[data-testid="stExpander"] details{border:0!important;background:#fff;border-radius:16px}
table.h td:first-child{border-radius:12px 0 0 12px}table.h td:last-child{border-radius:0 12px 12px 0}
@media (max-width:900px){.tiles{grid-template-columns:1fr 1fr}.block-container{padding:.6rem .8rem}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(f"""
<div class="top"><img src="data:image/png;base64,{LOGO}" alt="Rwanda Medical Supply">
<div class="tt"><b>Batch one queries</b><span>OAG audit FY2025/26, Appendices 1, 2 and 3 (all other lines were cleared by the auditors)</span></div>
<div class="lv"><i></i>Live</div></div>
""", unsafe_allow_html=True)
_warn = db.persistence_warning()
if _warn:
    st.error(_warn)


@st.cache_resource
def get_engine():
    return db.make_engine()


eng = get_engine()

ss = st.session_state
ss.setdefault("ver", 0)       # bumped after every write: resets form defaults
ss.setdefault("upl_ver", 0)   # bumped after an upload: clears the file picker
ss.setdefault("selver", 0)    # bumped to force the line picker to a given line
ss.setdefault("sel_id", None)
ss.setdefault("view", "Dashboard")
ss.setdefault("navver", 0)
ss.setdefault("preset", {})


def touch():
    ss.ver += 1


# ---------------- helpers ----------------
def fmt(v):
    if v is None or (isinstance(v, float) and pd.isna(v)) or v == "":
        return ""
    return f"{'-' if v < 0 else ''}{abs(v):,.0f}"


def md(s):
    s = str(s if s is not None else "")
    for ch in "\\`*_~|$[]<>":
        s = s.replace(ch, "\\" + ch)
    return s


def when(ts):
    if ts is None or pd.isna(ts):
        return ""
    return ts.replace(tzinfo=dt.timezone.utc).astimezone(TZ).strftime("%d/%m/%Y %H:%M")


def plant_label(r):
    return f"{r['plant']} {r['pname'] or ''}".strip() if r["plant"] else "(no plant)"


def line_label(r):
    return f"{APPS[r['app']].split(' - ')[0]}, {r['sec'] + ', ' if r['sec'] else ''}line {r['sn']}"


def join_names(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def frame(data, upc=None):
    df = pd.DataFrame(data)
    df["plant_lbl"] = df.apply(plant_label, axis=1)
    df["abs_amt"] = df["amt"].abs().fillna(0)
    df["todo"] = df["grp"].isin(["open", "part"])
    if upc is not None:
        df["uploads"] = df["id"].map(upc).fillna(0).astype(int)
    return df


def need_name():
    me = ss.get("me", "").strip()
    if not me:
        st.error("Type your name and position first. It is recorded in History.")
    return me


# ---------------- dialogs ----------------
@st.dialog("Remove document")
def remove_dialog(upload_id, name, me):
    st.write(f"Remove **{name}** from this line? The file is deleted; History keeps who removed it and when.")
    reason = st.text_input("Reason for removing (optional)")
    a, b = st.columns(2)
    if a.button("Remove", type="primary", width="stretch"):
        row_of = db.upload_row(eng, upload_id)
        db.remove_upload(eng, upload_id, me, reason.strip())
        db.after_remove(eng, row_of, me)
        files.delete_upload(upload_id, name)
        touch()
        st.rerun()
    if b.button("Cancel", width="stretch"):
        st.rerun()


# ---------------- first-time setup ----------------
if not db.load_rows(eng):
    st.subheader("First-time setup")
    st.write("The database is empty. Upload the package once "
             "(*OAG Batch one dashboard FINAL.zip*, the zip containing the dashboard HTML and the "
             "*Supporting_documents* folder). It loads the 140 lines and all documents; this takes a minute or two.")
    src = st.file_uploader("Package (.zip)", type=["zip"])
    if src and st.button("Load data", type="primary"):
        import tempfile

        import seed
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
            tmp.write(src.getbuffer())
        try:
            with st.spinner("Loading lines and documents…"):
                seed.load(tmp.name, eng, log=lambda m: None)
        except Exception as e:
            st.error(f"Could not read that file: {e}")
        else:
            st.rerun()
        finally:
            os.unlink(tmp.name)
    st.stop()


@st.cache_resource
def ensure_static():
    """Mirror documents from the database to ./static (needed after each Railway redeploy)."""
    files.sync(eng)
    return True


with st.spinner("Preparing documents…"):
    ensure_static()

# ---------------- navigation ----------------
VIEWS = ["Dashboard", "Lines and documents", "Update a line", "How to read the documents", "History"]


def _nav():
    chosen = ss.get(f"nav_{ss.navver}")
    if chosen:
        ss.view = chosen
        ss.preset = {}
    else:                      # clicking the active tab again would deselect it: restore it
        ss.navver += 1


st.segmented_control("View", VIEWS, default=ss.view, key=f"nav_{ss.navver}", on_change=_nav,
                     label_visibility="collapsed", width="content")
view = ss.view


def go(view_name, **state):
    ss.update(state)
    ss.view = view_name
    ss.navver += 1
    st.rerun()


# ---------------- Dashboard ----------------
def _drill(kind, key):
    p = {"fs": "todo"}
    if key != "(not set)":
        p[{"P": "fp", "D": "fd", "M": "q"}[kind]] = key
    go("Lines and documents", preset=p)


def _rank_block(kind, title, sub, df, keyfunc, label):
    t = df[df["todo"]]
    st.markdown(f'<div class="rh"><b>{title}</b><span>{sub}</span></div>', unsafe_allow_html=True)
    if t.empty:
        st.caption("Nothing left to support.")
        return
    g = (t.assign(_k=t.apply(keyfunc, axis=1).replace("", "(not set)"))
         .groupby("_k").agg(n=("id", "count"), v=("abs_amt", "sum"))
         .sort_values("v", ascending=False).reset_index().head(6))
    mx = float(g["v"].max()) or 1.0
    for i, r in g.iterrows():
        a, b = st.columns([8, 1.7], vertical_alignment="center")
        a.markdown(
            f'<div class="rk"><div class="t"><b>{esc(r["_k"])}</b><em>{fmt(r["v"])}</em></div>'
            f'<div class="s">{r["n"]} {"line" if r["n"] == 1 else "lines"}</div>'
            f'<div class="bar"><i style="width:{max(3, r["v"] / mx * 100):.0f}%"></i></div></div>',
            unsafe_allow_html=True)
        if b.button("See lines", key=f"sl_{kind}_{i}"):
            _drill(kind, r["_k"])


@st.fragment(run_every=REFRESH)
def dashboard():
    data = db.load_rows(eng)
    upc = db.upload_counts(eng)
    df = frame(data, upc)
    todo = df[df["todo"]].sort_values("abs_amt", ascending=False)
    n_all, n_ok = len(df), int((df["grp"] == "ok").sum())
    n_part, n_open = int((df["grp"] == "part").sum()), int((df["grp"] == "open").sum())
    n_up = int((df["grp"] == "up").sum())
    value_todo = todo["abs_amt"].sum()

    st.markdown(f"""<div class="tiles">
<div class="tile"><b>{n_all}</b><span>Lines in Appendices 1 to 3</span></div>
<div class="tile"><b>{n_ok}</b><span>Supported, {100 * n_ok / n_all:.0f}% of lines</span></div>
<div class="tile"><b>{n_open + n_part}</b><span>Still to support</span></div>
<div class="tile"><b>{fmt(value_todo)}</b><span>FRW still to support</span></div>
<div class="tile"><b>{n_up}</b><span>Documents uploaded, to review</span></div></div>
<div class="upd">Updated {dt.datetime.now(TZ):%H:%M:%S}, refreshes every {REFRESH}</div>""", unsafe_allow_html=True)

    left, right = st.columns([5, 6], gap="medium")
    with left:
        with st.container(key="appg"):
            def _apg(a):
                tot = max(1, int((df["app"] == a).sum()))
                ok = int(((df["app"] == a) & (df["grp"] == "ok")).sum())
                up = int(((df["app"] == a) & (df["grp"] == "up")).sum())
                txt = f"{ok} of {tot} supported" + (f", {up} uploaded" if up else "")
                return (f'<div class="row"><b><span>{esc(APPS[a])}</span><span>{txt}</span></b><div class="trk">'
                        f'<i style="width:{100 * ok / tot:.1f}%"></i><i class="up" style="width:{100 * up / tot:.1f}%"></i></div></div>')
            rows = "".join(_apg(a) for a in APPS)
            st.markdown(f'<div class="rh"><b>Progress by appendix</b><span>Dark: supported. Light: documents uploaded, waiting for review.</span></div>'
                        f'<div class="apg">{rows}</div>', unsafe_allow_html=True)
        with st.container(key="sheets"):
            st.markdown('<div class="rh"><b>Lines still to support</b><span>Open a line to update it or attach its document.</span></div>',
                        unsafe_allow_html=True)
            if todo.empty:
                st.caption("Nothing left to support.")
            for _, r in todo.head(8).iterrows():
                a, b = st.columns([7, 1.7], vertical_alignment="center")
                dept = f'<span class="tag">{esc(r["dept"])}</span>' if r["dept"] else ""
                a.markdown(
                    f'<div class="sheet"><div class="r1"><b>{esc(line_label(r))}</b><em>{fmt(r["amt"])}</em></div>'
                    f'<div class="need">{esc(r["miss"] or r["st"] or "")}</div>'
                    f'<div class="who">{dept}{esc(r["plant_lbl"])}</div></div>', unsafe_allow_html=True)
                if b.button("Open line", key=f"ol_{r['id']}"):
                    go("Update a line", sel_id=r["id"], selver=ss.selver + 1)
            if len(todo) > 8:
                if st.button(f"See all {len(todo)} lines", key="seeall"):
                    go("Lines and documents", preset={"fs": "todo"})
    with right:
        with st.container(key="ranks"):
            _rank_block("P", "Plants", "Ranked by value still to support.", df, lambda r: r["plant_lbl"], "Plant")
            _rank_block("D", "Departments", "Who must provide the missing documents.", df,
                        lambda r: r["dept"] or "", "Department")
            _rank_block("M", "Missing documents", "What is still needed.", df, lambda r: r["miss"] or "",
                        "Missing document")


# ---------------- Lines and documents (original table, restyled) ----------------
def lines_payload():
    data = db.load_rows(eng)
    rdocs, ups = db.load_all_row_docs(eng), db.load_all_uploads(eng)
    out = []
    for r in data:
        docs = [{"f": files.doc_rel(d["dk"]), "name": d["dk"], "pg": d["pg"] or 1, "dl": d["label"],
                 "mime": d["mime"], "src": d["src"], "cp": d["cp"]} for d in rdocs.get(r["id"], [])]
        for u in ups.get(r["id"], []):
            docs.append({"f": files.up_rel(u["id"], u["name"]), "name": u["name"], "pg": 1,
                         "dl": f"{u['name']} (added in the app by {u['uploaded_by'] or '?'}, {when(u['uploaded_at'])})",
                         "mime": u["mime"], "src": "app", "cp": None})
        out.append({
            "id": r["id"], "app": r["app"], "sec": r["sec"], "sn": r["sn"], "doc": r["doc"], "ref": r["ref"],
            "date": r["doc_date"], "amt": r["amt"], "plant": r["plant"], "pname": r["pname"], "mat": r["mat"],
            "desc": r["descr"], "mvt": r["mvt"], "batch": r["batch"], "qty": r["qty"], "val": r["val"],
            "wbs": r["wbs"], "typ": r["typ"], "cat": r["cat"], "cmt": r["cmt"], "st": r["st"], "grp": r["grp"],
            "miss": r["miss"], "resp": r["resp"], "dept": r["dept"], "docs": docs})
    return out


def js_json(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028")


def lines_view():
    st.markdown("<style>.block-container{max-width:100%!important}</style>", unsafe_allow_html=True)
    tpl = (HERE / "lines_view.html").read_text(encoding="utf-8")
    page = tpl.replace("__ROWS__", js_json(lines_payload())).replace("__PRESET__", js_json(ss.preset or {}))
    st.iframe(page, height=780)


# ---------------- Update a line ----------------
def update_view():
    data = db.load_rows(eng)
    upc = db.upload_counts(eng)
    df = frame(data, upc)
    by_id = {x["id"]: x for x in data}

    c1, c2, c3 = st.columns([3, 6, 2], vertical_alignment="bottom")
    c1.text_input("Your name and position", key="me", placeholder="Needed to save, upload or remove",
                  max_chars=200)
    only = c3.checkbox("Only lines still to support", value=False)
    pool = df[df["todo"]] if only else df
    if pool.empty:
        st.success("Nothing left to support.")
        return

    def lab(i):
        x = by_id[i]
        return f"{line_label(x)}, {x['doc']}, {plant_label(x)}, {LBL[x['grp']]}"

    ids = pool["id"].tolist()
    idx = ids.index(ss.sel_id) if ss.get("sel_id") in ids else 0
    rid = c2.selectbox("Line (type to search)", ids, index=idx, format_func=lab,
                       key=f"sel_line_{only}_{ss.selver}")
    ss.sel_id = rid
    r = df[df["id"] == rid].iloc[0].to_dict()

    st.markdown(f'<h4 style="margin:.4rem 0 0">{esc(line_label(r))}, document {esc(r["doc"])}</h4>'
                f'<span class="chip {r["grp"]}">{LBL[r["grp"]]}</span> &nbsp; <span style="color:var(--mut);font-size:.85rem">'
                f'{esc(plant_label(r))}</span>', unsafe_allow_html=True)
    left, right = st.columns([2, 3], gap="medium")

    with left:
        st.markdown("##### Auditors' list")
        facts = [
            ("Document", r["doc"]), ("Posting date", r["doc_date"]), ("Reference", r["ref"]),
            ("Material", f"{r['mat']} {r['descr']}".strip()), ("Movement type", r["mvt"]),
            ("Batch", r["batch"]), ("Quantity", fmt(r["qty"])),
            ("Value FRW (inventory level)", fmt(r["val"])), ("Amount in list (FRW)", fmt(r["amt"])),
            ("WBS", r["wbs"]), ("Transaction type", r["typ"]), ("Category", r["cat"]),
        ]
        st.markdown('<dl class="facts">' + "".join(
            f"<dt>{esc(k)}</dt><dd>{esc(str(v))}</dd>" for k, v in facts if v not in (None, "")) + "</dl>",
            unsafe_allow_html=True)
        if r["updated_by"]:
            st.caption(f"Last edited by {r['updated_by']} on {when(r['updated_at'])}")

    with right:
        st.markdown("##### Update status")
        k = f"{r['id']}_{ss.ver}"
        with st.form(f"edit_{k}"):
            grp = st.radio("Status", list(LBL), format_func=LBL.get, horizontal=True,
                           index=list(LBL).index(r["grp"]))
            stn = st.text_input("Status note", value=r["st"] or "")
            miss = st.text_area("Missing document", value=r["miss"] or "", height=68)
            a, b = st.columns(2)
            resp = a.text_input("Responsible", value=r["resp"] or "")
            depts = sorted({d for d in df["dept"] if d} | ({r["dept"]} if r["dept"] else set()))
            dept = b.selectbox("Department", [""] + depts, index=([""] + depts).index(r["dept"] or ""),
                               format_func=lambda x: x or "(none)", accept_new_options=True)
            cmt = st.text_area("Comment", value=r["cmt"] or "", height=90)
            saved = st.form_submit_button("Save changes", type="primary")
        if saved and (me := need_name()):
            changed = db.update_row(eng, r["id"], {
                "grp": grp, "st": stn.strip(), "miss": miss.strip(),
                "resp": resp.strip(), "dept": (dept or "").strip()[:120], "cmt": cmt.strip()}, me)
            if changed:
                touch()
                st.toast("Changes saved")
                st.rerun()
            st.info("Nothing was changed.")

    st.markdown("##### Supporting documents")
    rdocs = db.load_row_docs(eng, r["id"])
    if not rdocs:
        st.caption("No document yet.")
    for d in rdocs:
        a, b = st.columns([8, 1], vertical_alignment="center")
        isimg = (d["mime"] or "").startswith("image/")
        meta = f"{d['dk']}, " + ("picture" if isimg else f"page {d['pg']}") + \
               (f", compiled PDF page {d['cp']}" if d["cp"] else "")
        a.markdown(f'<div class="dline">{esc(d["label"])}<small>{esc(meta)}</small></div>', unsafe_allow_html=True)
        url = "/app/static/" + quote(files.doc_rel(d["dk"])) + ("" if isimg else f"#page={d['pg'] or 1}")
        b.markdown(f'<a class="abtn" href="{url}" target="_blank" rel="noopener">Open</a>', unsafe_allow_html=True)

    st.markdown("##### Documents added in this app")
    for u in db.load_uploads(eng, r["id"]):
        a, b, c2_ = st.columns([8, 1, 1], vertical_alignment="center")
        if u["removed"]:
            a.caption(f"~~{u['name']}~~ removed by {u['removed_by'] or '?'} on {when(u['removed_at'])}"
                      f"{' (' + u['reason'] + ')' if u['reason'] else ''}")
            continue
        a.markdown(f'<div class="dline">{esc(u["name"])}<small>{when(u["uploaded_at"])}, {esc(u["uploaded_by"] or "")}</small></div>',
                   unsafe_allow_html=True)
        url = "/app/static/" + quote(files.up_rel(u["id"], u["name"]))
        b.markdown(f'<a class="abtn" href="{url}" target="_blank" rel="noopener">Open</a>', unsafe_allow_html=True)
        if c2_.button("Remove", key=f"rm_{u['id']}"):
            if me := need_name():
                remove_dialog(u["id"], u["name"], me)

    up = st.file_uploader("Upload a document (PDF or picture of the signed document)",
                          type=["pdf", "jpg", "jpeg", "png"], accept_multiple_files=True,
                          key=f"upl_{r['id']}_{ss.upl_ver}")
    if st.button("Attach to this line", disabled=not up, type="primary"):
        if me := need_name():
            guess = {"pdf": "application/pdf", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}
            blobs = {f.name: f.getvalue() for f in up}
            ids_ = db.add_uploads(eng, r["id"], [
                (f.name, f.type or guess.get(f.name.rsplit(".", 1)[-1].lower(), "application/octet-stream"),
                 blobs[f.name]) for f in up], me)
            for uid, name in ids_:
                files.write_upload(uid, name, blobs[name])
            db.mark_uploaded(eng, r["id"], me)
            ss.upl_ver += 1
            touch()
            st.toast(f"{len(up)} document(s) attached")
            st.rerun()


# ---------------- How to read ----------------
def help_view():
    st.markdown("""
<div class="note"><b class="h">1. The Dashboard</b>The tiles and lists count the lines in Appendices 1, 2 and 3 straight from the
database and refresh every 30 seconds. <i>Still to support</i> = lines not yet marked supported; the value is the absolute
amount in the auditors' list. <b>Open line</b> takes you to a line to update it; <b>See lines</b> shows the lines of a plant, department or missing document.</div>
<div class="note"><b class="h">2. Find a line</b>Go to <b>Lines and documents</b>. Type a material number, a description word, a SAP or FI
document number or a plant in the search box, or use the filters (appendix, status, plant, department). Every column also has
its own filter box: type text to keep matching lines, <b>!text</b> to exclude, or <b>&gt;100000</b>, <b>&lt;0</b> for amounts.</div>
<div class="note"><b class="h">3. Open the supporting document of a line</b>The last column lists the documents that support the
line, each with the page to look at.
<ol><li><b>Open</b> opens the document in a new browser tab directly at the page that supports the line. This is the most reliable way.</li>
<li><b>View here</b> shows it inside the page. Come back with <b>&larr; Back to the list</b>, the <b>Esc</b> key or the browser's Back button.</li>
<li><b>Print</b> opens the print window; choose a printer or <i>Save as PDF</i>.</li></ol></div>
<div class="note"><b class="h">4. Read the highlights</b>In each document the line that supports the audit query is marked in
<span class="hl">yellow</span> (material, batch, quantity and value of that line). Nothing else in the documents was changed: memos,
delivery notes and invoices are the signed copies as received. SAP screenshots (MB51) are attached exactly as taken, without
highlights: they show the posting and the opposite posting that nets it off.</div>
<div class="note"><b class="h">5. Signs and amounts</b>Quantities and values are shown at inventory level: <b>+</b> stock in,
<b>&minus;</b> stock out. <i>Amount in list</i> is the amount as it appears in the auditors' query. WBS is shown as recorded in SAP.</div>
<div class="note"><b class="h">6. Update a line or add a document</b>Open <b>Update a line</b>, type your name and position, choose the
line, then change its status, note, missing document, responsible person or department and click <b>Save changes</b>, and/or
upload a document and click <b>Attach to this line</b>. Documents added this way appear in <b>Lines and documents</b> immediately. When you attach a document to a line that is still to support, its status changes to <b>Documents uploaded</b> and the missing-document text is cleared; the Inventory Monitoring Unit then reviews it and marks the line <b>Supported</b>.
To remove a document you attached by mistake, click <b>Remove</b> next to it. Every change is recorded in <b>History</b> with the
date, time and name. <b>History</b> also has <b>Data safety</b>: download a backup, or add lines and documents from a newer package without losing any edits.</div>
<div class="note"><b class="h">7. Compiled PDF</b>The page shown as <i>compiled PDF page</i> under a document refers to the file
<b>All supporting documents - Batch one (compiled).pdf</b> in the package: every document in one PDF with bookmarks per line.</div>
<div class="note"><b class="h">If a document does not open</b>Reload the page and try again. If it still fails, tell the Inventory
Monitoring Unit which line and document it is.</div>
""", unsafe_allow_html=True)


# ---------------- History ----------------
def history_view():
    data = db.load_rows(eng)
    hist = db.load_history(eng)
    if not hist:
        st.caption("No edits, uploads or removals yet.")
    else:
        by_id = {x["id"]: x for x in data}
        rows = "".join(
            f"<tr><td>{esc(when(h['ts']))}</td><td>{esc(h['action'])}</td>"
            f"<td>{esc(line_label(by_id[h['row_id']]) if h['row_id'] in by_id else '')}</td>"
            f"<td>{esc(h['who'] or '')}</td><td>{esc(h['detail'] or '').replace(chr(10), '<br>')}</td></tr>" for h in hist)
        st.markdown(f'<table class="h"><thead><tr><th>When</th><th>Action</th><th>Line</th><th>By</th><th>Detail</th></tr></thead>'
                    f'<tbody>{rows}</tbody></table>', unsafe_allow_html=True)
    data_safety()


def data_safety():
    import tempfile

    import seed
    st.markdown("##### Data safety")
    st.caption(f"All edits, uploads and documents are stored in {db.database_path()}. Updating the app code on GitHub "
               "and redeploying does not change them, as long as the Railway Volume is attached.")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown("**Back up**")
        st.caption("A full copy of the data (lines, documents, uploads, History). Keep it somewhere safe.")
        if st.button("Prepare backup", key="bk_prep"):
            with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
                name = tmp.name
            try:
                with st.spinner("Preparing backup…"):
                    db.backup_to(name)
                    ss.backup_bytes = Path(name).read_bytes()
                    ss.backup_name = f"oag-backup-{dt.datetime.now(TZ):%Y%m%d-%H%M}.db"
            finally:
                os.unlink(name)
        if ss.get("backup_bytes"):
            st.download_button(f"Download {ss.backup_name} ({len(ss.backup_bytes) / 1e6:.0f} MB)", ss.backup_bytes,
                               file_name=ss.backup_name, mime="application/octet-stream", type="primary")
    with c2:
        st.markdown("**Add from a newer package**")
        st.caption("Adds new lines and documents from a package zip. Lines that already exist are never changed, "
                   "so no edits or uploads are lost.")
        pk = st.file_uploader("Package (.zip)", type=["zip"], key="merge_zip")
        if pk and st.button("Add new lines and documents", key="merge_go"):
            msgs = []
            with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
                tmp.write(pk.getbuffer())
            try:
                with st.spinner("Adding…"):
                    seed.load(tmp.name, eng, log=msgs.append)
                ensure_static.clear()
                touch()
                st.success(msgs[-2] if len(msgs) > 1 else "Done.")
            except Exception as e:
                st.error(f"Could not read that file: {e}")
            finally:
                os.unlink(tmp.name)
    with st.expander("Restore from a backup"):
        st.warning("This replaces ALL current data with the backup. Download a backup first if unsure.")
        bk = st.file_uploader("Backup file (.db)", type=["db"], key="restore_db")
        ok = st.checkbox("I understand this replaces the current data", key="restore_ok")
        if bk and ok and st.button("Restore this backup", key="restore_go", type="primary"):
            with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
                tmp.write(bk.getbuffer())
            try:
                db.restore_from(tmp.name)
                ensure_static.clear()
                touch()
                st.success("Backup restored.")
            except Exception as e:
                st.error(str(e))
            finally:
                os.unlink(tmp.name)


{"Dashboard": dashboard, "Lines and documents": lines_view, "Update a line": update_view,
 "How to read the documents": help_view, "History": history_view}[view]()
