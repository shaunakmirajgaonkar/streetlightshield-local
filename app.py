
import sqlite3
from pathlib import Path
from datetime import datetime
import hashlib
import io
import math

import cv2
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
UPLOAD_DIR = APP_DIR / "uploads"
DB_PATH = DATA_DIR / "streetlightshield.db"
DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="StreetLightShield Local",
    page_icon="💡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
:root {
    --navy:#14213d; --slate:#53657d; --muted:#73839a; --border:#e4e9f0;
    --bg:#f7f9fc; --card:#ffffff; --blue:#2f6fed; --green:#15966d;
    --amber:#b77900; --red:#c93636;
}
html, body, [class*="css"] { font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
.stApp { background: var(--bg); color: var(--navy); }
.block-container { max-width: 1450px; padding-top: 1.5rem; }
h1,h2,h3,h4,p,label,span,div { color: var(--navy); }
.hero { background:#fff; border:1px solid var(--border); border-radius:22px; padding:28px 32px; margin-bottom:20px; }
.hero-kicker { color:var(--blue)!important; font-weight:800; letter-spacing:.08em; text-transform:uppercase; font-size:.78rem; }
.hero-title { font-size:2.35rem; font-weight:850; margin:.2rem 0 .35rem; }
.hero-sub { color:var(--slate)!important; font-size:1.02rem; max-width:950px; }
.card { background:var(--card); border:1px solid var(--border); border-radius:18px; padding:20px; height:100%; box-shadow:0 3px 14px rgba(20,33,61,.04); }
.metric { font-size:1.85rem; font-weight:850; margin-top:3px; }
.metric-label { color:var(--muted)!important; font-size:.78rem; font-weight:800; text-transform:uppercase; letter-spacing:.05em; }
.small { color:var(--slate)!important; font-size:.9rem; }
.status { display:inline-block; padding:5px 10px; border-radius:999px; font-weight:800; font-size:.78rem; }
.stButton>button { border-radius:10px; font-weight:750; }
div[data-testid="stMetric"] { background:#fff; border:1px solid var(--border); padding:14px; border-radius:15px; }
[data-testid="stSidebar"] { background:#fff; border-right:1px solid var(--border); }
.warning { background:#fff9e8; border:1px solid #f2dfaa; border-radius:14px; padding:14px 16px; }
.info { background:#eef5ff; border:1px solid #cfe0ff; border-radius:14px; padding:14px 16px; }
.danger { background:#fff1f1; border:1px solid #f1cccc; border-radius:14px; padding:14px 16px; }
</style>
""", unsafe_allow_html=True)

def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_code TEXT UNIQUE NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            zone TEXT,
            latitude REAL,
            longitude REAL,
            installed_year INTEGER,
            technology TEXT,
            wattage REAL,
            status TEXT DEFAULT 'Active',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_code TEXT,
            report_type TEXT,
            severity TEXT,
            description TEXT,
            reported_at TEXT NOT NULL,
            source TEXT DEFAULT 'Local citizen report'
        );
        CREATE TABLE IF NOT EXISTS inspections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_code TEXT,
            image_name TEXT,
            image_sha256 TEXT,
            brightness REAL,
            contrast REAL,
            sharpness REAL,
            dark_area_pct REAL,
            overexposed_pct REAL,
            visual_score REAL,
            inspected_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS electricity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_code TEXT,
            reading_date TEXT,
            energy_kwh REAL,
            expected_kwh REAL,
            anomaly_pct REAL
        );
        CREATE TABLE IF NOT EXISTS work_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_code TEXT,
            priority TEXT,
            issue TEXT,
            status TEXT DEFAULT 'Open',
            created_at TEXT NOT NULL
        );
        """)

init_db()

def seed():
    with conn() as c:
        n = c.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
        if n:
            return
        rows = [
            ("PUN-LT-001","Pune","Maharashtra","Kothrud",18.5074,73.8077,2021,"LED",60,"Active"),
            ("PUN-LT-002","Pune","Maharashtra","Shivajinagar",18.5308,73.8470,2019,"LED",90,"Active"),
            ("PUN-LT-003","Pune","Maharashtra","Hadapsar",18.5089,73.9260,2020,"LED",70,"Active"),
            ("MUM-LT-004","Mumbai","Maharashtra","Andheri",19.1197,72.8468,2018,"LED",90,"Active"),
            ("DEL-LT-005","Delhi","Delhi","Dwarka",28.5921,77.0460,2022,"LED",70,"Active"),
            ("HYD-LT-006","Hyderabad","Telangana","Madhapur",17.4483,78.3915,2021,"LED",60,"Active"),
            ("BLR-LT-007","Bengaluru","Karnataka","Indiranagar",12.9784,77.6408,2020,"LED",70,"Active"),
            ("AHM-LT-008","Ahmedabad","Gujarat","Navrangpura",23.0395,72.5635,2019,"LED",90,"Active"),
        ]
        c.executemany("""INSERT INTO assets
        (asset_code,city,state,zone,latitude,longitude,installed_year,technology,wattage,status,created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""", [r+ (datetime.now().isoformat(timespec="minutes"),) for r in rows])
        c.executemany("""INSERT INTO reports
        (asset_code,report_type,severity,description,reported_at)
        VALUES (?,?,?,?,?)""", [
            ("PUN-LT-002","No illumination","High","Lamp reported dark after sunset.",datetime.now().isoformat(timespec="minutes")),
            ("MUM-LT-004","Flickering","Medium","Intermittent light observed by citizen.",datetime.now().isoformat(timespec="minutes")),
            ("BLR-LT-007","Pole damage","Critical","Synthetic test report for damaged pole.",datetime.now().isoformat(timespec="minutes")),
        ])

seed()

def clamp(x, lo=0, hi=100):
    return float(max(lo, min(hi, x)))

def classify(score):
    if score >= 80: return "Healthy"
    if score >= 60: return "Watch"
    if score >= 40: return "Likely Fault"
    return "Critical"

def image_features(data: bytes):
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None or img.size == 0:
        raise ValueError("The uploaded file could not be decoded as an image.")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Normalize analysis size for stable computation across resolutions.
    h, w = gray.shape
    scale = min(1.0, 1200 / max(h, w))
    if scale < 1:
        gray = cv2.resize(gray, (max(32,int(w*scale)), max(32,int(h*scale))), interpolation=cv2.INTER_AREA)
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    dark = float(np.mean(gray < 35) * 100)
    over = float(np.mean(gray > 245) * 100)

    # For night imagery, a functioning lamp typically creates a local bright region.
    blur = cv2.GaussianBlur(gray, (0,0), 7)
    bright_delta = gray.astype(np.float32) - blur.astype(np.float32)
    local_hotspot = float(np.mean(bright_delta > 35) * 100)

    # Heuristic evidence score: designed for prioritization, not certification.
    night_quality = clamp(100 - abs(brightness - 75) * 1.1)
    hotspot = clamp(local_hotspot * 9)
    dark_penalty = clamp(dark * 1.6)
    over_penalty = clamp(over * 1.2)
    texture = clamp(contrast * 2.0)
    visual = clamp(0.30*night_quality + 0.25*hotspot + 0.20*texture + 0.15*(100-dark_penalty) + 0.10*(100-over_penalty))
    return {
        "brightness": round(brightness,2),
        "contrast": round(contrast,2),
        "sharpness": round(sharpness,2),
        "dark_area_pct": round(dark,2),
        "overexposed_pct": round(over,2),
        "local_hotspot_pct": round(local_hotspot,2),
        "visual_score": round(visual,1),
    }

def asset_df():
    with conn() as c:
        return pd.read_sql_query("SELECT * FROM assets ORDER BY city, asset_code", c)

def report_df():
    with conn() as c:
        return pd.read_sql_query("SELECT * FROM reports ORDER BY id DESC", c)

def inspection_df():
    with conn() as c:
        return pd.read_sql_query("SELECT * FROM inspections ORDER BY id DESC", c)

def electricity_df():
    with conn() as c:
        return pd.read_sql_query("SELECT * FROM electricity ORDER BY reading_date DESC", c)

def build_risk_table():
    a = asset_df()
    if a.empty: return a
    r = report_df().groupby("asset_code").agg(
        report_count=("id","count"),
        high_reports=("severity", lambda s: int((s=="High").sum()) + 2*int((s=="Critical").sum()))
    ).reset_index()
    i = inspection_df().sort_values("id").drop_duplicates("asset_code", keep="last")
    e = electricity_df().groupby("asset_code").agg(
        energy_anomaly=("anomaly_pct", lambda s: float(np.nanmax(np.abs(s))) if len(s) else 0)
    ).reset_index()
    x = a.merge(r, on="asset_code", how="left").merge(
        i[["asset_code","visual_score","brightness","dark_area_pct","overexposed_pct"]],
        on="asset_code", how="left"
    ).merge(e, on="asset_code", how="left")
    for col in ["report_count","high_reports","visual_score","energy_anomaly"]:
        x[col] = x[col].fillna(0)
    report_signal = x["report_count"].clip(0,5) / 5 * 100
    severity_signal = x["high_reports"].clip(0,5) / 5 * 100
    visual_fault = 100 - x["visual_score"]
    energy_signal = x["energy_anomaly"].abs().clip(0,100)
    x["failure_score"] = (
        0.35*report_signal + 0.20*severity_signal +
        0.30*visual_fault + 0.15*energy_signal
    ).clip(0,100).round(1)
    x["condition"] = x["failure_score"].apply(lambda s: "Critical" if s>=75 else "High" if s>=55 else "Moderate" if s>=30 else "Low")
    return x.sort_values("failure_score", ascending=False)

st.sidebar.markdown("## 💡 StreetLightShield")
st.sidebar.caption("Local streetlight reliability workspace")
page = st.sidebar.radio("Workspace", ["Overview","Asset Register","Image Inspection","Citizen Reports","Electricity Signals","Work Orders"])
st.sidebar.markdown("---")
st.sidebar.markdown("**System status**")
st.sidebar.success("ALL SYSTEMS LOCAL")
st.sidebar.caption("SQLite · OpenCV · Pandas · Plotly · Streamlit")
st.sidebar.caption("No external APIs required.")

st.markdown("""
<div class="hero">
<div class="hero-kicker">LOCAL-FIRST CIVIC INFRASTRUCTURE</div>
<div class="hero-title">💡 StreetLightShield Local</div>
<div class="hero-sub">Streetlight failure detection and maintenance prioritization using citizen reports, local images, electricity signals, and night-time road evidence.</div>
</div>
""", unsafe_allow_html=True)

if page == "Overview":
    x = build_risk_table()
    total = len(x)
    critical = int((x.failure_score >= 75).sum()) if total else 0
    high = int(((x.failure_score >= 55) & (x.failure_score < 75)).sum()) if total else 0
    open_reports = len(report_df())
    inspected = len(inspection_df())
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Registered assets", total)
    c2.metric("Critical candidates", critical)
    c3.metric("High-priority candidates", high)
    c4.metric("Local inspections", inspected)
    st.markdown("### Failure-priority overview")
    if total:
        fig = px.bar(x.head(15), x="asset_code", y="failure_score", color="condition",
                     hover_data=["city","zone","report_count","visual_score","energy_anomaly"],
                     labels={"asset_code":"Streetlight asset","failure_score":"Failure priority score"})
        fig.update_layout(height=430, margin=dict(l=10,r=10,t=30,b=10), plot_bgcolor="white", paper_bgcolor="white")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(x[["asset_code","city","zone","failure_score","condition","report_count","visual_score","energy_anomaly"]], use_container_width=True, hide_index=True)
    else:
        st.info("Register streetlight assets to begin.")
    st.markdown('<div class="info"><b>Decision-support boundary:</b> Scores indicate maintenance-priority signals under the available evidence. They do not prove that a lamp has failed and should be confirmed by field inspection.</div>', unsafe_allow_html=True)

elif page == "Asset Register":
    st.markdown("## Asset Register")
    st.caption("Create and maintain the local streetlight inventory.")
    with st.form("asset_form"):
        a,b,c = st.columns(3)
        code = a.text_input("Asset code", placeholder="PUN-LT-009")
        city = b.text_input("City", value="Pune")
        state = c.text_input("State / UT", value="Maharashtra")
        d,e,f = st.columns(3)
        zone = d.text_input("Zone / ward", placeholder="Ward 12")
        lat = e.number_input("Latitude", value=18.5204, format="%.6f")
        lon = f.number_input("Longitude", value=73.8567, format="%.6f")
        g,h,i = st.columns(3)
        year = g.number_input("Installation year", 1950, 2100, 2024)
        tech = h.selectbox("Technology", ["LED","Sodium","Metal Halide","Other"])
        watt = i.number_input("Rated wattage (W)", 1.0, 1000.0, 70.0)
        if st.form_submit_button("Register streetlight", type="primary"):
            if not code.strip() or not city.strip() or not state.strip():
                st.error("Asset code, city and state are required.")
            else:
                try:
                    with conn() as c:
                        c.execute("""INSERT INTO assets
                        (asset_code,city,state,zone,latitude,longitude,installed_year,technology,wattage,status,created_at)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                        (code.strip(),city.strip(),state.strip(),zone.strip(),lat,lon,year,tech,watt,"Active",datetime.now().isoformat(timespec="minutes")))
                    st.success(f"Registered {code.strip()}.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("That asset code already exists.")
    st.dataframe(asset_df(), use_container_width=True, hide_index=True)

elif page == "Image Inspection":
    st.markdown("## Local Image Inspection")
    st.caption("Analyze a streetlight or night-time road image entirely on this computer.")
    assets = asset_df()
    if assets.empty:
        st.warning("Register an asset first.")
    else:
        selected = st.selectbox("Streetlight asset", assets.asset_code.tolist())
        upload = st.file_uploader("Upload inspection image", type=["jpg","jpeg","png","webp"], help="Images remain local.")
        if upload:
            data = upload.getvalue()
            st.image(data, caption=upload.name, use_container_width=True)
            try:
                f = image_features(data)
                m1,m2,m3,m4 = st.columns(4)
                m1.metric("Visual condition", f"{f['visual_score']}/100")
                m2.metric("Brightness", f"{f['brightness']}")
                m3.metric("Sharpness", f"{f['sharpness']}")
                m4.metric("Dark area", f"{f['dark_area_pct']}%")
                st.dataframe(pd.DataFrame([f]), use_container_width=True, hide_index=True)
                st.markdown('<div class="warning"><b>Important:</b> This is a local visual heuristic. It does not identify a broken lamp with certainty. Combine it with field observations and other signals.</div>', unsafe_allow_html=True)
                if st.button("Save local inspection", type="primary"):
                    digest = hashlib.sha256(data).hexdigest()
                    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{digest[:12]}.jpg"
                    (UPLOAD_DIR/filename).write_bytes(data)
                    with conn() as c:
                        c.execute("""INSERT INTO inspections
                        (asset_code,image_name,image_sha256,brightness,contrast,sharpness,dark_area_pct,overexposed_pct,visual_score,inspected_at)
                        VALUES (?,?,?,?,?,?,?,?,?,?)""",
                        (selected,upload.name,digest,f["brightness"],f["contrast"],f["sharpness"],f["dark_area_pct"],f["overexposed_pct"],f["visual_score"],datetime.now().isoformat(timespec="minutes")))
                    st.success("Inspection saved locally.")
                    st.rerun()
            except Exception as ex:
                st.error(f"Image analysis failed safely: {ex}")

elif page == "Citizen Reports":
    st.markdown("## Citizen Reports")
    st.caption("Record structured local reports for maintenance triage.")
    assets = asset_df()
    if not assets.empty:
        with st.form("report_form"):
            a,b = st.columns(2)
            code = a.selectbox("Streetlight asset", assets.asset_code.tolist())
            typ = b.selectbox("Report type", ["No illumination","Flickering","Intermittent","Pole damage","Cable concern","Other"])
            sev = st.select_slider("Reported severity", options=["Low","Medium","High","Critical"], value="Medium")
            desc = st.text_area("Report description", placeholder="Describe the observed issue without entering unnecessary personal information.")
            if st.form_submit_button("Record report", type="primary"):
                with conn() as c:
                    c.execute("INSERT INTO reports(asset_code,report_type,severity,description,reported_at) VALUES(?,?,?,?,?)",
                              (code,typ,sev,desc.strip(),datetime.now().isoformat(timespec="minutes")))
                st.success("Report recorded locally.")
                st.rerun()
    st.dataframe(report_df(), use_container_width=True, hide_index=True)

elif page == "Electricity Signals":
    st.markdown("## Electricity Signals")
    st.caption("Import local electricity readings or enter a synthetic test signal. No utility API is used.")
    assets = asset_df()
    if not assets.empty:
        with st.form("energy_form"):
            a,b,c,d = st.columns(4)
            code = a.selectbox("Asset", assets.asset_code.tolist())
            date = b.date_input("Reading date")
            actual = c.number_input("Observed energy (kWh)", min_value=0.0, value=0.5)
            expected = d.number_input("Expected energy (kWh)", min_value=0.001, value=1.0)
            if st.form_submit_button("Save electricity signal", type="primary"):
                anomaly = ((actual-expected)/expected)*100
                with conn() as con:
                    con.execute("INSERT INTO electricity(asset_code,reading_date,energy_kwh,expected_kwh,anomaly_pct) VALUES(?,?,?,?,?)",
                                (code,str(date),actual,expected,anomaly))
                st.success("Electricity signal saved.")
                st.rerun()
    st.dataframe(electricity_df(), use_container_width=True, hide_index=True)

elif page == "Work Orders":
    st.markdown("## Work Orders")
    st.caption("Convert high-confidence maintenance signals into human-reviewed work items.")
    x = build_risk_table()
    if not x.empty:
        target = st.selectbox("Asset", x.asset_code.tolist())
        issue = st.text_area("Maintenance issue", value="Review streetlight failure signals and conduct field verification.")
        priority = st.selectbox("Work-order priority", ["Routine","Priority","Urgent","Emergency"])
        if st.button("Create work order", type="primary"):
            with conn() as c:
                c.execute("INSERT INTO work_orders(asset_code,priority,issue,created_at) VALUES(?,?,?,?)",
                          (target,priority,issue.strip(),datetime.now().isoformat(timespec="minutes")))
            st.success("Work order created locally.")
    with conn() as c:
        wo = pd.read_sql_query("SELECT * FROM work_orders ORDER BY id DESC", c)
    st.dataframe(wo, use_container_width=True, hide_index=True)

st.markdown("---")
st.caption("StreetLightShield Local · Local-first civic infrastructure analytics · SQLite · OpenCV · Plotly · No external APIs")
