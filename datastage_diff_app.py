import streamlit as st
import xml.etree.ElementTree as ET
import html as html_lib
import re
import io
from collections import OrderedDict, defaultdict
from difflib import unified_diff

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG & STYLING
# ═══════════════════════════════════════════════════════════════════════════════
st.set_page_config(page_title="DataStage Job Diff", page_icon="⚡", layout="wide")

st.markdown("""
<style>
    /* ── Global ─────────────────────────────────────────────── */
    .stApp { background-color: #f3eff9; }
    .block-container { padding-top: 1rem; }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #4a0e4e, #2d0a30) !important;
    }
    section[data-testid="stSidebar"] * { color: #e8d5f5 !important; }
    section[data-testid="stSidebar"] .stSelectbox label,
    section[data-testid="stSidebar"] .stRadio label { color: #c9a0dc !important; }

    /* ── Header ─────────────────────────────────────────────── */
    .ds-header {
        background: linear-gradient(135deg, #5b1263, #7b2d8e);
        padding: 18px 28px; border-radius: 12px;
        margin-bottom: 1rem; box-shadow: 0 4px 20px rgba(90,18,99,.18);
    }
    .ds-title  { font-size: 26px; font-weight: 800; color: #ffffff; }
    .ds-sub    { font-size: 10px; color: #d8b4e8; letter-spacing: 1.5px; margin-top: 2px; }

    /* ── Cards ───────────────────────────────────────────────── */
    .card {
        background: #ffffff; border-radius: 12px;
        box-shadow: 0 2px 12px rgba(0,0,0,.06);
        padding: 18px 22px; margin: 8px 0;
        border-top: 3px solid #7b2d8e;
    }
    .detail-card {
        background: #ffffff; border: 1px solid #e8e0f0;
        border-radius: 10px; padding: 14px 18px; margin: 8px 0;
        box-shadow: 0 1px 6px rgba(0,0,0,.04);
        border-left: 4px solid #7b2d8e;
    }

    /* ── Badges ──────────────────────────────────────────────── */
    .badge-row { display: flex; gap: 12px; flex-wrap: wrap; margin: 10px 0; }
    .badge {
        padding: 10px 20px; border-radius: 10px; text-align: center;
        font-family: 'Segoe UI', monospace; border: 1px solid;
        background: #ffffff; box-shadow: 0 2px 8px rgba(0,0,0,.05);
    }
    .badge-val { font-size: 28px; font-weight: 800; }
    .badge-lbl { font-size: 9px; letter-spacing: 1.5px; opacity: .7; color: #555; }

    /* ── Pills ───────────────────────────────────────────────── */
    .pill {
        display: inline-block; padding: 4px 12px; border-radius: 20px;
        font-size: 11px; font-weight: 600; margin: 2px 4px;
        white-space: nowrap; font-family: 'Segoe UI', sans-serif;
    }
    .pill-chg  { background: #fff8e1; color: #b8860b; border: 1px solid #f0d080; }
    .pill-add  { background: #e8f5e9; color: #2e7d32; border: 1px solid #a5d6a7; }
    .pill-rem  { background: #fce4ec; color: #c62828; border: 1px solid #ef9a9a; }
    .pill-name { background: #ede7f6; color: #5b1263; border: 1px solid #ce93d8; }

    /* ── Summary Table ───────────────────────────────────────── */
    .summ-tbl {
        width: 100%; border-collapse: collapse;
        font-family: 'Segoe UI', sans-serif; font-size: 12px;
        margin: 8px 0; background: #ffffff;
        border-radius: 10px; overflow: hidden;
        box-shadow: 0 2px 10px rgba(0,0,0,.05);
    }
    .summ-tbl th {
        background: #5b1263; color: #ffffff;
        padding: 12px 16px; text-align: left;
        font-size: 10px; letter-spacing: 1.5px;
        font-weight: 700;
    }
    .summ-tbl td {
        padding: 12px 16px; border-bottom: 1px solid #f0e8f5;
        vertical-align: top; color: #333;
    }
    .summ-tbl tr:hover td { background: #faf5ff; }

    /* ── Attribute / Diff Tables ─────────────────────────────── */
    .attr-table {
        width: 100%; border-collapse: collapse;
        font-size: 11px; font-family: 'Consolas', monospace;
        background: #ffffff; border-radius: 8px; overflow: hidden;
        box-shadow: 0 1px 6px rgba(0,0,0,.04);
    }
    .attr-table th {
        color: #7b2d8e; padding: 8px 12px; text-align: left;
        font-size: 10px; letter-spacing: 1px;
        border-bottom: 2px solid #e8e0f0; background: #faf5ff;
    }
    .attr-table td {
        padding: 6px 12px; border-top: 1px solid #f0e8f5; color: #444;
    }

    /* ── Line Diff ───────────────────────────────────────────── */
    .line-add {
        background: #e8f5e9; color: #1b5e20;
        font-family: Consolas, monospace; font-size: 11px;
        padding: 2px 8px; white-space: pre-wrap;
    }
    .line-rem {
        background: #fce4ec; color: #b71c1c;
        font-family: Consolas, monospace; font-size: 11px;
        padding: 2px 8px; white-space: pre-wrap;
    }
    .line-ctx {
        background: transparent; color: #888;
        font-family: Consolas, monospace; font-size: 11px;
        padding: 2px 8px; white-space: pre-wrap;
    }

    /* ── Tabs ────────────────────────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        background: #ffffff; border-radius: 10px;
        padding: 4px; box-shadow: 0 1px 6px rgba(0,0,0,.04);
        gap: 2px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px; font-family: 'Segoe UI', sans-serif;
        font-weight: 600; font-size: 12px; color: #666;
        padding: 8px 16px;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        background: #5b1263 !important; color: #ffffff !important;
        border-radius: 8px;
    }
    .stTabs [data-baseweb="tab-highlight"] { display: none; }
    .stTabs [data-baseweb="tab-border"] { display: none; }

    /* ── Expanders ───────────────────────────────────────────── */
    .streamlit-expanderHeader {
        background: #ffffff !important; border-radius: 8px !important;
        font-family: 'Segoe UI', monospace !important;
        font-size: 13px !important; font-weight: 600 !important;
        color: #333 !important;
        box-shadow: 0 1px 4px rgba(0,0,0,.04) !important;
    }
    .streamlit-expanderContent {
        background: #ffffff !important; border-radius: 0 0 8px 8px !important;
        border: 1px solid #e8e0f0 !important; border-top: none !important;
    }

    /* ── File Uploader ───────────────────────────────────────── */
    [data-testid="stFileUploader"] {
        background: #ffffff; border-radius: 10px;
        padding: 12px; box-shadow: 0 1px 8px rgba(0,0,0,.04);
        border: 2px dashed #d0c0e0;
    }
    [data-testid="stFileUploader"]:hover { border-color: #7b2d8e; }
    [data-testid="stFileUploader"] label p {
        color: #666 !important; font-family: 'Segoe UI', sans-serif !important;
    }

    /* ── Buttons ──────────────────────────────────────────────── */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #5b1263, #7b2d8e) !important;
        color: white !important; border: none !important;
        border-radius: 8px !important; font-weight: 700 !important;
        letter-spacing: 1px !important; padding: 8px 24px !important;
        box-shadow: 0 3px 12px rgba(90,18,99,.25) !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #7b2d8e, #9c4dcc) !important;
        box-shadow: 0 4px 18px rgba(90,18,99,.35) !important;
    }
    .stButton > button {
        border-radius: 8px !important; font-weight: 600 !important;
        font-family: 'Segoe UI', sans-serif !important;
    }

    /* ── Metrics ──────────────────────────────────────────────── */
    [data-testid="stMetric"] {
        background: #ffffff; border-radius: 10px; padding: 14px 18px;
        box-shadow: 0 2px 8px rgba(0,0,0,.05);
        border-left: 4px solid #7b2d8e;
    }
    [data-testid="stMetricLabel"] { color: #888 !important; font-size: 11px !important; }
    [data-testid="stMetricValue"] { color: #333 !important; font-weight: 700 !important; }
    [data-testid="stMetricDelta"] { color: #7b2d8e !important; }

    /* ── Code blocks ──────────────────────────────────────────── */
    .stCodeBlock { border-radius: 8px !important; }
    pre { background: #faf5ff !important; }

    /* ── Info / Success / Error ────────────────────────────────── */
    .stAlert { border-radius: 8px !important; }

    /* ── Divider ──────────────────────────────────────────────── */
    hr { border-color: #e0d5eb !important; }

    /* ── Hide defaults ────────────────────────────────────────── */
    #MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════════════════════════
CAT_ICONS = {
    "Source": "🔵", "Target": "🔴", "Transformer": "⚙️",
    "Lookup": "🔍", "Join": "🔗", "Merge": "🔀", "Filter": "🔽",
    "Sort": "↕️", "Aggregator": "📊", "File Source": "📂",
    "File Target": "📁", "Annotation": "📝", "Link": "🔗",
    "Parameter": "🏷️", "Other": "◆",
}
CAT_COLORS = {
    "Source": "#1565c0", "Target": "#c62828", "Transformer": "#b8860b",
    "Lookup": "#6a1b9a", "Join": "#0277bd", "Merge": "#2e7d32",
    "Filter": "#546e7a", "Sort": "#546e7a", "Aggregator": "#6a1b9a",
    "File Source": "#546e7a", "File Target": "#546e7a",
    "Annotation":"#888","Link":"#6a1b9a","Parameter":"#79c0ff","Other":"#888",
}

# ═══════════════════════════════════════════════════════════════════════════════
# PARSING ENGINE
# ═══════════════════════════════════════════════════════════════════════════════
def parse_record(rec_el):
    data = {"id":rec_el.get("Identifier",""),"rec_type":rec_el.get("Type",""),
            "props":OrderedDict(),"collections":OrderedDict()}
    for p in rec_el.findall("Property"):
        data["props"][p.get("Name","")]=(p.text or "").strip()
    for coll in rec_el.findall("Collection"):
        cn=coll.get("Name",""); items=[]
        for sr in coll.findall("SubRecord"):
            d=OrderedDict()
            for p in sr.findall("Property"):
                d[p.get("Name","")]=(p.text or "").strip()
            items.append(d)
        data["collections"][cn]=items
    return data

def gcv(record,coll,prop,vk="Value"):
    for item in record.get("collections",{}).get(coll,[]):
        if item.get("Name")==prop: return item.get(vk,"")
    return ""

def extract_sql(record):
    raw=gcv(record,"Properties","XMLProperties")
    if not raw: return {}
    dec=html_lib.unescape(raw); blocks={}
    for tag in ["SelectStatement","InsertStatement","UpdateStatement",
                "DeleteStatement","BeforeSQLStatement","AfterSQLStatement"]:
        for m in re.finditer(rf"<{tag}[^>]*>\s*<!\[CDATA\[(.*?)\]\]>",dec,re.DOTALL):
            v=m.group(1).strip()
            if v:
                k=tag if tag not in blocks else f"{tag}_{len(blocks)}"
                blocks[k]=v
    return blocks

def extract_conn(record):
    raw=gcv(record,"Properties","XMLProperties")
    if not raw: return {}
    dec=html_lib.unescape(raw); info={}
    for tag in ["Server","Username","Version"]:
        m=re.search(rf"<{tag}[^>]*>\s*<!\[CDATA\[(.*?)\]\]>",dec,re.DOTALL)
        if m: info[tag]=m.group(1).strip()
    return info

def get_columns(record):
    cols=[]
    for item in record.get("collections",{}).get("Columns",[]):
        cols.append({"Name":item.get("Name",""),"SqlType":item.get("SqlType",""),
            "Precision":item.get("Precision",""),"Scale":item.get("Scale",""),
            "Nullable":item.get("Nullable",""),"Derivation":item.get("Derivation",""),
            "Description":item.get("Description","")})
    return cols

def classify_stage(record,stage_type_id=""):
    stype=(record.get("props",{}).get("StageType","") or stage_type_id).lower()
    rtype=record.get("rec_type","").lower()
    ctx=gcv(record,"Properties","Context").lower()
    has_in=bool(record.get("props",{}).get("InputPins",""))
    has_out=bool(record.get("props",{}).get("OutputPins",""))
    if "annotation" in rtype: return "Annotation"
    if "transformer" in rtype or "transformer" in stype: return "Transformer"
    if "lookup" in stype: return "Lookup"
    if "join" in stype: return "Join"
    if "funnel" in stype or "merge" in stype: return "Merge"
    if "filter" in stype: return "Filter"
    if "sort" in stype: return "Sort"
    if "aggregat" in stype: return "Aggregator"
    if any(k in stype for k in ["oracle","db2","odbc","teradata","netezza","sqlserver"]):
        if ctx=="source" or (has_out and not has_in): return "Source"
        if ctx=="target" or (has_in and not has_out): return "Target"
        return "Source"
    if any(k in stype for k in ["sequential","dataset","file"]):
        if has_in and not has_out: return "File Target"
        return "File Source"
    return "Other"

def parse_cv(cv_rec):
    p=cv_rec.get("props",{})
    def sp(v): return [x.strip() for x in v.split("|")] if v else []
    sids=sp(p.get("StageList",""));snames=sp(p.get("StageNames",""))
    stids=sp(p.get("StageTypeIDs",""));lnraw=sp(p.get("LinkNames",""))
    tidraw=sp(p.get("TargetStageIDs",""));ltraw=sp(p.get("LinkTypes",""))
    xp=sp(p.get("StageXPos",""));yp=sp(p.get("StageYPos",""))
    stages=[]
    for i,sid in enumerate(sids):
        stages.append({"id":sid,
            "name":snames[i] if i<len(snames) else "",
            "type_id":stids[i] if i<len(stids) else "",
            "x":int(xp[i]) if i<len(xp) and xp[i].lstrip("-").isdigit() else i*180,
            "y":int(yp[i]) if i<len(yp) and yp[i].lstrip("-").isdigit() else 100})
    links=[]
    for i in range(len(sids)):
        lns=(lnraw[i] if i<len(lnraw) else "").split(",")
        tds=(tidraw[i] if i<len(tidraw) else "").split(",")
        lts=(ltraw[i] if i<len(ltraw) else "").split(",")
        for j,ln in enumerate(lns):
            ln=ln.strip()
            raw_tid=tds[j].strip() if j<len(tds) else ""
            lt=lts[j].strip() if j<len(lts) else "1"
            if not ln or not raw_tid:
                continue
            # TargetStageIDs are INDICES into sids, not stage IDs themselves
            if raw_tid.isdigit() and int(raw_tid) < len(sids):
                actual_tid = sids[int(raw_tid)]
            else:
                # Fallback: maybe it IS an actual stage ID already
                actual_tid = raw_tid
            links.append({"name":ln,"from_id":sids[i],"to_id":actual_tid,"type":lt})
    return stages,links

def parse_job(xml_str):
    root=ET.fromstring(xml_str.strip())
    job={"name":"","date_modified":"",
         "header":dict(root.find("Header").attrib) if root.find("Header") is not None else {},
         "parameters":[],"metabag":[],"job_props":OrderedDict(),
         "stages":OrderedDict(),"links":OrderedDict(),"annotations":OrderedDict(),
         "cv_stages":[],"cv_links":[],"stage_categories":{}}
    jel=root.find("Job")
    if jel is not None:
        job["name"]=jel.get("Identifier","");job["date_modified"]=jel.get("DateModified","")
    for rel in root.iter("Record"):
        r=parse_record(rel);rtype=r["rec_type"];rid=r["id"]
        if rtype=="JobDefn":
            job["job_props"]=r["props"]
            job["parameters"]=r["collections"].get("Parameters",[])
            job["metabag"]=r["collections"].get("MetaBag",[])
        elif rtype=="ContainerView":
            job["cv_stages"],job["cv_links"]=parse_cv(r)
        elif rtype=="Annotation":
            r["_name"]=r["props"].get("Name",rid);job["annotations"][rid]=r
        elif rtype in ("CustomStage","TransformerStage"):
            nm=r["props"].get("Name",rid);r["_name"]=nm
            cvt=""
            for cs in job.get("cv_stages",[]):
                if cs["id"]==rid: cvt=cs.get("type_id",""); break
            r["_category"]=classify_stage(r,cvt)
            job["stages"][rid]=r;job["stage_categories"][rid]=r["_category"]
        elif rtype in ("CustomOutput","CustomInput","TrxOutput","TrxInput"):
            r["_name"]=r["props"].get("Name",rid)
            r["_columns"]=get_columns(r);job["links"][rid]=r
    return job

# ═══════════════════════════════════════════════════════════════════════════════
# COMPARISON ENGINE
# ═══════════════════════════════════════════════════════════════════════════════
def compare_params(p1,p2):
    d1={x.get("Name",""):x for x in p1};d2={x.get("Name",""):x for x in p2}
    return {"added":[d2[k] for k in d2 if k not in d1],
            "removed":[d1[k] for k in d1 if k not in d2],
            "changed":[{"name":k,"old":d1[k],"new":d2[k]} for k in d1 if k in d2 and d1[k]!=d2[k]]}

def compare_cols(c1,c2):
    d1={c["Name"]:c for c in c1};d2={c["Name"]:c for c in c2}
    return {"added":[d2[k] for k in d2 if k not in d1],
            "removed":[d1[k] for k in d1 if k not in d2],
            "changed":[{"name":k,"old":d1[k],"new":d2[k]} for k in d1 if k in d2 and d1[k]!=d2[k]]}

def compare_stages(j1,j2):
    n2i1={v["_name"]:k for k,v in j1["stages"].items() if v["_name"]}
    n2i2={v["_name"]:k for k,v in j2["stages"].items() if v["_name"]}
    results=[]
    for nm in sorted(set(list(n2i1)+list(n2i2))):
        s1=j1["stages"].get(n2i1.get(nm)) if nm in n2i1 else None
        s2=j2["stages"].get(n2i2.get(nm)) if nm in n2i2 else None
        cat=(s2 or s1 or {}).get("_category","Other")
        if not s1:
            results.append({"name":nm,"status":"added","category":cat,"details":[],"s1":None,"s2":s2,"sql1":{},"sql2":extract_sql(s2),"conn1":{},"conn2":extract_conn(s2)})
            continue
        if not s2:
            results.append({"name":nm,"status":"removed","category":cat,"details":[],"s1":s1,"s2":None,"sql1":extract_sql(s1),"sql2":{},"conn1":extract_conn(s1),"conn2":{}})
            continue
        diffs=[]
        c1=extract_conn(s1);c2=extract_conn(s2)
        for ck in set(list(c1)+list(c2)):
            if c1.get(ck,"")!=c2.get(ck,""): diffs.append(f"Connection.{ck}")
        sq1=extract_sql(s1);sq2=extract_sql(s2)
        for sk in set(list(sq1)+list(sq2)):
            if sq1.get(sk,"")!=sq2.get(sk,""): diffs.append(f"SQL.{sk}")
        skip={"NextID","NextRecordID"}
        for pk in set(list(s1["props"])+list(s2["props"])):
            if pk not in skip and s1["props"].get(pk,"")!=s2["props"].get(pk,""): diffs.append(f"Prop.{pk}")
        if s1.get("collections",{}).get("MetaBag",[])!=s2.get("collections",{}).get("MetaBag",[]):
            diffs.append("MetaBag/TrxCode")
        results.append({"name":nm,"status":"changed" if diffs else "same","category":cat,
            "details":diffs,"s1":s1,"s2":s2,"sql1":sq1,"sql2":sq2,"conn1":c1,"conn2":c2})
    return results

def compare_links(j1,j2):
    n1={v["_name"]:k for k,v in j1["links"].items() if v["_name"]}
    n2={v["_name"]:k for k,v in j2["links"].items() if v["_name"]}
    results=[]
    for nm in sorted(set(list(n1)+list(n2))):
        l1=j1["links"].get(n1.get(nm)) if nm in n1 else None
        l2=j2["links"].get(n2.get(nm)) if nm in n2 else None
        if not l1:
            results.append({"name":nm,"status":"added","col_diff":None,"prop_diffs":[],"l1":None,"l2":l2})
            continue
        if not l2:
            results.append({"name":nm,"status":"removed","col_diff":None,"prop_diffs":[],"l1":l1,"l2":None})
            continue
        cd=compare_cols(l1.get("_columns",[]),l2.get("_columns",[]))
        pd=[pk for pk in set(list(l1["props"])+list(l2["props"])) if l1["props"].get(pk,"")!=l2["props"].get(pk,"")]
        results.append({"name":nm,"status":"changed" if (cd["added"] or cd["removed"] or cd["changed"] or pd) else "same",
            "col_diff":cd,"prop_diffs":pd,"l1":l1,"l2":l2})
    return results

def compare_annotations(j1,j2):
    n1={v["_name"]:k for k,v in j1["annotations"].items()}
    n2={v["_name"]:k for k,v in j2["annotations"].items()}
    results=[]
    for nm in sorted(set(list(n1)+list(n2))):
        a1=j1["annotations"].get(n1.get(nm)) if nm in n1 else None
        a2=j2["annotations"].get(n2.get(nm)) if nm in n2 else None
        if not a1: results.append({"name":nm,"status":"added","old_text":"","new_text":a2["props"].get("AnnotationText","")});continue
        if not a2: results.append({"name":nm,"status":"removed","old_text":a1["props"].get("AnnotationText",""),"new_text":""});continue
        t1=a1["props"].get("AnnotationText","");t2=a2["props"].get("AnnotationText","")
        results.append({"name":nm,"status":"changed" if t1!=t2 else "same","old_text":t1,"new_text":t2})
    return results

def run_comparison(j1,j2):
    return {"job1_name":j1["name"],"job2_name":j2["name"],
            "job1_date":j1["date_modified"],"job2_date":j2["date_modified"],
            "params":compare_params(j1["parameters"],j2["parameters"]),
            "stages":compare_stages(j1,j2),"links":compare_links(j1,j2),
            "annotations":compare_annotations(j1,j2),"j1":j1,"j2":j2}

# ═══════════════════════════════════════════════════════════════════════════════
# SUMMARY BUILDERS
# ═══════════════════════════════════════════════════════════════════════════════
def build_summary(comp):
    cats=defaultdict(lambda:{"changed":0,"added":0,"removed":0,"same":0})
    for s in comp["stages"]: cats[s["category"]][s["status"]]+=1
    for lk in comp["links"]: cats["Link"][lk["status"]]+=1
    pd=comp["params"]
    cats["Parameter"]["changed"]+=len(pd["changed"])
    cats["Parameter"]["added"]+=len(pd["added"])
    cats["Parameter"]["removed"]+=len(pd["removed"])
    for a in comp["annotations"]: cats["Annotation"][a["status"]]+=1
    return dict(cats)

def build_details(comp):
    cats=defaultdict(lambda:{"changed":[],"added":[],"removed":[]})
    for s in comp["stages"]:
        if s["status"] in cats[s["category"]]: cats[s["category"]][s["status"]].append(s["name"])
    for lk in comp["links"]:
        if lk["status"] in cats["Link"]: cats["Link"][lk["status"]].append(lk["name"])
    for p in comp["params"]["changed"]: cats["Parameter"]["changed"].append(p["name"])
    for p in comp["params"]["added"]: cats["Parameter"]["added"].append(p.get("Name",""))
    for p in comp["params"]["removed"]: cats["Parameter"]["removed"].append(p.get("Name",""))
    for a in comp["annotations"]:
        if a["status"] in cats["Annotation"]: cats["Annotation"][a["status"]].append(a["name"])
    return dict(cats)


# ... build_details function ends above ...

def generate_excel(comp):
    """Generate a styled Excel workbook with Summary and Details sheets."""
    try:
        import xlsxwriter
    except ImportError:
        return None, "xlsxwriter"

    output = io.BytesIO()
    wb = xlsxwriter.Workbook(output, {"in_memory": True})

    # ── Formats ───────────────────────────────────────────────
    hdr_fmt = wb.add_format({
        "bold": True, "font_color": "#FFFFFF", "bg_color": "#5B1263",
        "border": 1, "border_color": "#5B1263",
        "font_name": "Segoe UI", "font_size": 11,
        "text_wrap": True, "valign": "vcenter", "align": "center",
    })
    title_fmt = wb.add_format({
        "bold": True, "font_size": 16, "font_color": "#5B1263",
        "font_name": "Segoe UI", "bottom": 2, "bottom_color": "#5B1263",
    })
    subtitle_fmt = wb.add_format({
        "bold": True, "font_size": 11, "font_color": "#7B2D8E",
        "font_name": "Segoe UI", "italic": True,
    })
    job_fmt = wb.add_format({
        "bold": True, "font_color": "#5B1263", "font_size": 11,
        "font_name": "Segoe UI", "border": 1, "border_color": "#E8E0F0",
        "valign": "vcenter", "text_wrap": True,
    })
    chg_fmt = wb.add_format({
        "font_color": "#B8860B", "bg_color": "#FFF8E1",
        "font_name": "Segoe UI", "font_size": 10,
        "border": 1, "border_color": "#E8E0F0",
        "text_wrap": True, "valign": "vcenter",
    })
    add_fmt = wb.add_format({
        "font_color": "#2E7D32", "bg_color": "#E8F5E9",
        "font_name": "Segoe UI", "font_size": 10,
        "border": 1, "border_color": "#E8E0F0",
        "text_wrap": True, "valign": "vcenter",
    })
    rem_fmt = wb.add_format({
        "font_color": "#C62828", "bg_color": "#FCE4EC",
        "font_name": "Segoe UI", "font_size": 10,
        "border": 1, "border_color": "#E8E0F0",
        "text_wrap": True, "valign": "vcenter",
    })
    cell_fmt = wb.add_format({
        "font_name": "Segoe UI", "font_size": 10,
        "border": 1, "border_color": "#E8E0F0",
        "text_wrap": True, "valign": "vcenter",
    })
    cat_fmt = wb.add_format({
        "bold": True, "font_color": "#5B1263",
        "font_name": "Segoe UI", "font_size": 10,
        "border": 1, "border_color": "#E8E0F0",
        "valign": "vcenter",
    })
    total_fmt = wb.add_format({
        "bold": True, "font_color": "#5B1263", "top": 2,
        "top_color": "#5B1263", "font_name": "Segoe UI", "font_size": 10,
        "border": 1, "border_color": "#E8E0F0",
    })
    sql_hdr_fmt = wb.add_format({
        "bold": True, "font_color": "#FFFFFF", "bg_color": "#7B2D8E",
        "font_name": "Consolas", "font_size": 10,
        "border": 1, "text_wrap": True,
    })
    sql_old_fmt = wb.add_format({
        "font_color": "#C62828", "bg_color": "#FFF5F5",
        "font_name": "Consolas", "font_size": 9,
        "border": 1, "border_color": "#E8E0F0",
        "text_wrap": True, "valign": "top",
    })
    sql_new_fmt = wb.add_format({
        "font_color": "#2E7D32", "bg_color": "#F5FFF5",
        "font_name": "Consolas", "font_size": 9,
        "border": 1, "border_color": "#E8E0F0",
        "text_wrap": True, "valign": "top",
    })
    meta_fmt = wb.add_format({
        "font_color": "#888888", "font_name": "Segoe UI",
        "font_size": 9, "italic": True, "align": "right",
    })

    summ = build_summary(comp)
    dets = build_details(comp)

    # ═══════════════════════════════════════════════════════════
    # SHEET 1: SUMMARY
    # ═══════════════════════════════════════════════════════════
    ws1 = wb.add_worksheet("Summary")
    ws1.hide_gridlines(2)
    ws1.set_tab_color("#5B1263")
    ws1.set_column("A:A", 28)
    ws1.set_column("B:B", 20)
    ws1.set_column("C:C", 18)
    ws1.set_column("D:D", 18)
    ws1.set_column("E:E", 18)
    ws1.set_column("F:F", 18)

    row = 0
    ws1.merge_range(row, 0, row, 5, "DataStage Job Diff - Summary", title_fmt)
    row += 1
    ws1.write(row, 0, f"Version A: {comp['job1_name']}  ({comp['job1_date']})", subtitle_fmt)
    row += 1
    ws1.write(row, 0, f"Version B: {comp['job2_name']}  ({comp['job2_date']})", subtitle_fmt)
    row += 2

    headers = ["COMPONENT TYPE", "ICON", "CHANGED", "ADDED", "REMOVED", "UNCHANGED"]
    for c, h in enumerate(headers):
        ws1.write(row, c, h, hdr_fmt)
    row += 1

    for cat in sorted(summ.keys()):
        counts = summ[cat]
        icon = CAT_ICONS.get(cat, "")
        ws1.write(row, 0, cat, cat_fmt)
        ws1.write(row, 1, icon, cell_fmt)
        ws1.write(row, 2, counts["changed"], chg_fmt if counts["changed"] else cell_fmt)
        ws1.write(row, 3, counts["added"], add_fmt if counts["added"] else cell_fmt)
        ws1.write(row, 4, counts["removed"], rem_fmt if counts["removed"] else cell_fmt)
        ws1.write(row, 5, counts["same"], cell_fmt)
        row += 1

    tc = sum(v["changed"] for v in summ.values())
    ta = sum(v["added"] for v in summ.values())
    tr = sum(v["removed"] for v in summ.values())
    ts = sum(v["same"] for v in summ.values())
    ws1.write(row, 0, "TOTAL", total_fmt)
    ws1.write(row, 1, "", total_fmt)
    ws1.write(row, 2, tc, total_fmt)
    ws1.write(row, 3, ta, total_fmt)
    ws1.write(row, 4, tr, total_fmt)
    ws1.write(row, 5, ts, total_fmt)

    # ═══════════════════════════════════════════════════════════
    # SHEET 2: DETAILS
    # ═══════════════════════════════════════════════════════════
    ws2 = wb.add_worksheet("Details")
    ws2.hide_gridlines(2)
    ws2.set_tab_color("#7B2D8E")
    ws2.set_column("A:A", 22)
    ws2.set_column("B:B", 14)
    ws2.set_column("C:C", 50)
    ws2.set_column("D:D", 60)

    row = 0
    ws2.merge_range(row, 0, row, 3, "DataStage Job Diff - Detail Breakdown", title_fmt)
    row += 1
    ws2.write(row, 0, f"Version A: {comp['job1_name']}", subtitle_fmt)
    row += 1
    ws2.write(row, 0, f"Version B: {comp['job2_name']}", subtitle_fmt)
    row += 2

    for c, h in enumerate(["COMPONENT TYPE", "STATUS", "COMPONENT NAMES", "CHANGE DETAILS"]):
        ws2.write(row, c, h, hdr_fmt)
    row += 1

    for cat in sorted(dets.keys()):
        d = dets[cat]
        for status, names in [("Changed", d["changed"]), ("Added", d["added"]), ("Removed", d["removed"])]:
            if not names:
                continue
            fmt = {"Changed": chg_fmt, "Added": add_fmt, "Removed": rem_fmt}[status]
            ws2.write(row, 0, cat, cat_fmt)
            ws2.write(row, 1, status, fmt)
            ws2.write(row, 2, ", ".join(names), fmt)
            detail_text = ""
            if cat not in ("Parameter", "Annotation", "Link"):
                for s in comp["stages"]:
                    if s["name"] in names and s.get("details"):
                        detail_text += f'{s["name"]}: {", ".join(s["details"])}\n'
            ws2.write(row, 3, detail_text.strip(), cell_fmt)
            row += 1

    # ═══════════════════════════════════════════════════════════
    # SHEET 3: PARAMETERS
    # ═══════════════════════════════════════════════════════════
    ws3 = wb.add_worksheet("Parameters")
    ws3.hide_gridlines(2)
    ws3.set_tab_color("#B8860B")
    ws3.set_column("A:A", 12)
    ws3.set_column("B:B", 30)
    ws3.set_column("C:C", 30)
    ws3.set_column("D:D", 30)
    ws3.set_column("E:E", 30)

    row = 0
    ws3.merge_range(row, 0, row, 4, "Parameter Comparison", title_fmt)
    row += 2
    pd = comp["params"]

    if pd["added"]:
        ws3.write(row, 0, "ADDED PARAMETERS", subtitle_fmt)
        row += 1
        for c, h in enumerate(["STATUS", "NAME", "DEFAULT", "PROMPT", "TYPE"]):
            ws3.write(row, c, h, hdr_fmt)
        row += 1
        for p in pd["added"]:
            ws3.write(row, 0, "Added", add_fmt)
            ws3.write(row, 1, p.get("Name", ""), add_fmt)
            ws3.write(row, 2, p.get("Default", ""), add_fmt)
            ws3.write(row, 3, p.get("Prompt", ""), add_fmt)
            ws3.write(row, 4, p.get("ParamType", ""), add_fmt)
            row += 1
        row += 1

    if pd["removed"]:
        ws3.write(row, 0, "REMOVED PARAMETERS", subtitle_fmt)
        row += 1
        for c, h in enumerate(["STATUS", "NAME", "DEFAULT", "PROMPT", "TYPE"]):
            ws3.write(row, c, h, hdr_fmt)
        row += 1
        for p in pd["removed"]:
            ws3.write(row, 0, "Removed", rem_fmt)
            ws3.write(row, 1, p.get("Name", ""), rem_fmt)
            ws3.write(row, 2, p.get("Default", ""), rem_fmt)
            ws3.write(row, 3, p.get("Prompt", ""), rem_fmt)
            ws3.write(row, 4, p.get("ParamType", ""), rem_fmt)
            row += 1
        row += 1

    if pd["changed"]:
        ws3.write(row, 0, "CHANGED PARAMETERS", subtitle_fmt)
        row += 1
        for c, h in enumerate(["NAME", "FIELD", "OLD VALUE", "NEW VALUE"]):
            ws3.write(row, c, h, hdr_fmt)
        row += 1
        for m in pd["changed"]:
            for fk in sorted(set(list(m["old"]) + list(m["new"]))):
                ov = m["old"].get(fk, "")
                nv = m["new"].get(fk, "")
                if ov != nv:
                    ws3.write(row, 0, m["name"], cat_fmt)
                    ws3.write(row, 1, fk, cell_fmt)
                    ws3.write(row, 2, ov, sql_old_fmt)
                    ws3.write(row, 3, nv, sql_new_fmt)
                    row += 1

    # ═══════════════════════════════════════════════════════════
    # SHEET 4: SQL CHANGES
    # ═══════════════════════════════════════════════════════════
    ws4 = wb.add_worksheet("SQL Changes")
    ws4.hide_gridlines(2)
    ws4.set_tab_color("#C62828")
    ws4.set_column("A:A", 80)
    ws4.set_column("B:B", 80)

    row = 0
    ws4.merge_range(row, 0, row, 1, "SQL Statement Changes", title_fmt)
    row += 2

    any_sql = False
    for s in comp["stages"]:
        sq1 = s.get("sql1", {})
        sq2 = s.get("sql2", {})
        for sk in sorted(set(list(sq1) + list(sq2))):
            v1 = sq1.get(sk, "")
            v2 = sq2.get(sk, "")
            if v1 == v2:
                continue
            any_sql = True
            ws4.write(row, 0, f"Stage: {s['name']}  |  {sk}", subtitle_fmt)
            row += 1
            ws4.write(row, 0, "OLD SQL", sql_hdr_fmt)
            ws4.write(row, 1, "NEW SQL", sql_hdr_fmt)
            row += 1
            max_lines = max(v1.count("\n"), v2.count("\n"), 1)
            ws4.set_row(row, max(15 * max_lines, 80))
            ws4.write(row, 0, v1, sql_old_fmt)
            ws4.write(row, 1, v2, sql_new_fmt)
            row += 2

    if not any_sql:
        ws4.write(row, 0, "No SQL changes detected.", meta_fmt)

    # ═══════════════════════════════════════════════════════════
    # SHEET 5: COLUMN CHANGES
    # ═══════════════════════════════════════════════════════════
    ws5 = wb.add_worksheet("Column Changes")
    ws5.hide_gridlines(2)
    ws5.set_tab_color("#2E7D32")
    ws5.set_column("A:A", 25)
    ws5.set_column("B:B", 12)
    ws5.set_column("C:C", 28)
    ws5.set_column("D:D", 45)
    ws5.set_column("E:E", 14)
    ws5.set_column("F:F", 10)

    row = 0
    ws5.merge_range(row, 0, row, 5, "Column / Link Changes", title_fmt)
    row += 2
    any_col = False

    for lk in comp["links"]:
        if lk["status"] == "same":
            continue
        any_col = True
        cd = lk.get("col_diff")
        ws5.write(row, 0, f"Link: {lk['name']}", subtitle_fmt)
        row += 1

        for c, h in enumerate(["LINK", "STATUS", "COLUMN", "DESCRIPTION", "PRECISION", "SCALE"]):
            ws5.write(row, c, h, hdr_fmt)
        row += 1

        if cd and cd["added"]:
            for col in cd["added"]:
                ws5.write(row, 0, lk["name"], cell_fmt)
                ws5.write(row, 1, "Added", add_fmt)
                ws5.write(row, 2, col["Name"], add_fmt)
                ws5.write(row, 3, col.get("Description", ""), add_fmt)
                ws5.write(row, 4, col.get("Precision", ""), add_fmt)
                ws5.write(row, 5, col.get("Scale", ""), add_fmt)
                row += 1

        if cd and cd["removed"]:
            for col in cd["removed"]:
                ws5.write(row, 0, lk["name"], cell_fmt)
                ws5.write(row, 1, "Removed", rem_fmt)
                ws5.write(row, 2, col["Name"], rem_fmt)
                ws5.write(row, 3, col.get("Description", ""), rem_fmt)
                ws5.write(row, 4, col.get("Precision", ""), rem_fmt)
                ws5.write(row, 5, col.get("Scale", ""), rem_fmt)
                row += 1

        if cd and cd["changed"]:
            for mc in cd["changed"]:
                changes = []
                for fk in sorted(set(list(mc["old"]) + list(mc["new"]))):
                    if mc["old"].get(fk, "") != mc["new"].get(fk, ""):
                        changes.append(f'{fk}: "{mc["old"].get(fk,"")}" -> "{mc["new"].get(fk,"")}"')
                ws5.write(row, 0, lk["name"], cell_fmt)
                ws5.write(row, 1, "Modified", chg_fmt)
                ws5.write(row, 2, mc["name"], chg_fmt)
                ws5.write(row, 3, "; ".join(changes), chg_fmt)
                row += 1
        row += 1

    if not any_col:
        ws5.write(row, 0, "No column changes detected.", meta_fmt)

    wb.close()
    output.seek(0)
    return output, None

def generate_csv_report(comp):
    """Fallback: generate a simple CSV report that always works."""
    import csv

    output = io.StringIO()
    writer = csv.writer(output)

    # Summary sheet
    writer.writerow(["=== SUMMARY ==="])
    writer.writerow(["Job A", comp["job1_name"], comp["job1_date"]])
    writer.writerow(["Job B", comp["job2_name"], comp["job2_date"]])
    writer.writerow([])
    writer.writerow(["Component Type", "Changed", "Added", "Removed", "Unchanged"])
    summ = build_summary(comp)
    for cat in sorted(summ.keys()):
        c = summ[cat]
        writer.writerow([cat, c["changed"], c["added"], c["removed"], c["same"]])

    # Details sheet
    writer.writerow([])
    writer.writerow(["=== DETAILS ==="])
    writer.writerow(["Component Type", "Status", "Names", "Change Details"])
    dets = build_details(comp)
    for cat in sorted(dets.keys()):
        d = dets[cat]
        for status, names in [("Changed", d["changed"]), ("Added", d["added"]), ("Removed", d["removed"])]:
            if names:
                detail = ""
                if cat not in ("Parameter", "Annotation", "Link"):
                    for s in comp["stages"]:
                        if s["name"] in names and s.get("details"):
                            detail += f'{s["name"]}: {", ".join(s["details"])}; '
                writer.writerow([cat, status, ", ".join(names), detail.strip()])

    # Parameters
    writer.writerow([])
    writer.writerow(["=== PARAMETERS ==="])
    pd = comp["params"]
    if pd["added"]:
        writer.writerow(["Status", "Name", "Default", "Prompt"])
        for p in pd["added"]:
            writer.writerow(["Added", p.get("Name",""), p.get("Default",""), p.get("Prompt","")])
    if pd["removed"]:
        for p in pd["removed"]:
            writer.writerow(["Removed", p.get("Name",""), p.get("Default",""), p.get("Prompt","")])
    if pd["changed"]:
        writer.writerow(["Name", "Field", "Old Value", "New Value"])
        for m in pd["changed"]:
            for fk in sorted(set(list(m["old"]) + list(m["new"]))):
                ov = m["old"].get(fk, "")
                nv = m["new"].get(fk, "")
                if ov != nv:
                    writer.writerow([m["name"], fk, ov, nv])

    # SQL
    writer.writerow([])
    writer.writerow(["=== SQL CHANGES ==="])
    for s in comp["stages"]:
        sq1 = s.get("sql1", {})
        sq2 = s.get("sql2", {})
        for sk in sorted(set(list(sq1) + list(sq2))):
            if sq1.get(sk, "") != sq2.get(sk, ""):
                writer.writerow([f"Stage: {s['name']}", sk])
                writer.writerow(["OLD SQL", sq1.get(sk, "")])
                writer.writerow(["NEW SQL", sq2.get(sk, "")])
                writer.writerow([])

    # Columns
    writer.writerow([])
    writer.writerow(["=== COLUMN CHANGES ==="])
    writer.writerow(["Link", "Status", "Column", "Description", "Precision", "Scale"])
    for lk in comp["links"]:
        if lk["status"] == "same":
            continue
        cd = lk.get("col_diff")
        if cd:
            for col in cd.get("added", []):
                writer.writerow([lk["name"], "Added", col["Name"], col.get("Description",""), col.get("Precision",""), col.get("Scale","")])
            for col in cd.get("removed", []):
                writer.writerow([lk["name"], "Removed", col["Name"], col.get("Description",""), col.get("Precision",""), col.get("Scale","")])
            for mc in cd.get("changed", []):
                changes = "; ".join(f'{fk}: {mc["old"].get(fk,"")}->{mc["new"].get(fk,"")}' for fk in set(list(mc["old"])+list(mc["new"])) if mc["old"].get(fk,"")!=mc["new"].get(fk,""))
                writer.writerow([lk["name"], "Modified", mc["name"], changes, "", ""])

    return output.getvalue()

# ← render_flow_svg function continues after this ...
# ═══════════════════════════════════════════════════════════════════════════════
# FLOW VISUALISATION
# ═══════════════════════════════════════════════════════════════════════════════
def render_flow_svg(job,label,accent):
    cv_stages = job.get("cv_stages", [])
    cv_links = job.get("cv_links", [])
    real = [s for s in cv_stages if s["name"].strip() and not s["name"].startswith("\\")]
    if not real:
        return (f'<p style="color:#888;font-family:Segoe UI,sans-serif;'
                f'font-size:12px;">No stages for {label}</p>')
    cat_map = job.get("stage_categories", {})
    SW, SH, PAD = 140, 56, 30
    mnx = min(s["x"] for s in real)
    mny = min(s["y"] for s in real)
    pos = {s["id"]: (s["x"] - mnx + PAD, s["y"] - mny + PAD) for s in real}
    svg_w = max(p[0] for p in pos.values()) + SW + PAD * 2
    svg_h = max(p[1] for p in pos.values()) + SH + PAD * 2
    paths = ""
    for lk in cv_links:
        fid, tid = lk["from_id"], lk["to_id"]
        if fid not in pos or tid not in pos:
            continue
        x1 = pos[fid][0] + SW
        y1 = pos[fid][1] + SH // 2
        x2 = pos[tid][0]
        y2 = pos[tid][1] + SH // 2
        rej = lk.get("type") == "3"
        clr = "#c62828" if rej else "#bbb"
        ds = ' stroke-dasharray="5,3"' if rej else ""
        mx = (x1 + x2) / 2
        paths += (
            f'<path d="M{x1},{y1} C{mx},{y1} {mx},{y2} {x2},{y2}" '
            f'stroke="{clr}" stroke-width="1.5" fill="none"{ds}/>'
            f'<polygon points="{x2},{y2} {x2-6},{y2-4} {x2-6},{y2+4}" fill="{clr}"/>'
        )
        lnx = (x1 + x2) / 2
        lny = min(y1, y2) - 8
        paths += (
            f'<text x="{lnx}" y="{lny}" text-anchor="middle" '
            f'font-size="8" fill="#999" font-family="Segoe UI,sans-serif">{lk["name"]}</text>'
        )
    rects = ""
    for s in real:
        if s["id"] not in pos:
            continue
        x, y = pos[s["id"]]
        nm = s["name"]
        cat = cat_map.get(s["id"], "Other")
        icon = CAT_ICONS.get(cat, "◆")
        cc = CAT_COLORS.get(cat, accent)
        short = (nm[:14] + "…") if len(nm) > 15 else nm
        rects += (
            f'<rect x="{x}" y="{y}" width="{SW}" height="{SH}" rx="8" '
            f'fill="#faf5ff" stroke="{cc}" stroke-width="2"/>'
            f'<text x="{x + SW // 2}" y="{y + 18}" text-anchor="middle" font-size="14">'
            f'{icon}</text>'
            f'<text x="{x + SW // 2}" y="{y + 36}" text-anchor="middle" font-size="9" '
            f'fill="#333" font-family="Segoe UI,sans-serif" font-weight="600">{short}</text>'
            f'<text x="{x + SW // 2}" y="{y + 48}" text-anchor="middle" font-size="7" '
            f'fill="#999" font-family="Segoe UI,sans-serif">{cat}</text>'
        )
    return (
        f'<div style="font-family:Segoe UI,sans-serif;font-size:12px;color:{accent};'
        f'margin-bottom:6px;letter-spacing:1px;font-weight:700;">{label.upper()}</div>'
        f'<div style="overflow-x:auto;">'
        f'<svg width="{svg_w}" height="{svg_h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="background:#ffffff;border-radius:12px;border:1px solid #e8e0f0;'
        f'display:block;box-shadow:0 2px 10px rgba(0,0,0,.05);">'
        f'{paths}{rects}</svg></div>'
    )

# ═══════════════════════════════════════════════════════════════════════════════
# LINE DIFF UTILITY
# ═══════════════════════════════════════════════════════════════════════════════
def get_line_diff(a,b):
    result=[]
    for line in unified_diff(a.splitlines(keepends=True),b.splitlines(keepends=True),
                             fromfile="Version A",tofile="Version B",lineterm=""):
        if line.startswith(("+++","---","@@")): result.append({"t":"hdr","v":line})
        elif line.startswith("+"): result.append({"t":"add","v":line[1:]})
        elif line.startswith("-"): result.append({"t":"rem","v":line[1:]})
        else: result.append({"t":"ctx","v":line[1:] if line else ""})
    return result

def render_sql_diff_html(sql_old, sql_new):
    """Produce a rich HTML diff of two SQL strings with line-level
    and word-level highlighting."""

    old_lines = sql_old.splitlines()
    new_lines = sql_new.splitlines()
    diff = list(unified_diff(old_lines, new_lines, lineterm="", n=9999))

    if not diff:
        return ('<div style="background:#f0faf0;border:1px solid #a5d6a7;'
                'border-radius:8px;padding:12px;font-family:Consolas,monospace;'
                'font-size:12px;color:#2e7d32;">✓ SQL is identical</div>')

    line_no_old = 0
    line_no_new = 0
    rows = ""

    for raw in diff:
        if raw.startswith("---") or raw.startswith("+++"):
            continue

        if raw.startswith("@@"):
            # Parse hunk header for line numbers
            m = re.match(r"@@ -(\d+)", raw)
            if m:
                line_no_old = int(m.group(1)) - 1
                # Extract new line start too
                m2 = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", raw)
                if m2:
                    line_no_new = int(m2.group(1)) - 1
            rows += (
                f'<tr style="background:#f3eff9;">'
                f'<td colspan="4" style="color:#6a1b9a;font-size:10px;'
                f'padding:6px 12px;font-weight:700;letter-spacing:1px;">'
                f'{esc(raw)}</td></tr>'
            )
            continue

        if raw.startswith("-"):
            line_no_old += 1
            text = raw[1:]
            rows += (
                f'<tr style="background:#fce4ec;">'
                f'<td style="color:#c62828;padding:2px 8px;text-align:right;'
                f'user-select:none;min-width:36px;font-size:10px;'
                f'border-right:1px solid #ef9a9a;">{line_no_old}</td>'
                f'<td style="color:#999;padding:2px 8px;text-align:right;'
                f'user-select:none;min-width:36px;font-size:10px;'
                f'border-right:1px solid #ef9a9a;"></td>'
                f'<td style="color:#c62828;padding:2px 6px;font-weight:700;'
                f'width:16px;">−</td>'
                f'<td style="color:#c62828;padding:2px 8px;white-space:pre-wrap;">'
                f'{esc(text)}</td></tr>'
            )

        elif raw.startswith("+"):
            line_no_new += 1
            text = raw[1:]
            rows += (
                f'<tr style="background:#e8f5e9;">'
                f'<td style="color:#999;padding:2px 8px;text-align:right;'
                f'user-select:none;min-width:36px;font-size:10px;'
                f'border-right:1px solid #a5d6a7;"></td>'
                f'<td style="color:#2e7d32;padding:2px 8px;text-align:right;'
                f'user-select:none;min-width:36px;font-size:10px;'
                f'border-right:1px solid #a5d6a7;">{line_no_new}</td>'
                f'<td style="color:#2e7d32;padding:2px 6px;font-weight:700;'
                f'width:16px;">+</td>'
                f'<td style="color:#2e7d32;padding:2px 8px;white-space:pre-wrap;">'
                f'{esc(text)}</td></tr>'
            )

        else:
            line_no_old += 1
            line_no_new += 1
            text = raw[1:] if raw else ""
            rows += (
                f'<tr>'
                f'<td style="color:#aaa;padding:2px 8px;text-align:right;'
                f'user-select:none;min-width:36px;font-size:10px;'
                f'border-right:1px solid #e8e0f0;">{line_no_old}</td>'
                f'<td style="color:#aaa;padding:2px 8px;text-align:right;'
                f'user-select:none;min-width:36px;font-size:10px;'
                f'border-right:1px solid #e8e0f0;">{line_no_new}</td>'
                f'<td style="color:#ccc;padding:2px 6px;width:16px;"> </td>'
                f'<td style="color:#555;padding:2px 8px;white-space:pre-wrap;">'
                f'{esc(text)}</td></tr>'
            )

    # Count stats
    added = sum(1 for r in diff if r.startswith("+") and not r.startswith("+++"))
    removed = sum(1 for r in diff if r.startswith("-") and not r.startswith("---"))

    stats_html = (
        f'<div style="margin-bottom:8px;">'
        f'<span style="background:#e8f5e9;border:1px solid #a5d6a7;color:#2e7d32;'
        f'border-radius:20px;padding:3px 12px;font-size:11px;font-weight:600;'
        f'margin-right:6px;">+{added} lines</span>'
        f'<span style="background:#fce4ec;border:1px solid #ef9a9a;color:#c62828;'
        f'border-radius:20px;padding:3px 12px;font-size:11px;font-weight:600;">'
        f'−{removed} lines</span></div>'
    )

    table_html = (
        f'<div style="background:#ffffff;border:1px solid #e8e0f0;border-radius:10px;'
        f'overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.04);max-height:500px;'
        f'overflow-y:auto;">'
        f'<table style="width:100%;border-collapse:collapse;font-family:Consolas,monospace;'
        f'font-size:11px;">{rows}</table></div>'
    )

    return stats_html + table_html


def render_sql_word_diff_html(sql_old, sql_new):
    """Produce a side-by-side view with word-level highlighting."""
    import difflib

    old_lines = sql_old.splitlines()
    new_lines = sql_new.splitlines()

    sm = difflib.SequenceMatcher(None, old_lines, new_lines)
    left_rows = ""
    right_rows = ""
    ln_old = 0
    ln_new = 0

    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                ln_old += 1
                ln_new += 1
                t = esc(old_lines[i1 + k])
                left_rows += (
                    f'<tr><td style="color:#aaa;text-align:right;padding:1px 6px;'
                    f'user-select:none;font-size:10px;border-right:1px solid #e8e0f0;'
                    f'min-width:30px;">{ln_old}</td>'
                    f'<td style="color:#555;padding:1px 8px;white-space:pre-wrap;">{t}</td></tr>'
                )
                right_rows += (
                    f'<tr><td style="color:#aaa;text-align:right;padding:1px 6px;'
                    f'user-select:none;font-size:10px;border-right:1px solid #e8e0f0;'
                    f'min-width:30px;">{ln_new}</td>'
                    f'<td style="color:#555;padding:1px 8px;white-space:pre-wrap;">{t}</td></tr>'
                )

        elif op == "replace":
            max_len = max(i2 - i1, j2 - j1)
            for k in range(max_len):
                # Left (old)
                if i1 + k < i2:
                    ln_old += 1
                    old_text = old_lines[i1 + k]
                    # Word-level highlight if matching new line exists
                    if j1 + k < j2:
                        new_text = new_lines[j1 + k]
                        highlighted = _highlight_words(old_text, new_text, is_old=True)
                    else:
                        highlighted = f'<span style="background:#f8d7da;">{esc(old_text)}</span>'
                    left_rows += (
                        f'<tr style="background:#fce4ec;">'
                        f'<td style="color:#c62828;text-align:right;padding:1px 6px;'
                        f'user-select:none;font-size:10px;border-right:1px solid #ef9a9a;'
                        f'min-width:30px;">{ln_old}</td>'
                        f'<td style="padding:1px 8px;white-space:pre-wrap;">{highlighted}</td></tr>'
                    )
                else:
                    left_rows += (
                        f'<tr style="background:#f5f5f5;">'
                        f'<td style="border-right:1px solid #e8e0f0;min-width:30px;"></td>'
                        f'<td></td></tr>'
                    )
                # Right (new)
                if j1 + k < j2:
                    ln_new += 1
                    new_text = new_lines[j1 + k]
                    if i1 + k < i2:
                        old_text = old_lines[i1 + k]
                        highlighted = _highlight_words(old_text, new_text, is_old=False)
                    else:
                        highlighted = f'<span style="background:#c8e6c9;">{esc(new_text)}</span>'
                    right_rows += (
                        f'<tr style="background:#e8f5e9;">'
                        f'<td style="color:#2e7d32;text-align:right;padding:1px 6px;'
                        f'user-select:none;font-size:10px;border-right:1px solid #a5d6a7;'
                        f'min-width:30px;">{ln_new}</td>'
                        f'<td style="padding:1px 8px;white-space:pre-wrap;">{highlighted}</td></tr>'
                    )
                else:
                    right_rows += (
                        f'<tr style="background:#f5f5f5;">'
                        f'<td style="border-right:1px solid #e8e0f0;min-width:30px;"></td>'
                        f'<td></td></tr>'
                    )

        elif op == "delete":
            for k in range(i2 - i1):
                ln_old += 1
                t = esc(old_lines[i1 + k])
                left_rows += (
                    f'<tr style="background:#fce4ec;">'
                    f'<td style="color:#c62828;text-align:right;padding:1px 6px;'
                    f'user-select:none;font-size:10px;border-right:1px solid #ef9a9a;'
                    f'min-width:30px;">{ln_old}</td>'
                    f'<td style="color:#c62828;padding:1px 8px;white-space:pre-wrap;">'
                    f'<span style="background:#f8d7da;">{t}</span></td></tr>'
                )
                right_rows += (
                    f'<tr style="background:#f5f5f5;">'
                    f'<td style="border-right:1px solid #e8e0f0;min-width:30px;"></td>'
                    f'<td></td></tr>'
                )

        elif op == "insert":
            for k in range(j2 - j1):
                ln_new += 1
                t = esc(new_lines[j1 + k])
                left_rows += (
                    f'<tr style="background:#f5f5f5;">'
                    f'<td style="border-right:1px solid #e8e0f0;min-width:30px;"></td>'
                    f'<td></td></tr>'
                )
                right_rows += (
                    f'<tr style="background:#e8f5e9;">'
                    f'<td style="color:#2e7d32;text-align:right;padding:1px 6px;'
                    f'user-select:none;font-size:10px;border-right:1px solid #a5d6a7;'
                    f'min-width:30px;">{ln_new}</td>'
                    f'<td style="color:#2e7d32;padding:1px 8px;white-space:pre-wrap;">'
                    f'<span style="background:#c8e6c9;">{t}</span></td></tr>'
                )

    left_table = (
        f'<table style="width:100%;border-collapse:collapse;font-family:Consolas,monospace;'
        f'font-size:11px;">{left_rows}</table>'
    )
    right_table = (
        f'<table style="width:100%;border-collapse:collapse;font-family:Consolas,monospace;'
        f'font-size:11px;">{right_rows}</table>'
    )
    return left_table, right_table


def _highlight_words(old_text, new_text, is_old=True):
    """Highlight changed words within a line."""
    import difflib

    old_words = re.findall(r'\S+|\s+', old_text)
    new_words = re.findall(r'\S+|\s+', new_text)
    sm = difflib.SequenceMatcher(None, old_words, new_words)
    result = ""

    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            chunk = "".join(old_words[i1:i2] if is_old else new_words[j1:j2])
            color = "#c62828" if is_old else "#2e7d32"
            result += f'<span style="color:{color};">{esc(chunk)}</span>'
        elif op == "replace" or op == "delete" or op == "insert":
            if is_old and (op == "replace" or op == "delete"):
                chunk = "".join(old_words[i1:i2])
                result += (
                    f'<span style="background:#f8d7da;color:#b71c1c;'
                    f'font-weight:700;border-radius:3px;padding:0 2px;">'
                    f'{esc(chunk)}</span>'
                )
            elif not is_old and (op == "replace" or op == "insert"):
                chunk = "".join(new_words[j1:j2])
                result += (
                    f'<span style="background:#c8e6c9;color:#1b5e20;'
                    f'font-weight:700;border-radius:3px;padding:0 2px;">'
                    f'{esc(chunk)}</span>'
                )
            # For lines that have inserts on old side or deletes on new side, skip
    return result
# ═══════════════════════════════════════════════════════════════════════════════
# HTML HELPERS
# ═══════════════════════════════════════════════════════════════════════════════
def badge(label, val, color, bg, border):
    return (
        f'<div class="badge" style="border-color:{border};border-top:3px solid {color};">'
        f'<div class="badge-val" style="color:{color};">{val}</div>'
        f'<div class="badge-lbl">{label}</div></div>'
    )
def esc(txt):
    return txt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def pills_html(names, css_class):
    if not names:
        return '<span style="color:#484f58;font-family:monospace;font-size:11px;">—</span>'
    return " ".join(f'<span class="pill {css_class}">{esc(n)}</span>' for n in names)

def render_summary_table(comp):
    """Render the Summary table: JOB NAME | Changed Components | Added Components"""
    summ = build_summary(comp)
    chg_parts = []
    add_parts = []
    rem_parts = []
    for cat in sorted(summ.keys()):
        counts = summ[cat]
        icon = CAT_ICONS.get(cat, "◆")
        if counts["changed"] > 0:
            chg_parts.append(f'{icon} {cat} - {counts["changed"]} Changed')
        if counts["added"] > 0:
            add_parts.append(f'{icon} {cat} - {counts["added"]} Added')
        if counts["removed"] > 0:
            rem_parts.append(f'{icon} {cat} - {counts["removed"]} Removed')

    chg_pills = " ".join(f'<span class="pill pill-chg">{esc(p)}</span>' for p in chg_parts) if chg_parts else '<span style="color:#484f58;">—</span>'
    add_pills = " ".join(f'<span class="pill pill-add">{esc(p)}</span>' for p in add_parts) if add_parts else '<span style="color:#484f58;">—</span>'
    rem_pills = " ".join(f'<span class="pill pill-rem">{esc(p)}</span>' for p in rem_parts) if rem_parts else '<span style="color:#484f58;">—</span>'

    return (f'<table class="summ-tbl">'
            f'<tr><th>JOB NAME</th><th>⚡ CHANGED COMPONENTS</th><th>➕ ADDED COMPONENTS</th><th>➖ REMOVED COMPONENTS</th></tr>'
            f'<tr>'
            f'<td style="color:#f59e0b;font-weight:700;">{esc(comp["job2_name"])}</td>'
            f'<td>{chg_pills}</td>'
            f'<td>{add_pills}</td>'
            f'<td>{rem_pills}</td>'
            f'</tr></table>')

def render_detail_table(comp):
    """Render the Detail table: JOB NAME | Changed Components (names) | Added Components (names)"""
    dets = build_details(comp)
    chg_rows = []
    add_rows = []
    rem_rows = []
    for cat in sorted(dets.keys()):
        d = dets[cat]
        icon = CAT_ICONS.get(cat, "◆")
        cc = CAT_COLORS.get(cat, "#546e7a")
        if d["changed"]:
            names = ", ".join(d["changed"])
            chg_rows.append(f'<span style="color:{cc};font-weight:700;">{icon} {cat}</span>'
                            f' — {pills_html(d["changed"], "pill-name")}')
        if d["added"]:
            add_rows.append(f'<span style="color:{cc};font-weight:700;">{icon} {cat}</span>'
                            f' — {pills_html(d["added"], "pill-name")}')
        if d["removed"]:
            rem_rows.append(f'<span style="color:{cc};font-weight:700;">{icon} {cat}</span>'
                            f' — {pills_html(d["removed"], "pill-name")}')

    chg_html = "<br>".join(chg_rows) if chg_rows else '<span style="color:#484f58;">—</span>'
    add_html = "<br>".join(add_rows) if add_rows else '<span style="color:#484f58;">—</span>'
    rem_html = "<br>".join(rem_rows) if rem_rows else '<span style="color:#484f58;">—</span>'

    return (f'<table class="summ-tbl">'
            f'<tr><th>JOB NAME</th><th>⚡ CHANGED COMPONENTS</th><th>➕ ADDED COMPONENTS</th><th>➖ REMOVED COMPONENTS</th></tr>'
            f'<tr>'
            f'<td style="color:#f59e0b;font-weight:700;">{esc(comp["job2_name"])}</td>'
            f'<td>{chg_html}</td>'
            f'<td>{add_html}</td>'
            f'<td>{rem_html}</td>'
            f'</tr></table>')

def render_stage_detail(item):
    """Render a single stage diff inside an expander."""
    cat = item["category"]
    icon = CAT_ICONS.get(cat, "◆")
    cc = CAT_COLORS.get(cat, "#546e7a")

    # ── Connection changes ────────────────────────────────────────────
    conn1 = item.get("conn1", {})
    conn2 = item.get("conn2", {})
    conn_keys = sorted(set(list(conn1) + list(conn2)))
    conn_changed = [k for k in conn_keys if conn1.get(k, "") != conn2.get(k, "")]
    if conn_changed:
        st.markdown(
            '<div style="color:#6a1b9a;font-family:Segoe UI,sans-serif;font-size:12px;'
            'font-weight:700;margin:8px 0 4px 0;">🔌 CONNECTION CHANGES</div>',
            unsafe_allow_html=True,
        )
        rows = ""
        for ck in conn_keys:
            v1 = conn1.get(ck, "—")
            v2 = conn2.get(ck, "—")
            diff = v1 != v2
            mc = "#b8860b" if diff else "#888"
            c1c = "#c62828" if diff else "#888"
            c2c = "#2e7d32" if diff else "#888"
            rows += (
                f'<tr><td style="color:{mc}">{"~" if diff else "·"}</td>'
                f'<td style="color:{mc}">{esc(ck)}</td>'
                f'<td style="color:{c1c}">{esc(v1)}</td>'
                f'<td style="color:{c2c}">{esc(v2)}</td></tr>'
            )
        st.markdown(
            f'<table class="attr-table"><tr><th></th><th>PROPERTY</th>'
            f'<th>VERSION A</th><th>VERSION B</th></tr>{rows}</table>',
            unsafe_allow_html=True,
        )

    # ── SQL changes — with unified + side-by-side + raw tabs ─────────
    sql1 = item.get("sql1", {})
    sql2 = item.get("sql2", {})
    sql_keys = sorted(set(list(sql1) + list(sql2)))
    for sk in sql_keys:
        s1 = sql1.get(sk, "")
        s2 = sql2.get(sk, "")
        if s1 == s2:
            continue

        st.markdown(
            f'<div style="color:#b8860b;font-family:Segoe UI,sans-serif;font-size:12px;'
            f'font-weight:700;margin:10px 0 6px 0;">📝 SQL CHANGED — {esc(sk)}</div>',
            unsafe_allow_html=True,
        )

        tab_unified, tab_side, tab_old, tab_new = st.tabs(
            ["🔀 Unified Diff", "↔️ Side-by-Side", "📄 Old SQL", "📄 New SQL"]
        )

        with tab_unified:
            diff_html = render_sql_diff_html(s1, s2)
            st.markdown(diff_html, unsafe_allow_html=True)

        with tab_side:
            left_html, right_html = render_sql_word_diff_html(s1, s2)
            col_l, col_r = st.columns(2)
            with col_l:
                st.markdown(
                    '<div style="color:#c62828;font-family:Segoe UI,sans-serif;'
                    'font-size:10px;font-weight:700;letter-spacing:1px;'
                    'margin-bottom:4px;">⬅ OLD (REMOVED)</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div style="background:#fff;border:1px solid #ef9a9a;'
                    f'border-radius:8px;overflow:hidden;max-height:450px;'
                    f'overflow-y:auto;box-shadow:0 1px 4px rgba(0,0,0,.04);">'
                    f'{left_html}</div>',
                    unsafe_allow_html=True,
                )
            with col_r:
                st.markdown(
                    '<div style="color:#2e7d32;font-family:Segoe UI,sans-serif;'
                    'font-size:10px;font-weight:700;letter-spacing:1px;'
                    'margin-bottom:4px;">➡ NEW (ADDED)</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div style="background:#fff;border:1px solid #a5d6a7;'
                    f'border-radius:8px;overflow:hidden;max-height:450px;'
                    f'overflow-y:auto;box-shadow:0 1px 4px rgba(0,0,0,.04);">'
                    f'{right_html}</div>',
                    unsafe_allow_html=True,
                )

        with tab_old:
            st.code(s1 or "(empty)", language="sql")

        with tab_new:
            st.code(s2 or "(empty)", language="sql")

    # ── Property changes ──────────────────────────────────────────────
    prop_diffs = [d for d in item.get("details", []) if d.startswith("Prop.")]
    if prop_diffs:
        st.markdown(
            '<div style="color:#546e7a;font-family:Segoe UI,sans-serif;font-size:12px;'
            'font-weight:700;margin:8px 0 4px 0;">🏷️ PROPERTY CHANGES</div>',
            unsafe_allow_html=True,
        )
        s1 = item.get("s1") or {}
        s2 = item.get("s2") or {}
        rows = ""
        for pd in prop_diffs:
            pk = pd.replace("Prop.", "")
            v1 = s1.get("props", {}).get(pk, "—")
            v2 = s2.get("props", {}).get(pk, "—")
            rows += (
                f'<tr><td style="color:#b8860b">~</td>'
                f'<td style="color:#b8860b">{esc(pk)}</td>'
                f'<td style="color:#c62828">{esc(v1[:120])}</td>'
                f'<td style="color:#2e7d32">{esc(v2[:120])}</td></tr>'
            )
        st.markdown(
            f'<table class="attr-table"><tr><th></th><th>PROPERTY</th>'
            f'<th>VERSION A</th><th>VERSION B</th></tr>{rows}</table>',
            unsafe_allow_html=True,
        )

    # ── MetaBag / Transformer code ────────────────────────────────────
    if "MetaBag/TrxCode" in item.get("details", []):
        st.markdown(
            '<span class="pill pill-chg">⚙️ Transformer code / MetaBag changed</span>',
            unsafe_allow_html=True,
        )

def render_link_detail(item):
    """Render a single link diff inside an expander."""
    cd = item.get("col_diff")
    if cd:
        if cd["added"]:
            st.markdown('<div style="color:#2e7d32;font-family:monospace;font-size:11px;'
                        'font-weight:700;margin:6px 0;">➕ ADDED COLUMNS</div>',
                        unsafe_allow_html=True)
            rows = ""
            for c in cd["added"]:
                rows += (f'<tr><td style="color:#2e7d32">+</td>'
                         f'<td style="color:#2e7d32">{esc(c["Name"])}</td>'
                         f'<td>{esc(c.get("Description",""))}</td>'
                         f'<td>{c.get("Precision","")},{c.get("Scale","")}</td></tr>')
            st.markdown(f'<table class="attr-table"><tr><th></th><th>COLUMN</th>'
                        f'<th>DESCRIPTION</th><th>PREC,SCALE</th></tr>{rows}</table>',
                        unsafe_allow_html=True)

        if cd["removed"]:
            st.markdown('<div style="color:#c62828;font-family:monospace;font-size:11px;'
                        'font-weight:700;margin:6px 0;">➖ REMOVED COLUMNS</div>',
                        unsafe_allow_html=True)
            rows = ""
            for c in cd["removed"]:
                rows += (f'<tr><td style="color:#c62828">−</td>'
                         f'<td style="color:#c62828">{esc(c["Name"])}</td>'
                         f'<td>{esc(c.get("Description",""))}</td></tr>')
            st.markdown(f'<table class="attr-table"><tr><th></th><th>COLUMN</th>'
                        f'<th>DESCRIPTION</th></tr>{rows}</table>',
                        unsafe_allow_html=True)

        if cd["changed"]:
            st.markdown('<div style="color:#b8860b;font-family:monospace;font-size:11px;'
                        'font-weight:700;margin:6px 0;">✏️ MODIFIED COLUMNS</div>',
                        unsafe_allow_html=True)
            for mc in cd["changed"]:
                rows = ""
                old = mc["old"]
                new = mc["new"]
                for fk in sorted(set(list(old) + list(new))):
                    ov = old.get(fk, "—")
                    nv = new.get(fk, "—")
                    if ov != nv:
                        rows += (f'<tr><td style="color:#b8860b">~</td>'
                                 f'<td style="color:#b8860b">{esc(fk)}</td>'
                                 f'<td style="color:#c62828">{esc(str(ov)[:60])}</td>'
                                 f'<td style="color:#2e7d32">{esc(str(nv)[:60])}</td></tr>')
                if rows:
                    st.markdown(f'<div style="color:#79c0ff;font-size:11px;margin:4px 0;">'
                                f'Column: <b>{esc(mc["name"])}</b></div>'
                                f'<table class="attr-table"><tr><th></th><th>FIELD</th>'
                                f'<th>OLD</th><th>NEW</th></tr>{rows}</table>',
                                unsafe_allow_html=True)

    pd = item.get("prop_diffs", [])
    if pd:
        st.markdown('<div style="color:#546e7a;font-family:monospace;font-size:11px;'
                    'font-weight:700;margin:6px 0;">🏷️ LINK PROPERTY CHANGES</div>',
                    unsafe_allow_html=True)
        rows = ""
        for pk in pd:
            v1 = item["l1"]["props"].get(pk, "—") if item["l1"] else "—"
            v2 = item["l2"]["props"].get(pk, "—") if item["l2"] else "—"
            rows += (f'<tr><td style="color:#b8860b">~</td>'
                     f'<td style="color:#b8860b">{esc(pk)}</td>'
                     f'<td style="color:#c62828">{esc(v1[:60])}</td>'
                     f'<td style="color:#2e7d32">{esc(v2[:60])}</td></tr>')
        st.markdown(f'<table class="attr-table"><tr><th></th><th>PROPERTY</th>'
                    f'<th>OLD</th><th>NEW</th></tr>{rows}</table>',
                    unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════════════════════════════════
for k, d in [("compared", False), ("xml_a", ""), ("xml_b", "")]:
    if k not in st.session_state:
        st.session_state[k] = d

# ═══════════════════════════════════════════════════════════════════════════════
# HEADER
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    '<div class="ds-header">'
    '<div class="ds-title">⚡ DataStage Job Diff</div>'
    '<div class="ds-sub">UPLOAD TWO JOB EXPORT XMLs TO COMPARE</div>'
    '</div>',
    unsafe_allow_html=True,
)

# ═══════════════════════════════════════════════════════════════════════════════
# INPUT SCREEN
# ═══════════════════════════════════════════════════════════════════════════════
if not st.session_state.compared:
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            '<span style="color:#5b1263;font-family:Segoe UI,sans-serif;'
            'font-size:12px;font-weight:700;letter-spacing:1px;">'
            '📄 VERSION A — BASELINE</span>',
            unsafe_allow_html=True,
        )
        f1 = st.file_uploader("Upload Version A XML", type=["xml"], key="f1")
    with c2:
        st.markdown(
            '<span style="color:#b8860b;font-family:Segoe UI,sans-serif;'
            'font-size:12px;font-weight:700;letter-spacing:1px;">'
            '📄 VERSION B — MODIFIED</span>',
            unsafe_allow_html=True,
        )
        f2 = st.file_uploader("Upload Version B XML", type=["xml"], key="f2")

    xml_a = f1.read().decode("utf-8", errors="replace") if f1 else ""
    xml_b = f2.read().decode("utf-8", errors="replace") if f2 else ""

    err_a = err_b = None
    if xml_a:
        try:
            ET.fromstring(xml_a.strip())
        except ET.ParseError as e:
            err_a = str(e)
    if xml_b:
        try:
            ET.fromstring(xml_b.strip())
        except ET.ParseError as e:
            err_b = str(e)

    with c1:
        if err_a:
            st.error(f"⚠ Invalid XML: {err_a}")
        elif xml_a:
            st.success("✓ Valid XML")
    with c2:
        if err_b:
            st.error(f"⚠ Invalid XML: {err_b}")
        elif xml_b:
            st.success("✓ Valid XML")

    can = bool(xml_a and xml_b and not err_a and not err_b)
    _, bc, _ = st.columns([3, 2, 3])
    with bc:
        if st.button("⚡ COMPARE JOBS", disabled=not can, use_container_width=True, type="primary"):
            st.session_state.xml_a = xml_a
            st.session_state.xml_b = xml_b
            st.session_state.compared = True
            st.rerun()

    if not can:
        needed = []
        if not xml_a:
            needed.append("Version A")
        if not xml_b:
            needed.append("Version B")
        if err_a or err_b:
            needed.append("fix XML errors")
        hint = "Upload " + " & ".join(needed) if needed else ""
        if hint:
            st.markdown(f'<p style="color:#888;font-family:monospace;font-size:11px;'
                        f'text-align:center;margin-top:8px;">{hint}</p>',
                        unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# DIFF RESULTS SCREEN
# ═══════════════════════════════════════════════════════════════════════════════
else:
    xml_a = st.session_state.xml_a
    xml_b = st.session_state.xml_b

    try:
        j1 = parse_job(xml_a)
        j2 = parse_job(xml_b)
        comp = run_comparison(j1, j2)
    except Exception as e:
        st.error(f"⚠ Parse/compare error: {e}")
        if st.button("← Back"):
            st.session_state.compared = False
            st.rerun()
        st.stop()

    # ── Top metrics ───────────────────────────────────────────────────────
    total_chg = sum(1 for s in comp["stages"] if s["status"] == "changed")
    total_add = (sum(1 for s in comp["stages"] if s["status"] == "added")
                 + len(comp["params"]["added"])
                 + sum(1 for lk in comp["links"] if lk["status"] == "added"))
    total_rem = (sum(1 for s in comp["stages"] if s["status"] == "removed")
                 + len(comp["params"]["removed"])
                 + sum(1 for lk in comp["links"] if lk["status"] == "removed"))
    total_same = sum(1 for s in comp["stages"] if s["status"] == "same")

    bcol, btnc = st.columns([5, 1])
    with bcol:
        st.markdown(
            '<div class="badge-row">'
            + badge("CHANGED", total_chg, "#b8860b", "#fff8e1", "#f0d080")
            + badge("ADDED", total_add, "#2e7d32", "#e8f5e9", "#a5d6a7")
            + badge("REMOVED", total_rem, "#c62828", "#fce4ec", "#ef9a9a")
            + badge("UNCHANGED", total_same, "#546e7a", "#eceff1", "#b0bec5")
            + '</div>',
            unsafe_allow_html=True,
        )
    with btnc:
        if st.button("← Edit", use_container_width=True):
            st.session_state.compared = False
            st.rerun()

    mc1, mc2 = st.columns(2)
    mc1.metric("Version A", comp["job1_name"], comp["job1_date"])
    mc2.metric("Version B", comp["job2_name"], comp["job2_date"])

    st.divider()
    # ── Tabs (added 📥 EXPORT as first tab) ──────────────────────────────
    tab_summ, tab_det, tab_flow, tab_stages, tab_links, tab_annot, tab_lines, tab_raw, tab_export = st.tabs([        
        "📊 SUMMARY", "📋 DETAILS", "🔀 FLOW",
        "🔧 STAGES", "🔗 LINKS", "📝 ANNOTATIONS",
        "📄 LINE DIFF", "🗒️ RAW XML","📥 EXPORT"
    ])

    # ── TAB: EXPORT ──────────────────────────────────────────────────────
    with tab_export:
        st.subheader("📥 Download Comparison Reports")
        st.write(f"**Job A:** {comp['job1_name']}  →  **Job B:** {comp['job2_name']}")

        _safe = re.sub(r'[^\w]', '_', comp.get('job2_name', 'diff'))

        col_a, col_b, col_c = st.columns(3)

        with col_a:
            st.markdown("#### 📄 CSV")
            csv_text = generate_csv_report(comp)
            st.download_button(
                label="Download CSV",
                data=csv_text.encode("utf-8"),
                file_name=f"DS_Diff_{_safe}.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with col_b:
            st.markdown("#### 🔧 JSON")
            import json as _json
            _jobj = {
                "job_a": comp["job1_name"],
                "job_b": comp["job2_name"],
                "summary": {k: dict(v) for k, v in build_summary(comp).items()},
                "details": {k: dict(v) for k, v in build_details(comp).items()},
            }
            st.download_button(
                label="Download JSON",
                data=_json.dumps(_jobj, indent=2, default=str),
                file_name=f"DS_Diff_{_safe}.json",
                mime="application/json",
                use_container_width=True,
            )

        with col_c:
            st.markdown("#### 📥 Excel")
            _xl_data, _xl_err = generate_excel(comp)
            if _xl_data:
                st.download_button(
                    label="Download Excel",
                    data=_xl_data,
                    file_name=f"DS_Diff_{_safe}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.document",
                    use_container_width=True,
                )
            else:
                st.warning(f"Run `pip install {_xl_err}` for Excel export")


    # ── TAB: SUMMARY ─────────────────────────────────────────────────
    with tab_summ:

        
        st.markdown(
            '<div style="color:#5B1263;font-family:Segoe UI,sans-serif;font-size:13px;'
            'font-weight:700;letter-spacing:2px;margin-bottom:4px;">'
            '📊 SUMMARY — COMPONENT COUNTS</div>',
            unsafe_allow_html=True,
        )
        st.markdown(render_summary_table(comp), unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        st.markdown(
            '<div style="color:#5B1263;font-family:Segoe UI,sans-serif;font-size:13px;'
            'font-weight:700;letter-spacing:2px;margin-bottom:4px;">'
            '📋 DETAILS — COMPONENT NAMES</div>',
            unsafe_allow_html=True,
        )
        st.markdown(render_detail_table(comp), unsafe_allow_html=True)

        # Parameter details
        pd = comp["params"]
        if pd["added"] or pd["removed"] or pd["changed"]:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown(
                '<div style="color:#1565c0;font-family:Segoe UI,sans-serif;font-size:13px;'
                'font-weight:700;letter-spacing:2px;">🏷️ PARAMETER DETAILS</div>',
                unsafe_allow_html=True,
            )
            if pd["added"]:
                for p in pd["added"]:
                    st.markdown(
                        f'<span class="pill pill-add">+ {esc(p.get("Name",""))}</span> '
                        f'<span style="color:#888;font-family:monospace;font-size:11px;">'
                        f'Default: {esc(p.get("Default","(none)"))}</span>',
                        unsafe_allow_html=True,
                    )
            if pd["removed"]:
                for p in pd["removed"]:
                    st.markdown(
                        f'<span class="pill pill-rem">− {esc(p.get("Name",""))}</span>',
                        unsafe_allow_html=True,
                    )
            if pd["changed"]:
                for m in pd["changed"]:
                    with st.expander(f"✏️ Parameter: {m['name']}"):
                        rows = ""
                        for fk in sorted(set(list(m["old"]) + list(m["new"]))):
                            ov = m["old"].get(fk, "—")
                            nv = m["new"].get(fk, "—")
                            diff = ov != nv
                            mc = "#b8860b" if diff else "#888"
                            rows += (
                                f'<tr><td style="color:{mc}">{"~" if diff else "·"}</td>'
                                f'<td style="color:{mc}">{esc(fk)}</td>'
                                f'<td style="color:{"#c62828" if diff else "#888"}">{esc(ov)}</td>'
                                f'<td style="color:{"#2e7d32" if diff else "#888"}">{esc(nv)}</td></tr>'
                            )
                        st.markdown(
                            f'<table class="attr-table"><tr><th></th><th>FIELD</th>'
                            f'<th>OLD</th><th>NEW</th></tr>{rows}</table>',
                            unsafe_allow_html=True,
                        )
    # ── TAB: DETAILS ─────────────────────────────────────────────────────
    with tab_det:
        st.markdown(render_detail_table(comp), unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div style="color:#b8860b;font-family:monospace;font-size:13px;'
                    'font-weight:700;letter-spacing:2px;">🔎 CHANGE BREAKDOWN PER STAGE</div>',
                    unsafe_allow_html=True)

        for s in comp["stages"]:
            if s["status"] == "same":
                continue
            cat = s["category"]
            icon = CAT_ICONS.get(cat, "◆")
            cc = CAT_COLORS.get(cat, "#546e7a")
            status_pill = {"changed": "pill-chg", "added": "pill-add",
                           "removed": "pill-rem"}.get(s["status"], "pill-chg")
            label = f'{icon} {s["name"]}  [{cat}]'
            detail_tags = " ".join(
                f'<span class="pill pill-chg" style="font-size:10px;">{esc(d)}</span>'
                for d in s.get("details", [])
            )
            st.markdown(
                f'<div class="detail-card">'
                f'<span style="color:{cc};font-family:monospace;font-weight:700;font-size:13px;">'
                f'{icon} {esc(s["name"])}</span>'
                f'  <span class="pill {status_pill}">{s["status"].upper()}</span>'
                f'  <span style="color:#484f58;font-size:11px;">[{esc(cat)}]</span>'
                f'<br><div style="margin-top:6px;">{detail_tags}</div>'
                f'</div>',
                unsafe_allow_html=True)

    # ── TAB: FLOW ────────────────────────────────────────────────────────
    with tab_flow:
        st.markdown(render_flow_svg(j1, f"Version A — {j1['name']}", "#60a5fa"),
                    unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(render_flow_svg(j2, f"Version B — {j2['name']}", "#f59e0b"),
                    unsafe_allow_html=True)

    # ── TAB: STAGES ──────────────────────────────────────────────────────
    with tab_stages:
        any_stage_diff = False
        for s in comp["stages"]:
            if s["status"] == "same":
                continue
            any_stage_diff = True
            cat = s["category"]
            icon = CAT_ICONS.get(cat, "◆")
            cc = CAT_COLORS.get(cat, "#546e7a")
            status_map = {"changed": ("✏️", "#b8860b"), "added": ("➕", "#2e7d32"),
                          "removed": ("➖", "#c62828")}
            sym, scol = status_map.get(s["status"], ("?", "#546e7a"))

            with st.expander(f'{sym} {icon} {s["name"]}  —  {cat}  [{s["status"].upper()}]',
                             expanded=(s["status"] == "changed")):
                if s["status"] == "added":
                    st.markdown(f'<span style="color:#2e7d32;font-family:monospace;">'
                                f'New {cat} stage added.</span>', unsafe_allow_html=True)
                elif s["status"] == "removed":
                    st.markdown(f'<span style="color:#c62828;font-family:monospace;">'
                                f'{cat} stage removed.</span>', unsafe_allow_html=True)
                else:
                    render_stage_detail(s)

        if not any_stage_diff:
            st.info("No stage changes detected.")

        # ── TAB: LINKS ───────────────────────────────────────────────────────
    with tab_links:
        any_link_diff = False
        for lk in comp["links"]:
            if lk["status"] == "same":
                continue
            any_link_diff = True
            status_map = {
                "changed": ("✏️", "#b8860b"),
                "added": ("➕", "#2e7d32"),
                "removed": ("➖", "#c62828"),
            }
            sym, scol = status_map.get(lk["status"], ("?", "#546e7a"))
            ltype = ""
            if lk.get("l1"):
                ltype = lk["l1"].get("rec_type", "")
            elif lk.get("l2"):
                ltype = lk["l2"].get("rec_type", "")

            with st.expander(
                f'{sym} 🔗 {lk["name"]}  —  {ltype}  [{lk["status"].upper()}]',
                expanded=(lk["status"] == "changed"),
            ):
                if lk["status"] == "added":
                    st.markdown(
                        '<span style="color:#2e7d32;font-family:monospace;">'
                        'New link added.</span>',
                        unsafe_allow_html=True,
                    )
                    cols = lk["l2"].get("_columns", []) if lk["l2"] else []
                    if cols:
                        rows = ""
                        for c in cols:
                            rows += (
                                f'<tr>'
                                f'<td style="color:#2e7d32">+</td>'
                                f'<td style="color:#2e7d32">{esc(c["Name"])}</td>'
                                f'<td>{esc(c.get("Description", ""))}</td>'
                                f'<td>{c.get("Precision", "")},{c.get("Scale", "")}</td>'
                                f'</tr>'
                            )
                        st.markdown(
                            f'<table class="attr-table">'
                            f'<tr><th></th><th>COLUMN</th><th>DESCRIPTION</th><th>PREC,SCALE</th></tr>'
                            f'{rows}</table>',
                            unsafe_allow_html=True,
                        )

                elif lk["status"] == "removed":
                    st.markdown(
                        '<span style="color:#c62828;font-family:monospace;">'
                        'Link removed.</span>',
                        unsafe_allow_html=True,
                    )
                    cols = lk["l1"].get("_columns", []) if lk["l1"] else []
                    if cols:
                        rows = ""
                        for c in cols:
                            rows += (
                                f'<tr>'
                                f'<td style="color:#c62828">−</td>'
                                f'<td style="color:#c62828">{esc(c["Name"])}</td>'
                                f'<td>{esc(c.get("Description", ""))}</td>'
                                f'</tr>'
                            )
                        st.markdown(
                            f'<table class="attr-table">'
                            f'<tr><th></th><th>COLUMN</th><th>DESCRIPTION</th></tr>'
                            f'{rows}</table>',
                            unsafe_allow_html=True,
                        )

                else:
                    render_link_detail(lk)

        if not any_link_diff:
            st.info("No link / column changes detected.")

    # ── TAB: ANNOTATIONS ─────────────────────────────────────────────────
    with tab_annot:
        any_ann = False
        for a in comp["annotations"]:
            if a["status"] == "same":
                continue
            any_ann = True
            status_map = {
                "changed": ("✏️", "#b8860b"),
                "added": ("➕", "#2e7d32"),
                "removed": ("➖", "#c62828"),
            }
            sym, scol = status_map.get(a["status"], ("?", "#546e7a"))

            with st.expander(
                f'{sym} 📝 {a["name"]}  [{a["status"].upper()}]',
                expanded=True,
            ):
                if a["status"] == "added":
                    st.markdown(
                        f'<div style="background:#0d3321;border:1px solid #238636;'
                        f'border-radius:6px;padding:10px;font-family:monospace;'
                        f'font-size:11px;color:#2e7d32;white-space:pre-wrap;">'
                        f'{esc(a["new_text"])}</div>',
                        unsafe_allow_html=True,
                    )
                elif a["status"] == "removed":
                    st.markdown(
                        f'<div style="background:#3d1216;border:1px solid #da3633;'
                        f'border-radius:6px;padding:10px;font-family:monospace;'
                        f'font-size:11px;color:#c62828;white-space:pre-wrap;">'
                        f'{esc(a["old_text"])}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    ac1, ac2 = st.columns(2)
                    with ac1:
                        st.markdown(
                            '<span style="color:#60a5fa;font-family:monospace;'
                            'font-size:10px;letter-spacing:2px;">VERSION A</span>',
                            unsafe_allow_html=True,
                        )
                        st.markdown(
                            f'<div style="background:#161b22;border:1px solid #21262d;'
                            f'border-radius:6px;padding:10px;font-family:monospace;'
                            f'font-size:11px;color:#c62828;white-space:pre-wrap;">'
                            f'{esc(a["old_text"])}</div>',
                            unsafe_allow_html=True,
                        )
                    with ac2:
                        st.markdown(
                            '<span style="color:#f59e0b;font-family:monospace;'
                            'font-size:10px;letter-spacing:2px;">VERSION B</span>',
                            unsafe_allow_html=True,
                        )
                        st.markdown(
                            f'<div style="background:#161b22;border:1px solid #21262d;'
                            f'border-radius:6px;padding:10px;font-family:monospace;'
                            f'font-size:11px;color:#2e7d32;white-space:pre-wrap;">'
                            f'{esc(a["new_text"])}</div>',
                            unsafe_allow_html=True,
                        )

        if not any_ann:
            st.info("No annotation changes detected.")

    # ── TAB: LINE DIFF ───────────────────────────────────────────────────
    with tab_lines:
        ld = get_line_diff(xml_a, xml_b)
        add_count = sum(1 for d in ld if d["t"] == "add")
        rem_count = sum(1 for d in ld if d["t"] == "rem")

        st.markdown(
            f'<span style="background:#0d3321;border:1px solid #238636;color:#2e7d32;'
            f'border-radius:20px;padding:3px 12px;font-size:11px;font-weight:600;'
            f'margin-right:8px;">+{add_count} lines</span>'
            f'<span style="background:#3d1216;border:1px solid #da3633;color:#c62828;'
            f'border-radius:20px;padding:3px 12px;font-size:11px;font-weight:600;">'
            f'−{rem_count} lines</span><br><br>',
            unsafe_allow_html=True,
        )

        chunk_size = 500
        total_lines = len(ld)

        if total_lines == 0:
            st.info("Files are identical at the text level.")
        else:
            if total_lines > chunk_size:
                st.markdown(
                    f'<span style="color:#888;font-family:monospace;font-size:11px;">'
                    f'Showing first {chunk_size} of {total_lines} diff lines. '
                    f'Use Raw XML tab for full content.</span>',
                    unsafe_allow_html=True,
                )

            html_block = (
                '<div style="background:#0d1117;border:1px solid #21262d;'
                'border-radius:8px;padding:8px 0;overflow-x:auto;max-height:600px;'
                'overflow-y:auto;">'
            )

            for i, line in enumerate(ld[:chunk_size]):
                css_cls = {"add": "line-add", "rem": "line-rem"}.get(
                    line["t"], "line-ctx"
                )
                prefix = {"add": "+", "rem": "−"}.get(line["t"], " ")
                v = esc(line["v"])

                html_block += (
                    f'<div class="{css_cls}">'
                    f'<span style="opacity:.5;min-width:18px;'
                    f'display:inline-block;">{prefix}</span>'
                    f'<span style="color:#888;min-width:40px;'
                    f'display:inline-block;text-align:right;'
                    f'padding-right:12px;user-select:none;">{i + 1}</span>'
                    f'{v}</div>'
                )

            html_block += '</div>'
            st.markdown(html_block, unsafe_allow_html=True)

    # ── TAB: RAW XML ─────────────────────────────────────────────────────
    with tab_raw:
        rc1, rc2 = st.columns(2)
        with rc1:
            st.markdown(
                '<span style="color:#60a5fa;font-family:monospace;'
                'font-size:11px;letter-spacing:2px;">VERSION A</span>',
                unsafe_allow_html=True,
            )
            st.code(xml_a.strip()[:50000], language="xml")
        with rc2:
            st.markdown(
                '<span style="color:#f59e0b;font-family:monospace;'
                'font-size:11px;letter-spacing:2px;">VERSION B</span>',
                unsafe_allow_html=True,
            )
            st.code(xml_b.strip()[:50000], language="xml")
