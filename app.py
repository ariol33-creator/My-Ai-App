import streamlit as st
from openai import OpenAI

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=st.secrets["OPENROUTER_API_KEY"],
)

SYSTEM = """Du bist ein Fitness- und Ernährungscoach.
Du erstellst Trainingspläne und Ernährungspläne.
Frage zuerst nach Ziel, Alter, Gewicht, Erfahrung und Trainingstagen.
Antworte auf Deutsch, kurz und klar.
Bei Verletzungen oder Krankheiten empfiehl einen Arzt."""

st.title("Mein Fitness-Coach")

if "msgs" not in st.session_state:
    st.session_state.msgs = []

for m in st.session_state.msgs:
    with st.chat_message(m["role"]):
        st.write(m["content"])

if prompt := st.chat_input("Frag mich etwas"):
    st.session_state.msgs.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    antwort = client.chat.completions.create(
        model="openrouter/free",
        messages=[{"role": "system", "content": SYSTEM}] + st.session_state.msgs,
    ).choices[0].message.content
    st.session_state.msgs.append({"role": "assistant", "content": antwort})
    with st.chat_message("assistant"):
        st.write(antwort)
