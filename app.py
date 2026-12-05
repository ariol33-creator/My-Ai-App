import json
from datetime import date

import pandas as pd
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="Fitness Coach", page_icon="💪")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=st.secrets["OPENROUTER_API_KEY"],
)

SYSTEM = """You are a friendly fitness and nutrition coach.
Answer in English, short and clear.
Give safe, general advice. For injuries, illness, pregnancy or eating
disorders, recommend seeing a doctor."""


def ask(msgs):
    try:
        r = client.chat.completions.create(
            model="openrouter/free",
            messages=[{"role": "system", "content": SYSTEM}] + msgs,
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"Error: {e}"


# ---------- state ----------
for key, default in {
    "msgs": [],
    "weights": [],
    "workouts": [],
    "water": 0,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

st.title("💪 My Fitness Coach")
st.caption("General tips only, not medical advice.")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    ["💬 Coach", "🏋️ Plan", "🥗 Nutrition", "💧 Water", "📓 Log", "📈 Progress"]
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
    if st.session_state.msgs and st.button("Clear chat"):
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
    if st.button("Create workout plan"):
        with st.spinner("Creating your plan..."):
            text = (
                f"Create a weekly workout plan. Goal: {goal}. Experience: {level}. "
                f"{days} days per week, {minutes} minutes each. Location: {place}. "
                f"Limitations: {limits or 'none'}. For each day list exercises, "
                "sets, reps and rest times. Add a short warm-up and cool-down."
            )
            st.session_state.plan = ask([{"role": "user", "content": text}])
    if "plan" in st.session_state:
        st.markdown(st.session_state.plan)
        st.download_button(
            "Download plan", st.session_state.plan, file_name="workout_plan.txt"
        )

# ---------- Tab 3: Nutrition ----------
with tab3:
    sex = st.radio("Sex", ["Male", "Female"], horizontal=True)
    age = st.number_input("Age", 14, 100, 25)
    weight = st.number_input("Weight (kg)", 30.0, 250.0, 70.0, step=0.5)
    height = st.number_input("Height (cm)", 120, 230, 175)
    activity = st.selectbox(
        "Activity level",
        ["Little exercise", "Light (1-3 days)", "Moderate (3-5 days)", "Very active"],
    )
    factor = {
        "Little exercise": 1.2,
        "Light (1-3 days)": 1.375,
        "Moderate (3-5 days)": 1.55,
        "Very active": 1.725,
    }[activity]
    diet_goal = st.selectbox("Goal", ["Maintain weight", "Lose weight", "Gain weight"])

    bmr = 10 * weight + 6.25 * height - 5 * age + (5 if sex == "Male" else -161)
    kcal = bmr * factor + {"Maintain weight": 0, "Lose weight": -300, "Gain weight": 300}[diet_goal]
    bmi = weight / ((height / 100) ** 2)

    protein = 1.8 * weight
    fat = 0.25 * kcal / 9
    carbs = max((kcal - protein * 4 - fat * 9) / 4, 0)

    c1, c2, c3 = st.columns(3)
    c1.metric("BMI", f"{bmi:.1f}")
    c2.metric("BMR", f"{bmr:.0f} kcal")
    c3.metric("Daily target", f"{kcal:.0f} kcal")
    d1, d2, d3 = st.columns(3)
    d1.metric("Protein", f"{protein:.0f} g")
    d2.metric("Carbs", f"{carbs:.0f} g")
    d3.metric("Fat", f"{fat:.0f} g")
    st.caption("Estimates (Mifflin-St Jeor). Not a replacement for medical advice.")

    prefs = st.text_input("Preferences or allergies (optional)", key="prefs")
    if st.button("Create meal plan"):
        with st.spinner("Creating your meal plan..."):
            text = (
                f"Create a one-day meal plan with about {kcal:.0f} kcal, "
                f"{protein:.0f} g protein, {carbs:.0f} g carbs and {fat:.0f} g fat "
                f"(goal: {diet_goal}). Preferences/allergies: {prefs or 'none'}. "
                "List meals with approximate calories and protein, plus a short shopping list."
            )
            st.session_state.meal = ask([{"role": "user", "content": text}])
    if "meal" in st.session_state:
        st.markdown(st.session_state.meal)
        st.download_button(
            "Download meal plan", st.session_state.meal, file_name="meal_plan.txt"
        )

# ---------- Tab 4: Water ----------
with tab4:
    water_goal = st.number_input("Daily goal (ml)", 500, 6000, 2500, step=100)
    st.metric("Today", f"{st.session_state.water} ml")
    st.progress(min(st.session_state.water / water_goal, 1.0))
    w1, w2, w3 = st.columns(3)
    if w1.button("+250 ml"):
        st.session_state.water += 250
        st.rerun()
    if w2.button("+500 ml"):
        st.session_state.water += 500
        st.rerun()
    if w3.button("Reset"):
        st.session_state.water = 0
        st.rerun()
    if st.session_state.water >= water_goal:
        st.success("Goal reached! 🎉")

# ---------- Tab 5: Workout log ----------
with tab5:
    ex = st.text_input("Exercise (e.g. Squat)")
    l1, l2, l3 = st.columns(3)
    sets = l1.number_input("Sets", 1, 20, 3)
    reps = l2.number_input("Reps", 1, 100, 10)
    kg = l3.number_input("Weight (kg)", 0.0, 500.0, 0.0, step=2.5)
    if st.button("Add to log"):
        if ex.strip():
            st.session_state.workouts.append(
                {"date": str(date.today()), "exercise": ex.strip(),
                 "sets": sets, "reps": reps, "kg": kg}
            )
            st.rerun()
        else:
            st.warning("Please enter an exercise.")
    if st.session_state.workouts:
        st.dataframe(pd.DataFrame(st.session_state.workouts), use_container_width=True)
        if st.button("Clear log"):
            st.session_state.workouts = []
            st.rerun()

# ---------- Tab 6: Progress ----------
with tab6:
    new_w = st.number_input("Today's weight (kg)", 30.0, 250.0, 70.0, step=0.1, key="new_w")
    if st.button("Save weight"):
        st.session_state.weights.append({"date": str(date.today()), "kg": new_w})
        st.rerun()
    if st.session_state.weights:
        df = pd.DataFrame(st.session_state.weights)
        st.line_chart(df.set_index("date")["kg"])
        change = df["kg"].iloc[-1] - df["kg"].iloc[0]
        st.metric("Change since first entry", f"{change:+.1f} kg")
        if st.button("Reset weights"):
            st.session_state.weights = []
            st.rerun()

    st.divider()
    st.subheader("Backup")
    st.caption("Data is lost when you close the page. Download a backup and restore it later.")
    backup = json.dumps(
        {"weights": st.session_state.weights,
         "workouts": st.session_state.workouts,
         "water": st.session_state.water}
    )
    st.download_button("Download backup", backup, file_name="fitness_backup.json")
    up = st.file_uploader("Restore backup", type="json")
    if up and st.button("Restore"):
        try:
            d = json.load(up)
            st.session_state.weights = d.get("weights", [])
            st.session_state.workouts = d.get("workouts", [])
            st.session_state.water = d.get("water", 0)
            st.rerun()
        except Exception:
            st.error("Invalid backup file.")
