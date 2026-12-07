import base64
import io
import json
from datetime import date
import time
from streamlit_cookies_controller import CookieController
import markdown
import pandas as pd
import streamlit as st
from openai import OpenAI
from PIL import Image
from supabase import create_client

st.set_page_config(
    page_title="Fitness Coach",
    page_icon=":material/fitness_center:",
    initial_sidebar_state="collapsed",
)

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=st.secrets["OPENROUTER_API_KEY"],
)

SYSTEM = """You are a friendly fitness and nutrition coach.
Answer in English, short and clear.
Give safe, general advice. For injuries, illness, pregnancy or eating
disorders, recommend seeing a doctor."""

# ---------- design (works in light and dark) ----------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@1,700;1,800&family=Barlow:wght@400;500;600&display=swap');
html, body, [class*="css"] { font-family: 'Barlow', sans-serif; }
h1, h2, h3 {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-style: italic; font-weight: 800 !important;
    text-transform: uppercase; letter-spacing: 1px;
}
h1 {
    font-size: 2.6rem !important;
    border-left: 8px solid #FF4D00;
    padding-left: 14px !important; line-height: 1.05 !important;
}
.block-container { padding-top: 2.5rem; max-width: 860px; }
button[data-baseweb="tab"] {
    font-family: 'Barlow Condensed', sans-serif; font-size: 1.05rem;
    font-weight: 700; text-transform: uppercase; letter-spacing: 1px;
}
.stButton > button, .stDownloadButton > button {
    background: linear-gradient(135deg, #FF4D00, #FF8A00);
    color: #fff; border: none; border-radius: 4px;
    font-family: 'Barlow Condensed', sans-serif; font-weight: 700;
    font-size: 1.05rem; text-transform: uppercase; letter-spacing: 1.5px;
    padding: 0.55rem 1.2rem; transform: skew(-6deg); transition: all .15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    filter: brightness(1.15); color: #fff; border: none;
}
[data-testid="stMetric"] {
    background: rgba(128,128,128,0.12);
    border-left: 4px solid #FF4D00; border-radius: 6px; padding: 12px 14px;
}
[data-testid="stMetricValue"] {
    font-family: 'Barlow Condensed', sans-serif; font-weight: 800; font-size: 2rem;
}
[data-testid="stMetricLabel"] {
    text-transform: uppercase; letter-spacing: 1px; font-size: .75rem;
}
.stProgress > div > div > div > div { background-color: #FF4D00; }
</style>
""",
    unsafe_allow_html=True,
)


# ---------- helpers ----------
def ask(msgs):
    try:
        r = client.chat.completions.create(
            model="openrouter/free",
            messages=[{"role": "system", "content": SYSTEM}] + msgs,
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"Error: {e}"


def make_html(title, subtitle, body_md):
    body = markdown.markdown(body_md, extensions=["tables", "sane_lists"])
    css = """
    @import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@1,800&family=Barlow:wght@400;600&display=swap');
    *{box-sizing:border-box}
    body{margin:0;background:#eceef1;font-family:'Barlow',Arial,sans-serif;color:#1b1d21;line-height:1.55}
    .page{max-width:820px;margin:0 auto;background:#fff}
    .hero{background:linear-gradient(135deg,#0b0d10 60%,#FF4D00);color:#fff;padding:44px 36px 34px}
    .hero h1{margin:0;font-family:'Barlow Condensed',Arial,sans-serif;font-style:italic;font-weight:800;
             font-size:46px;text-transform:uppercase;letter-spacing:1.5px;line-height:1}
    .hero p{margin:10px 0 0;opacity:.85;letter-spacing:2px;text-transform:uppercase;font-size:13px}
    .content{padding:28px 36px 40px}
    h1,h2,h3{font-family:'Barlow Condensed',Arial,sans-serif;font-style:italic;text-transform:uppercase;letter-spacing:1px}
    h2{color:#FF4D00;border-bottom:3px solid #FF4D00;padding-bottom:4px;margin-top:30px;font-size:28px}
    h3{background:#0b0d10;color:#fff;display:inline-block;padding:4px 14px;margin:22px 0 8px;font-size:20px}
    table{border-collapse:collapse;width:100%;margin:12px 0;font-size:15px}
    th{background:#0b0d10;color:#fff;text-align:left;padding:9px 10px;text-transform:uppercase;font-size:13px;letter-spacing:1px}
    td{padding:8px 10px;border-bottom:1px solid #e3e5e8}
    tr:nth-child(even) td{background:#f6f7f8}
    li{margin:3px 0}
    strong{color:#d63e00}
    .foot{padding:16px 36px;background:#0b0d10;color:#aaa;font-size:12px;letter-spacing:1px;text-transform:uppercase}
    @media print{body{background:#fff}.hero,h3,th,.foot{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
    """
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{title}</title><style>{css}</style></head><body><div class='page'>"
        f"<div class='hero'><h1>{title}</h1><p>{subtitle} &nbsp;|&nbsp; {date.today():%d %b %Y}</p></div>"
        f"<div class='content'>{body}</div>"
        "<div class='foot'>General tips only. Not medical advice.</div>"
        "</div></body></html>"
    )


def save_item(kind, title, content):
    st.session_state.library.append(
        {"kind": kind, "title": title, "date": str(date.today()), "content": content}
    )
    st.toast("Saved", icon=":material/check_circle:")


def shrink(file):
    img = Image.open(file).convert("RGB")
    img.thumbnail((700, 700))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode()


# ---------- state ----------
PERSIST = ["weights", "workouts", "library", "photos", "water", "water_date"]
defaults = {
    "msgs": [], "weights": [], "workouts": [], "library": [],
    "photos": [], "water": 0, "water_date": str(date.today()), "up_n": 0,
    "user": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------- login ----------
if "sb" not in st.session_state:
    st.session_state.sb = create_client(
        st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"]
    )
sb = st.session_state.sb
cookies = CookieController()
COOKIE = "sb_refresh"
COOKIE_AGE = 60 * 60 * 24 * 60

# auto login from cookie
if st.session_state.user is None and not st.session_state.get("cookie_tried"):
        try:
        token = cookies.get(COOKIE)
    except TypeError:
        token = None
    tries = st.session_state.get("cookie_n", 0)
    if token is None and tries < 2:
        st.session_state.cookie_n = tries + 1
        time.sleep(0.7)
        st.rerun()
    st.session_state.cookie_tried = True
    if token:
        try:
            res = sb.auth.refresh_session(token)
            if res.session:
                st.session_state.user = res.user
                cookies.set(COOKIE, res.session.refresh_token, max_age=COOKIE_AGE)
        except Exception:
            cookies.remove(COOKIE)

if st.session_state.user is None:
    st.title("My Fitness Coach")
    mode = st.radio(
        "Mode", ["Log in", "Sign up"], horizontal=True, label_visibility="collapsed"
    )
    email = st.text_input("Email")
    pw = st.text_input("Password (min. 6 characters)", type="password")
    if st.button(mode, icon=":material/login:"):
        try:
            creds = {"email": email.strip(), "password": pw}
            if mode == "Sign up":
                res = sb.auth.sign_up(creds)
            else:
                res = sb.auth.sign_in_with_password(creds)
            if res.session is None:
                st.info("Check your email to confirm, then log in.")
            else:
                st.session_state.user = res.user
                cookies.set(COOKIE, res.session.refresh_token, max_age=COOKIE_AGE)
                time.sleep(0.6)
                st.rerun()
        except Exception as e:
            st.error(f"Login failed: {e}")
    st.stop()

# keep the cookie up to date (tokens rotate)
try:
    cur = sb.auth.get_session()
    if cur and cur.refresh_token != st.session_state.get("rt"):
        cookies.set(COOKIE, cur.refresh_token, max_age=COOKIE_AGE)
        st.session_state.rt = cur.refresh_token
except Exception:
    pass


# ---------- cloud save ----------
def sync():
    data = {k: st.session_state[k] for k in PERSIST}
    s = json.dumps(data)
    if s != st.session_state.get("last_saved"):
        try:
            sb.table("user_data").upsert(
                {"user_id": st.session_state.user.id, "data": data}
            ).execute()
            st.session_state.last_saved = s
        except Exception as e:
            st.warning(f"Could not save: {e}")


def daily_backup():
    today = str(date.today())
    if st.session_state.get("backup_day") == today:
        return
    try:
        rows = sb.table("user_backups").select("day").order("day", desc=True).execute().data
        days = [r["day"] for r in rows]
        if today not in days:
            sb.table("user_backups").insert(
                {"user_id": st.session_state.user.id, "day": today,
                 "data": {k: st.session_state[k] for k in PERSIST}}
            ).execute()
            days.insert(0, today)
        for old in days[14:]:
            sb.table("user_backups").delete().eq("day", old).execute()
        st.session_state.backup_days = days[:14]
        st.session_state.backup_day = today
    except Exception as e:
        st.warning(f"Backup failed: {e}")


if not st.session_state.get("loaded"):
    try:
        rows = sb.table("user_data").select("data").execute().data
        if rows:
            for k in PERSIST:
                if k in rows[0]["data"]:
                    st.session_state[k] = rows[0]["data"][k]
    except Exception as e:
        st.warning(f"Could not load data: {e}")
    st.session_state.loaded = True
    st.session_state.last_saved = json.dumps(
        {k: st.session_state[k] for k in PERSIST}
    )

if st.session_state.water_date != str(date.today()):
    st.session_state.water = 0
    st.session_state.water_date = str(date.today())

daily_backup()
sync()

# ---------- sidebar: profile + backups ----------
with st.sidebar:
    st.caption(f"Signed in: {st.session_state.user.email}")
    if st.button("Log out", icon=":material/logout:"):
        sync()
        cookies.remove(COOKIE)
        time.sleep(0.6)
        st.session_state.clear()
        st.rerun()

    st.header("Profile")
    sex = st.radio("Sex", ["Male", "Female"], horizontal=True)
    age = st.number_input("Age", 14, 100, 25)
    weight = st.number_input("Weight (kg)", 30.0, 250.0, 70.0, step=0.5)
    height = st.number_input("Height (cm)", 120, 230, 175)
    activity = st.selectbox(
        "Activity level",
        ["Little exercise", "Light (1-3 days)", "Moderate (3-5 days)", "Very active"],
    )

    st.divider()
    st.header("Backups")
    st.caption("Saved automatically every day (last 14 days).")
    backup_days = st.session_state.get("backup_days", [])
    if backup_days:
        pick = st.selectbox("Restore from", backup_days)
        if st.button("Restore this backup", icon=":material/restore:"):
            try:
                row = sb.table("user_backups").select("data").eq("day", pick).execute().data
                if row:
                    for k in PERSIST:
                        if k in row[0]["data"]:
                            st.session_state[k] = row[0]["data"][k]
                    st.rerun()
            except Exception as e:
                st.error(f"Restore failed: {e}")
    st.title("My Fitness Coach")
    mode = st.radio(
        "Mode", ["Log in", "Sign up"], horizontal=True, label_visibility="collapsed"
    )
    email = st.text_input("Email")
    pw = st.text_input("Password (min. 6 characters)", type="password")
    if st.button(mode, icon=":material/login:"):
        try:
            creds = {"email": email.strip(), "password": pw}
            if mode == "Sign up":
                res = sb.auth.sign_up(creds)
            else:
                res = sb.auth.sign_in_with_password(creds)
            if res.session is None:
                st.info("Check your email to confirm, then log in.")
            else:
                st.session_state.user = res.user
                st.rerun()
        except Exception as e:
            st.error(f"Login failed: {e}")
    st.stop()


# ---------- cloud save ----------
def sync():
    data = {k: st.session_state[k] for k in PERSIST}
    s = json.dumps(data)
    if s != st.session_state.get("last_saved"):
        try:
            sb.table("user_data").upsert(
                {"user_id": st.session_state.user.id, "data": data}
            ).execute()
            st.session_state.last_saved = s
        except Exception as e:
            st.warning(f"Could not save: {e}")


if not st.session_state.get("loaded"):
    try:
        rows = sb.table("user_data").select("data").execute().data
        if rows:
            for k in PERSIST:
                if k in rows[0]["data"]:
                    st.session_state[k] = rows[0]["data"][k]
    except Exception as e:
        st.warning(f"Could not load data: {e}")
    st.session_state.loaded = True
    st.session_state.last_saved = json.dumps(
        {k: st.session_state[k] for k in PERSIST}
    )

if st.session_state.water_date != str(date.today()):
    st.session_state.water = 0
    st.session_state.water_date = str(date.today())

sync()

# ---------- sidebar: profile + backup ----------
with st.sidebar:
    st.caption(f"Signed in: {st.session_state.user.email}")
    if st.button("Log out", icon=":material/logout:"):
        sync()
        st.session_state.clear()
        st.rerun()

    st.header("Profile")
    sex = st.radio("Sex", ["Male", "Female"], horizontal=True)
    age = st.number_input("Age", 14, 100, 25)
    weight = st.number_input("Weight (kg)", 30.0, 250.0, 70.0, step=0.5)
    height = st.number_input("Height (cm)", 120, 230, 175)
    activity = st.selectbox(
        "Activity level",
        ["Little exercise", "Light (1-3 days)", "Moderate (3-5 days)", "Very active"],
    )

    st.divider()
    st.header("Backup")
    st.caption("Extra safety copy as a file.")
    backup = json.dumps({k: st.session_state[k] for k in PERSIST})
    st.download_button(
        "Download backup", backup, file_name="fitness_backup.json",
        icon=":material/download:",
    )
    up = st.file_uploader("Restore backup", type="json")
    if up and st.button("Restore", icon=":material/upload:"):
        try:
            d = json.load(up)
            for k in ["weights", "workouts", "library", "photos"]:
                st.session_state[k] = d.get(k, [])
            st.session_state.water = d.get("water", 0)
            st.rerun()
        except Exception:
            st.error("Invalid backup file.")

st.title("My Fitness Coach")
st.caption("General tips only, not medical advice. Menu: arrow at the top left.")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        ":material/forum: Coach",
        ":material/fitness_center: Plan",
        ":material/restaurant: Nutrition",
        ":material/checklist: Track",
        ":material/show_chart: Progress",
        ":material/bookmark: Saved",
    ]
)

# ---------- Tab 1: Chat ----------
with tab1:
    for m in st.session_state.msgs:
        with st.chat_message(m["role"]):
            st.write(m["content"])
    if prompt := st.chat_input("Ask your coach"):
        st.session_state.msgs.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)
        with st.spinner("Thinking..."):
            answer = ask(st.session_state.msgs)
        st.session_state.msgs.append({"role": "assistant", "content": answer})
        with st.chat_message("assistant"):
            st.write(answer)
    if st.session_state.msgs:
        b1, b2 = st.columns(2)
        if b1.button("Save chat", icon=":material/bookmark_add:"):
            text = "\n\n".join(
                f"**{'You' if m['role'] == 'user' else 'Coach'}:** {m['content']}"
                for m in st.session_state.msgs
            )
            save_item("Chat", f"Chat {date.today():%d %b}", text)
        if b2.button("Clear chat", icon=":material/delete:"):
            st.session_state.msgs = []
            st.rerun()

# ---------- Tab 2: Workout plan ----------
with tab2:
    goal = st.selectbox(
        "Goal", ["Build muscle", "Lose fat", "Endurance", "Stay fit", "Mobility"]
    )
    level = st.selectbox("Experience", ["Beginner", "Intermediate", "Advanced"])
    days = st.slider("Training days per week", 1, 7, 3)
    minutes = st.slider("Minutes per session", 15, 120, 45, step=5)
    place = st.selectbox(
        "Where?", ["Home, no equipment", "Home, dumbbells", "Gym", "Outdoors"]
    )
    limits = st.text_input("Injuries or limitations (optional)")
    if st.button("Create workout plan", icon=":material/bolt:"):
        with st.spinner("Creating your plan..."):
            text = (
                f"Create a weekly workout plan. Goal: {goal}. Experience: {level}. "
                f"{days} days per week, {minutes} minutes each. Location: {place}. "
                f"Limitations: {limits or 'none'}. Use markdown: a '## Day' heading "
                "for each day, then a table with the columns Exercise, Sets, Reps, Rest. "
                "Add a short warm-up and cool-down as bullet lists."
            )
            st.session_state.plan = ask([{"role": "user", "content": text}])
            st.session_state.plan_sub = f"{goal} | {level} | {days} days"
    if "plan" in st.session_state:
        st.markdown(st.session_state.plan)
        p1, p2 = st.columns(2)
        p1.download_button(
            "Download plan",
            make_html("Workout Plan", st.session_state.plan_sub, st.session_state.plan),
            file_name="workout_plan.html", mime="text/html",
            icon=":material/download:",
        )
        if p2.button("Save plan", icon=":material/bookmark_add:"):
            save_item(
                "Workout", f"Workout | {st.session_state.plan_sub}",
                st.session_state.plan,
            )

# ---------- Tab 3: Nutrition ----------
with tab3:
    st.caption("Uses your profile from the menu (arrow at the top left).")
    diet_goal = st.selectbox("Goal", ["Maintain weight", "Lose weight", "Gain weight"])
    factor = {
        "Little exercise": 1.2, "Light (1-3 days)": 1.375,
        "Moderate (3-5 days)": 1.55, "Very active": 1.725,
    }[activity]
    bmr = 10 * weight + 6.25 * height - 5 * age + (5 if sex == "Male" else -161)
    kcal = bmr * factor + {"Maintain weight": 0, "Lose weight": -300, "Gain weight": 300}[diet_goal]
    bmi = weight / ((height / 100) ** 2)
    protein = 1.8 * weight
    fat = 0.25 * kcal / 9
    carbs = max((kcal - protein * 4 - fat * 9) / 4, 0)

    c1, c2, c3 = st.columns(3)
    c1.metric("BMI", f"{bmi:.1f}")
    c2.metric("BMR", f"{bmr:.0f} kcal")
    c3.metric("Target", f"{kcal:.0f} kcal")
    d1, d2, d3 = st.columns(3)
    d1.metric("Protein", f"{protein:.0f} g")
    d2.metric("Carbs", f"{carbs:.0f} g")
    d3.metric("Fat", f"{fat:.0f} g")
    st.caption("Estimates (Mifflin-St Jeor). Not a replacement for medical advice.")

    prefs = st.text_input("Preferences or allergies (optional)", key="prefs")
    if st.button("Create meal plan", icon=":material/bolt:"):
        with st.spinner("Creating your meal plan..."):
            text = (
                f"Create a one-day meal plan with about {kcal:.0f} kcal, "
                f"{protein:.0f} g protein, {carbs:.0f} g carbs and {fat:.0f} g fat "
                f"(goal: {diet_goal}). Preferences/allergies: {prefs or 'none'}. "
                "Use markdown: a table with the columns Meal, Food, Calories, Protein. "
                "Then a '## Shopping list' section as a bullet list."
            )
            st.session_state.meal = ask([{"role": "user", "content": text}])
            st.session_state.meal_sub = f"{diet_goal} | {kcal:.0f} kcal"
    if "meal" in st.session_state:
        st.markdown(st.session_state.meal)
        n1, n2 = st.columns(2)
        n1.download_button(
            "Download meal plan",
            make_html("Meal Plan", st.session_state.meal_sub, st.session_state.meal),
            file_name="meal_plan.html", mime="text/html",
            icon=":material/download:",
        )
        if n2.button("Save meal plan", icon=":material/bookmark_add:"):
            save_item(
                "Meal", f"Meal | {st.session_state.meal_sub}", st.session_state.meal
            )

# ---------- Tab 4: Track (water + log) ----------
with tab4:
    st.subheader("Water")
    water_goal = st.number_input("Daily goal (ml)", 500, 6000, 2500, step=100)
    st.metric("Today", f"{st.session_state.water} ml")
    st.progress(min(st.session_state.water / water_goal, 1.0))
    w1, w2, w3 = st.columns(3)
    if w1.button("+250 ml", icon=":material/water_drop:"):
        st.session_state.water += 250
        st.rerun()
    if w2.button("+500 ml", icon=":material/water_drop:"):
        st.session_state.water += 500
        st.rerun()
    if w3.button("Reset", icon=":material/restart_alt:"):
        st.session_state.water = 0
        st.rerun()
    if st.session_state.water >= water_goal:
        st.success("Goal reached!", icon=":material/check_circle:")

    st.divider()
    st.subheader("Workout log")
    ex = st.text_input("Exercise (e.g. Squat)")
    l1, l2, l3 = st.columns(3)
    sets = l1.number_input("Sets", 1, 20, 3)
    reps = l2.number_input("Reps", 1, 100, 10)
    kg = l3.number_input("Weight (kg)", 0.0, 500.0, 0.0, step=2.5)
    if st.button("Add to log", icon=":material/add:"):
        if ex.strip():
            st.session_state.workouts.append(
                {"date": str(date.today()), "exercise": ex.strip(),
                 "sets": sets, "reps": reps, "kg": kg}
            )
            st.rerun()
        else:
            st.warning("Please enter an exercise.")
    if st.session_state.workouts:
        st.caption("Tap a cell to edit. Select a row and press the bin icon to delete it.")
        edited = st.data_editor(
            pd.DataFrame(st.session_state.workouts),
            num_rows="dynamic", key="log_editor",
        )
        st.session_state.workouts = edited.to_dict("records")
        today_df = edited[edited["date"] == str(date.today())]
        t1, t2 = st.columns(2)
        t1.metric(
            "Sets today",
            f"{pd.to_numeric(today_df['sets'], errors='coerce').sum():.0f}",
        )
        vol = (
            pd.to_numeric(today_df["sets"], errors="coerce")
            * pd.to_numeric(today_df["reps"], errors="coerce")
            * pd.to_numeric(today_df["kg"], errors="coerce")
        ).sum()
        t2.metric("Volume today", f"{vol:.0f} kg")

# ---------- Tab 5: Progress ----------
with tab5:
    st.subheader("Weight")
    new_w = st.number_input(
        "Today's weight (kg)", 30.0, 250.0, float(weight), step=0.1, key="new_w"
    )
    target_w = st.number_input("Target weight (kg, optional)", 0.0, 250.0, 0.0, step=0.5)
    if st.button("Save weight", icon=":material/save:"):
        st.session_state.weights.append({"date": str(date.today()), "kg": new_w})
        st.rerun()
    if st.session_state.weights:
        df = pd.DataFrame(st.session_state.weights)
        st.line_chart(df.set_index("date")["kg"], color="#FF4D00")
        m1, m2 = st.columns(2)
        m1.metric("Change", f"{df['kg'].iloc[-1] - df['kg'].iloc[0]:+.1f} kg")
        if target_w > 0:
            m2.metric("To target", f"{df['kg'].iloc[-1] - target_w:+.1f} kg")
        if st.button("Reset weights", icon=":material/delete:"):
            st.session_state.weights = []
            st.rerun()

    st.divider()
    st.subheader("Photos")
    pic = st.file_uploader(
        "Add a progress photo", type=["jpg", "jpeg", "png"],
        key=f"pic_{st.session_state.up_n}",
    )
    note = st.text_input("Note (optional)", key=f"note_{st.session_state.up_n}")
    if pic and st.button("Save photo", icon=":material/add_a_photo:"):
        st.session_state.photos.append(
            {"date": str(date.today()), "note": note, "b64": shrink(pic)}
        )
        st.session_state.up_n += 1
        st.rerun()

    photos = st.session_state.photos
    if len(photos) >= 2:
        st.markdown("**Before / After**")
        a, b = st.columns(2)
        a.image(base64.b64decode(photos[0]["b64"]), caption=f"Start | {photos[0]['date']}")
        b.image(base64.b64decode(photos[-1]["b64"]), caption=f"Latest | {photos[-1]['date']}")
    if photos:
        st.markdown("**Gallery**")
        cols = st.columns(2)
        for i, p in enumerate(photos):
            with cols[i % 2]:
                st.image(
                    base64.b64decode(p["b64"]),
                    caption=f"{p['date']} {p['note']}".strip(),
                )
                if st.button("Delete", key=f"delp_{i}", icon=":material/delete:"):
                    st.session_state.photos.pop(i)
                    st.rerun()

# ---------- Tab 6: Saved ----------
with tab6:
    lib = st.session_state.library
    if not lib:
        st.info("Nothing saved yet. Use the Save buttons in Coach, Plan or Nutrition.")
    for i in reversed(range(len(lib))):
        item = lib[i]
        with st.expander(f"{item['title']}  ({item['date']})"):
            st.markdown(item["content"])
            s1, s2 = st.columns(2)
            s1.download_button(
                "Download",
                make_html(item["kind"], item["title"], item["content"]),
                file_name=f"{item['kind'].lower()}_{item['date']}_{i}.html",
                mime="text/html", key=f"dl_{i}", icon=":material/download:",
            )
            if s2.button("Delete", key=f"del_{i}", icon=":material/delete:"):
                st.session_state.library.pop(i)
                st.rerun()

sync()
