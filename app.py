import streamlit as st
import google.generativeai as genai
import json
import random
import urllib.parse
import sqlite3
import datetime
import time

# ==========================================
# 🛑 НАЛАШТУВАННЯ (ВСТАВ КЛЮЧ ТУТ)
# ==========================================
# Заміни текст у лапках на свій ключ AIzaSy...
# Приклад: API_KEY = "AIzaSyB..."

API_KEY = "AIzaSyBV0l5rgpa9RWBZS5zBIyvJBZJXbPq_SXE" 

# ==========================================

st.set_page_config(
    page_title="Тени Духов | Mini App",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- БАЗА ДАНИХ ---
def init_db():
    conn = sqlite3.connect('tarot.db', check_same_thread=False)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            last_date TEXT,
            daily_count INTEGER,
            is_premium INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    return conn

conn = init_db()

def get_user_status(user_id):
    today = datetime.date.today().isoformat()
    c = conn.cursor()
    c.execute('SELECT last_date, daily_count, is_premium FROM users WHERE user_id = ?', (user_id,))
    data = c.fetchone()
    
    if data is None:
        c.execute('INSERT INTO users VALUES (?, ?, ?, ?)', (user_id, today, 0, 0))
        conn.commit()
        return 0, False
    
    last_date, count, is_premium = data
    if last_date != today:
        c.execute('UPDATE users SET last_date = ?, daily_count = 0 WHERE user_id = ?', (today, user_id))
        conn.commit()
        return 0, bool(is_premium)
    return count, bool(is_premium)

def increment_usage(user_id):
    c = conn.cursor()
    c.execute('UPDATE users SET daily_count = daily_count + 1 WHERE user_id = ?', (user_id,))
    conn.commit()

# --- ДИЗАЙН ---
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;700&family=Cormorant+Garamond:ital,wght@0,400;1,400&display=swap" rel="stylesheet">
<style>
    .stApp {
        background-image: url("https://images.unsplash.com/photo-1511497584788-876760111969?q=80&w=2670&auto=format&fit=crop");
        background-size: cover; background-position: center; background-attachment: fixed;
    }
    .stApp::before {
        content: ""; position: absolute; top: 0; left: 0; width: 100%; height: 100%;
        background: rgba(0, 0, 0, 0.7); z-index: -1;
    }
    h1, h2, h3 { font-family: 'Cinzel', serif !important; text-transform: uppercase; color: #e5c167 !important; text-shadow: 0 0 10px #000; }
    .stTextInput input, .stTextArea textarea {
        background-color: rgba(10, 10, 10, 0.9); color: #e0e0e0; border: 1px solid #5c4a35; font-family: 'Cormorant Garamond', serif;
    }
    .stButton > button {
        background: linear-gradient(180deg, #3e2723 0%, #1a100e 100%);
        color: #e5c167; font-family: 'Cinzel', serif; border: 1px solid #5c4a35; width: 100%; padding: 15px; font-weight: bold;
    }
    #MainMenu, footer, header {visibility: hidden;}
    .limit-card {
        background: rgba(0,0,0,0.6); border: 1px solid #e5c167; padding: 10px; border-radius: 10px; text-align: center; color: #fff; font-family: 'Cinzel', serif; margin-bottom: 20px;
    }
    .paywall { background: rgba(20, 0, 0, 0.9); border: 2px solid red; padding: 40px; border-radius: 15px; text-align: center; }
</style>
""", unsafe_allow_html=True)

# --- ЛОГІКА AI ---
def clean_json_string(text):
    text = text.strip()
    if text.startswith("```json"): text = text.replace("```json", "", 1)
    if text.startswith("```"): text = text.replace("```", "", 1)
    if text.endswith("```"): text = text.replace("```", "", 1)
    return text.strip()

def get_shaman_reading(question):
    # Використовуємо вшитий ключ
    genai.configure(api_key=API_KEY)
    
    target_model = 'gemini-pro'
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                if 'flash' in m.name: target_model = m.name; break
    except Exception as e:
        return {"error": f"Ошибка ключа: {str(e)}"}

    model = genai.GenerativeModel(target_model)
    prompt = f"""
    Ты — древний Шаман. Пользователь спрашивает: '{question}'.
    1. Выбери ОДНУ карту Таро (Старшие Арканы).
    2. Дай толкование на РУССКОМ (макс 3 предложения).
    3. Создай image prompt (Dark Fantasy, Tarot, 8k).
    Верни JSON: {{"card_name": "...", "interpretation": "...", "image_prompt": "..."}}
    """
    try:
        response = model.generate_content(prompt)
        return json.loads(clean_json_string(response.text))
    except Exception as e:
        return {"error": str(e)}

# --- ГОЛОВНИЙ ЕКРАН ---
st.markdown("<h1 style='text-align: center;'>ТЕНИ ДУХОВ</h1>", unsafe_allow_html=True)

query_params = st.query_params
user_id = query_params.get("user_id", "test_user_1")

usage_count, is_premium = get_user_status(user_id)
FREE_LIMIT = 3
remaining = FREE_LIMIT - usage_count

if not is_premium:
    st.markdown(f"""<div class="limit-card">🔮 Энергия на сегодня: {remaining} / {FREE_LIMIT}</div>""", unsafe_allow_html=True)
else:
    st.markdown("""<div class="limit-card">✨ PREMIUM ШАМАН ✨</div>""", unsafe_allow_html=True)

if remaining > 0 or is_premium:
    user_question = st.text_area("", height=100, placeholder="Задай вопрос...")
    
    if st.button("🔥 Бросить кости в огонь 🔥"):
        # Перевірка, чи користувач замінив ключ в коді
        if "ВСТАВ_СЮДИ" in API_KEY:
            st.error("⚠️ Ви забули вставити API Key у файл app.py (рядок 14)!")
        elif not user_question:
            st.warning("Вопрос не задан.")
        else:
            increment_usage(user_id)
            with st.spinner("Духи шепчут..."):
                data = get_shaman_reading(user_question)
                
                if "error" in data:
                    st.error(data['error'])
                else:
                    st.markdown(f"<h2 style='text-align: center; color: #e5c167;'>{data.get('card_name')}</h2>", unsafe_allow_html=True)
                    prompt_enc = urllib.parse.quote(data.get('image_prompt', 'tarot'))
                    seed = random.randint(1, 99999)
                    url = f"https://image.pollinations.ai/prompt/{prompt_enc}?width=600&height=900&seed={seed}&nologo=true&enhance=true"
                    st.image(url, use_container_width=True)
                    st.markdown(f"<div style='background:rgba(0,0,0,0.8);padding:20px;border-left:3px solid gold;'>{data.get('interpretation')}</div>", unsafe_allow_html=True)
                    time.sleep(2)
                    st.rerun()
else:
    st.markdown("""
    <div class="paywall">
        <h2>🌑 Энергия исчерпана</h2>
        <p>Ты задал 3 вопроса сегодня.</p>
    </div>
    """, unsafe_allow_html=True)
    st.button("⭐ Подношение (Скоро)", disabled=True)