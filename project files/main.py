import streamlit as st
import fastapi
from google.oauth2 import id_token
from google_auth_oauthlib.flow import Flow
import google.auth.transport.requests
import os
from ibm_watsonx_ai import Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
import re
import random
import json
import sqlite3
import datetime

# Page config - must be first Streamlit command
st.set_page_config(
    page_title="EduTutor AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Allow insecure transport (http:// instead of https:// for local dev)
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

CLIENT_SECRETS_FILE = "123.json"
REDIRECT_URI = "http://localhost:8501/"

try:
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=[
            "openid",
            "https://www.googleapis.com/auth/userinfo.email",
            "https://www.googleapis.com/auth/userinfo.profile"
        ],
        redirect_uri=REDIRECT_URI
    )
    oauth_available = True
except Exception as e:
    oauth_available = False

# -----------------------
# Enhanced Custom CSS Styling
# -----------------------
def inject_custom_css():
    st.markdown("""
    <style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');
    
    /* Main styling */
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #e4e8f0 100%);
        font-family: 'Inter', sans-serif;
        min-height: 100vh;
        color: #1a202c;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* App title styling */
    .app-title {
        font-family: 'Inter', sans-serif;
        font-size: 4.5rem;
        font-weight: 900;
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        margin-bottom: 1rem;
        text-shadow: 0 4px 12px rgba(79, 70, 229, 0.2);
        animation: float 6s ease-in-out infinite;
    }
    
    @keyframes float {
        0% { transform: translateY(0px); }
        50% { transform: translateY(-10px); }
        100% { transform: translateY(0px); }
    }
    
   
    
    .login-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 25px 50px rgba(0, 0, 0, 0.12);
    }
    
    .login-card::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: linear-gradient(45deg, transparent, rgba(79, 70, 229, 0.05), transparent);
        transform: rotate(45deg);
        animation: shimmer 3s infinite;
    }
    
    @keyframes shimmer {
        0% { transform: translateX(-100%) translateY(-100%) rotate(45deg); }
        100% { transform: translateX(100%) translateY(100%) rotate(45deg); }
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #1a202c;
        font-weight: 700;
        text-shadow: 1px 1px 3px rgba(0,0,0,0.05);
        font-family: 'Inter', sans-serif;
    }
    
    /* Enhanced Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        color: white;
        border-radius: 16px;
        border: none;
        padding: 16px 32px;
        font-weight: 600;
        font-size: 16px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 10px 25px rgba(79, 70, 229, 0.25);
        text-transform: uppercase;
        letter-spacing: 0.5px;
        position: relative;
        overflow: hidden;
        font-family: 'Inter', sans-serif;
    }
    
    .stButton > button::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
        transition: left 0.5s;
    }
    
    .stButton > button:hover::before {
        left: 100%;
    }
    
    .stButton > button:hover {
        transform: translateY(-3px);
        box-shadow: 0 15px 35px rgba(79, 70, 229, 0.35);
        background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 100%);
    }
    
    /* Enhanced Radio buttons */
    .stRadio > div {
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        padding: 24px;
        border-radius: 20px;
        border: 1px solid rgba(226, 232, 240, 0.8);
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.06);
        margin-bottom: 20px;
        transition: all 0.3s ease;
    }
    
    .stRadio > div:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.1);
        border-color: rgba(79, 70, 229, 0.3);
    }
    
    /* Progress bars */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #4f46e5 0%, #7c3aed 100%);
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(79, 70, 229, 0.3);
    }
    
    /* Enhanced message boxes */
    .stSuccess {
        background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
        color: #065f46;
        border-radius: 16px;
        padding: 20px;
        border-left: 5px solid #10b981;
        box-shadow: 0 8px 25px rgba(16, 185, 129, 0.15);
        backdrop-filter: blur(10px);
    }
    
    .stError {
        background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
        color: #991b1b;
        border-radius: 16px;
        padding: 20px;
        border-left: 5px solid #ef4444;
        box-shadow: 0 8px 25px rgba(239, 68, 68, 0.15);
        backdrop-filter: blur(10px);
    }
    
    .stInfo {
        background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
        color: #1e40af;
        border-radius: 16px;
        padding: 20px;
        border-left: 5px solid #3b82f6;
        box-shadow: 0 8px 25px rgba(59, 130, 246, 0.15);
        backdrop-filter: blur(10px);
    }
    
    /* Enhanced Quiz cards */
    .quiz-card {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(20px);
        padding: 30px;
        border-radius: 24px;
        box-shadow: 0 15px 35px rgba(0, 0, 0, 0.08);
        margin-bottom: 25px;
        border-left: 5px solid #4f46e5;
        border: 1px solid rgba(255, 255, 255, 0.2);
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .quiz-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(79, 70, 229, 0.08), transparent);
        transition: left 0.6s;
    }
    
    .quiz-card:hover::before {
        left: 100%;
    }
    
    .quiz-card:hover {
        transform: translateY(-8px);
        box-shadow: 0 25px 50px rgba(0, 0, 0, 0.12);
    }
    
    /* Enhanced Metrics */
    .stMetric {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(20px);
        padding: 24px;
        border-radius: 20px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.08);
        border-left: 5px solid #4f46e5;
        border: 1px solid rgba(255, 255, 255, 0.2);
        transition: transform 0.3s ease;
    }
    
    .stMetric:hover {
        transform: translateY(-5px);
    }
    
    /* Enhanced Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(255, 255, 255, 0.5);
        border-radius: 16px;
        padding: 6px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
    }
    
    .stTabs [data-baseweb="tab"] {
        background: rgba(255, 255, 255, 0.7);
        border-radius: 12px;
        padding: 14px 24px;
        font-weight: 600;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        backdrop-filter: blur(10px);
        font-family: 'Inter', sans-serif;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        color: white;
        box-shadow: 0 5px 15px rgba(79, 70, 229, 0.3);
    }
    
    /* Enhanced Text input */
    .stTextInput input {
        border-radius: 16px;
        padding: 16px 20px;
        border: 2px solid rgba(226, 232, 240, 0.8);
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
        font-size: 16px;
        font-family: 'Inter', sans-serif;
    }
    
    .stTextInput input:focus {
        border-color: #4f46e5;
        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.15);
        transform: scale(1.02);
    }
    
    /* Enhanced Select box */
    .stSelectbox [data-baseweb="select"] {
        border-radius: 16px;
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        border: 2px solid rgba(226, 232, 240, 0.8);
    }
    
    /* Enhanced Sidebar */
    .css-1d391kg {
        background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
    }
    
    /* Welcome message styling */
    .welcome-message {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(20px);
        border-radius: 20px;
        padding: 24px;
        margin-bottom: 24px;
        border-left: 5px solid #10b981;
        box-shadow: 0 10px 30px rgba(16, 185, 129, 0.15);
    }
    
    /* Dashboard title styling */
    .dashboard-title {
        font-size: 2.8rem;
        font-weight: 800;
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        margin-bottom: 2.5rem;
        font-family: 'Inter', sans-serif;
    }
    
    /* Floating animation for elements */
    @keyframes float {
        0% { transform: translateY(0px); }
        50% { transform: translateY(-10px); }
        100% { transform: translateY(0px); }
    }
    
    .balloon-animation {
        animation: float 3s ease-in-out infinite;
    }
    
    /* Pulse animation for important buttons */
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(79, 70, 229, 0.7); }
        70% { box-shadow: 0 0 0 10px rgba(79, 70, 229, 0); }
        100% { box-shadow: 0 0 0 0 rgba(79, 70, 229, 0); }
    }
    
    .pulse-button {
        animation: pulse 2s infinite;
    }

    /* Clean container for better spacing */
    .clean-container {
        max-width: 1200px;
        margin: 0 auto;
        padding: 2.5rem;
    }

    /* Error message styling */
    .error-notice {
        background: rgba(254, 240, 138, 0.3);
        border: 1px solid #f59e0b;
        border-radius: 12px;
        padding: 16px;
        margin: 12px 0;
        color: #92400e;
        font-weight: 500;
        font-family: 'Inter', sans-serif;
    }
    
    /* Modern card hover effect */
    .modern-card {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .modern-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
    }
    
    /* Modern button styles */
    .modern-button {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 14px 28px;
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        color: white;
        border-radius: 16px;
        font-weight: 600;
        font-size: 16px;
        border: none;
        cursor: pointer;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 10px 25px rgba(79, 70, 229, 0.25);
        font-family: 'Inter', sans-serif;
    }
    
    .modern-button:hover {
        transform: translateY(-3px);
        box-shadow: 0 15px 35px rgba(79, 70, 229, 0.35);
        background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 100%);
    }
    
    /* Modern gradient text */
    .gradient-text {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    /* Modern input field */
    .modern-input {
        border-radius: 16px;
        padding: 16px 20px;
        border: 2px solid rgba(226, 232, 240, 0.8);
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
        font-size: 16px;
        font-family: 'Inter', sans-serif;
        width: 100%;
    }
    
    .modern-input:focus {
        border-color: #4f46e5;
        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.15);
        outline: none;
        transform: scale(1.02);
    }
    </style>
    """, unsafe_allow_html=True)

# Initialize custom CSS
inject_custom_css()

# -----------------------
# Database Setup
# -----------------------
def init_db():
    try:
        conn = sqlite3.connect('quiz_app.db')
        c = conn.cursor()
        
        # Create students table
        c.execute('''CREATE TABLE IF NOT EXISTS students
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      name TEXT NOT NULL,
                      email TEXT UNIQUE NOT NULL,
                      role TEXT NOT NULL,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        # Create quiz_results table
        c.execute('''CREATE TABLE IF NOT EXISTS quiz_results
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      student_email TEXT NOT NULL,
                      course TEXT NOT NULL,
                      score INTEGER NOT NULL,
                      total_questions INTEGER NOT NULL,
                      percentage REAL NOT NULL,
                      completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                      FOREIGN KEY (student_email) REFERENCES students (email))''')
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error(f"Database initialization failed: {e}")
        return False

# Initialize database
db_initialized = init_db()

def safe_db_operation(operation, *args):
    """Safely execute database operations with error handling"""
    try:
        conn = sqlite3.connect('quiz_app.db')
        c = conn.cursor()
        result = operation(c, *args)
        conn.commit()
        conn.close()
        return result
    except Exception as e:
        st.error(f"Database operation failed: {e}")
        return None

def save_student_info(name, email, role):
    def operation(cursor, name, email, role):
        cursor.execute('''INSERT OR IGNORE INTO students (name, email, role) 
                         VALUES (?, ?, ?)''', (name, email, role))
        return True
    return safe_db_operation(operation, name, email, role)

def save_quiz_result(student_email, course, score, total_questions, percentage):
    def operation(cursor, student_email, course, score, total_questions, percentage):
        cursor.execute('''INSERT INTO quiz_results (student_email, course, score, total_questions, percentage)
                         VALUES (?, ?, ?, ?, ?)''', 
                         (student_email, course, score, total_questions, percentage))
        return True
    return safe_db_operation(operation, student_email, course, score, total_questions, percentage)

def get_all_quiz_results():
    def operation(cursor):
        cursor.execute('''SELECT s.name, s.email, q.course, q.score, q.total_questions, q.percentage, q.completed_at
                         FROM quiz_results q
                         JOIN students s ON q.student_email = s.email
                         ORDER BY q.completed_at DESC''')
        return cursor.fetchall()
    return safe_db_operation(operation) or []

def get_students_with_attempts():
    def operation(cursor):
        cursor.execute('''SELECT DISTINCT s.name, s.email, s.created_at
                         FROM students s
                         JOIN quiz_results q ON s.email = q.student_email
                         ORDER BY s.name''')
        return cursor.fetchall()
    return safe_db_operation(operation) or []

# -----------------------
# IBM Watson Credentials
# -----------------------
api_key = "DKyFo4JmRJ9TfOqVpoZxKGv8OHS0phJUnzm-CMXAkv4r"
watson_url = "https://us-south.ml.cloud.ibm.com"
project_id = "c483bd39-8fec-4519-b6a5-2d877fbdac81"

# Initialize credentials
try:
    credentials = Credentials(
        api_key=api_key,
        url=watson_url
    )
    ai_available = True
except Exception as e:
    ai_available = False

# -----------------------
# Local Question Bank (Fallback)
# -----------------------
def get_local_question_bank():
    return {
        "general knowledge": [
            {
                "question": "What is the capital of France?",
                "options": {"A": "London", "B": "Paris", "C": "Berlin", "D": "Madrid"},
                "correct_answer": "B"
            },
            {
                "question": "Which planet is known as the Red Planet?",
                "options": {"A": "Venus", "B": "Mars", "C": "Jupiter", "D": "Saturn"},
                "correct_answer": "B"
            },
            {
                "question": "What is the largest mammal in the world?",
                "options": {"A": "Elephant", "B": "Blue Whale", "C": "Giraffe", "D": "Polar Bear"},
                "correct_answer": "B"
            },
            {
                "question": "How many continents are there on Earth?",
                "options": {"A": "5", "B": "6", "C": "7", "D": "8"},
                "correct_answer": "C"
            }
        ],
        "science": [
            {
                "question": "What is the chemical symbol for gold?",
                "options": {"A": "Go", "B": "Gd", "C": "Au", "D": "Ag"},
                "correct_answer": "C"
            },
            {
                "question": "What is H2O?",
                "options": {"A": "Oxygen", "B": "Hydrogen", "C": "Water", "D": "Carbon dioxide"},
                "correct_answer": "C"
            },
            {
                "question": "Which gas do plants absorb from the atmosphere?",
                "options": {"A": "Oxygen", "B": "Nitrogen", "C": "Carbon Dioxide", "D": "Hydrogen"},
                "correct_answer": "C"
            }
        ],
        "history": [
            {
                "question": "In which year did World War II end?",
                "options": {"A": "1943", "B": "1945", "C": "1947", "D": "1950"},
                "correct_answer": "B"
            },
            {
                "question": "Who was the first President of the United States?",
                "options": {"A": "Thomas Jefferson", "B": "John Adams", "C": "George Washington", "D": "Abraham Lincoln"},
                "correct_answer": "C"
            }
        ],
        "math": [
            {
                "question": "What is 7 × 8?",
                "options": {"A": "54", "B": "56", "C": "58", "D": "60"},
                "correct_answer": "B"
            },
            {
                "question": "What is the square root of 64?",
                "options": {"A": "6", "B": "7", "C": "8", "D": "9"},
                "correct_answer": "C"
            }
        ],
        "technology": [
            {
                "question": "What does CPU stand for?",
                "options": {"A": "Central Processing Unit", "B": "Computer Personal Unit", "C": "Central Processor Unit", "D": "Central Program Unit"},
                "correct_answer": "A"
            },
            {
                "question": "Who founded Microsoft?",
                "options": {"A": "Steve Jobs", "B": "Bill Gates", "C": "Mark Zuckerberg", "D": "Jeff Bezos"},
                "correct_answer": "B"
            }
        ]
    }

def get_local_question(topic):
    """Get a random question from local question bank"""
    try:
        question_bank = get_local_question_bank()
        
        # Find questions for the topic or use general knowledge as fallback
        questions = question_bank.get(topic.lower(), question_bank["general knowledge"])
        
        # If topic not found but similar topics exist
        if not questions:
            for key in question_bank.keys():
                if topic.lower() in key:
                    questions = question_bank[key]
                    break
            else:
                questions = question_bank["general knowledge"]
        
        return random.choice(questions)
    except Exception as e:
        # Return a safe default question if all else fails
        return {
            "question": "What is 2 + 2?",
            "options": {"A": "3", "B": "4", "C": "5", "D": "6"},
            "correct_answer": "B"
        }

# -----------------------
# AI Question Generator
# -----------------------
def generate_ai_question(topic="general knowledge"):
    """Generate question using IBM Watson AI"""
    if not ai_available:
        return get_local_question(topic)
    
    prompt_text = f"""Create an interesting multiple-choice quiz question about {topic}. 
    Provide exactly 4 options labeled A, B, C, D.
    Clearly indicate the correct answer.
    
    Format your response exactly like this:
    QUESTION: [Your question here]
    A) [Option A]
    B) [Option B] 
    C) [Option C]
    D) [Option D]
    ANSWER: [Letter of correct answer]
    
    Make the question educational and fun!"""

    try:
        model = ModelInference(
            model_id="ibm/granite-3-3-8b-instruct",
            credentials=credentials,
            project_id=project_id,
            params={
                GenParams.MAX_NEW_TOKENS: 350,
                GenParams.TEMPERATURE: 0.8,
                GenParams.TOP_P: 0.9,
            }
        )

        response = model.generate(prompt=prompt_text)
        
        # Extract generated text from response
        if isinstance(response, dict) and 'results' in response and response['results']:
            result = response['results'][0]
            if 'generated_text' in result and result['generated_text'].strip():
                return result['generated_text']
        
        # If AI returns empty response, use local question
        return get_local_question(topic)
        
    except Exception as e:
        return get_local_question(topic)

def parse_question_response(response_text):
    """Parse the AI response to extract question, options, and correct answer"""
    try:
        # If response is from local question bank (already parsed)
        if isinstance(response_text, dict):
            return response_text
            
        # If response is text from AI, parse it
        if not response_text or "Error" in response_text:
            return get_local_question("general knowledge")
        
        # Extract question
        question_match = re.search(r'(?:QUESTION|Question)[:\s]*(.*?)(?=\n[A-D][\)\.]|\nANSWER|$)', response_text, re.IGNORECASE | re.DOTALL)
        question = question_match.group(1).strip() if question_match else "Interesting question about the topic"
        
        # Extract options
        options = {}
        option_matches = re.findall(r'([A-D])[\)\.]\s*(.*?)(?=\n[A-D][\)\.]|\nANSWER|$)', response_text, re.IGNORECASE)
        
        for letter, text in option_matches:
            options[letter.upper()] = text.strip()
        
        # Fill any missing options
        for letter in ['A', 'B', 'C', 'D']:
            if letter not in options:
                options[letter] = f"Option {letter}"
        
        # Extract correct answer
        correct_match = re.search(r'ANSWER[:\s]*([A-D])', response_text, re.IGNORECASE)
        correct_answer = correct_match.group(1).upper() if correct_match else 'A'
        
        return {
            'question': question,
            'options': options,
            'correct_answer': correct_answer
        }
        
    except Exception as e:
        return get_local_question("general knowledge")

# -----------------------
# Quiz Functions
# -----------------------
def show_quiz_section():
    st.markdown('<div class="clean-container">', unsafe_allow_html=True)
    st.markdown('<h2 class="dashboard-title">🧠 AI Quiz Generator</h2>', unsafe_allow_html=True)
    st.markdown("Generate fun and educational quiz questions using AI!")
    
    # Initialize session state for quiz
    quiz_states = [
        'current_question', 'user_answer', 'show_result', 'score', 
        'total_questions', 'quiz_started', 'quiz_completed', 'questions_answered'
    ]
    
    for state in quiz_states:
        if state not in st.session_state:
            if state in ['score', 'total_questions', 'questions_answered']:
                st.session_state[state] = 0
            elif state in ['quiz_started', 'quiz_completed', 'show_result']:
                st.session_state[state] = False
            else:
                st.session_state[state] = None
    
    # Start quiz button
    if not st.session_state.quiz_started and not st.session_state.quiz_completed:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("📝 Take a Quiz", type="primary", use_container_width=True):
                st.session_state.quiz_started = True
                st.session_state.score = 0
                st.session_state.total_questions = 0
                st.session_state.questions_answered = 0
                st.rerun()
    
    # Quiz in progress
    if st.session_state.quiz_started and not st.session_state.quiz_completed:
        # Topic selection
        topics = list(get_local_question_bank().keys())
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            selected_topic = st.selectbox(
                "Choose a topic:",
                topics,
                index=0
            )
        
        # Generate question if needed
        if st.session_state.current_question is None:
            with st.spinner("🔮 Generating a magical question for you..."):
                if ai_available:
                    raw_question = generate_ai_question(selected_topic)
                else:
                    raw_question = get_local_question(selected_topic)
                
                st.session_state.current_question = parse_question_response(raw_question)
                st.session_state.user_answer = None
                st.session_state.show_result = False
        
        # Display current question
        if st.session_state.current_question:
            question_data = st.session_state.current_question
            st.markdown("---")
            
            # Question card
            st.markdown(f'<div class="quiz-card">', unsafe_allow_html=True)
            st.subheader(f"📝 Question {st.session_state.questions_answered + 1}/10")
            st.markdown(f"**{question_data['question']}**")
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Display options as styled buttons
            options = question_data['options']
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button(f"A: {options['A']}", key="option_a", use_container_width=True):
                    st.session_state.user_answer = 'A'
                    st.session_state.show_result = True
                    st.rerun()
                if st.button(f"B: {options['B']}", key="option_b", use_container_width=True):
                    st.session_state.user_answer = 'B'
                    st.session_state.show_result = True
                    st.rerun()
            
            with col2:
                if st.button(f"C: {options['C']}", key="option_c", use_container_width=True):
                    st.session_state.user_answer = 'C'
                    st.session_state.show_result = True
                    st.rerun()
                if st.button(f"D: {options['D']}", key="option_d", use_container_width=True):
                    st.session_state.user_answer = 'D'
                    st.session_state.show_result = True
                    st.rerun()
            
            # Show result if user has answered
            if st.session_state.show_result and st.session_state.user_answer:
                correct_answer = question_data['correct_answer']
                user_answer = st.session_state.user_answer
                
                st.markdown("---")
                if user_answer == correct_answer:
                    st.success("✅ Correct! Well done! 🌟")
                    st.session_state.score += 1
                else:
                    st.error(f"❌ Incorrect. The correct answer is {correct_answer}: {options[correct_answer]}")
                
                st.session_state.total_questions += 1
                st.session_state.questions_answered += 1
                
                # Check if quiz is completed
                if st.session_state.questions_answered >= 10:
                    st.session_state.quiz_completed = True
                    st.session_state.quiz_started = False
                    # Save the quiz result to database
                    percentage = (st.session_state.score/10)*100
                    if 'user' in st.session_state:
                        save_quiz_result(
                            st.session_state.user['email'],
                            selected_topic,
                            st.session_state.score,
                            10,
                            percentage
                        )
                    st.rerun()
                else:
                    # Next question button
                    col1, col2, col3 = st.columns([1, 2, 1])
                    with col2:
                        if st.button("Next Question →", use_container_width=True):
                            st.session_state.current_question = None
                            st.session_state.user_answer = None
                            st.session_state.show_result = False
                            st.rerun()
    
    # Quiz completed
    if st.session_state.quiz_completed:
        st.balloons()
        st.success("🎉 Quiz Completed!")
        
        # Results card
        st.markdown('<div class="quiz-card">', unsafe_allow_html=True)
        st.subheader("📊 Your Results:")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Score", f"{st.session_state.score}/10")
        with col2:
            st.metric("Percentage", f"{(st.session_state.score/10)*100:.1f}%")
        st.markdown('</div>', unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("🏠 Back to Dashboard", use_container_width=True):
                st.session_state.quiz_completed = False
                st.session_state.current_question = None
                st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)

# -----------------------
# Teacher Dashboard
# -----------------------
def show_teacher_dashboard():
    st.markdown('<div class="clean-container">', unsafe_allow_html=True)
    st.markdown('<h3 class="dashboard-title">👨‍🏫 Teacher Dashboard</h3>', unsafe_allow_html=True)
    
    # Tabs for different views
    tab1, tab2 = st.tabs(["📊 Student Results", "👥 Student List"])
    
    with tab1:
        st.write("### All Quiz Results")
        results = get_all_quiz_results()
        
        if results:
            for i, result in enumerate(results):
                name, email, course, score, total, percentage, completed_at = result
                
                # Result card
                st.markdown('<div class="quiz-card">', unsafe_allow_html=True)
                col1, col2 = st.columns([2, 1])
                with col1:
                    st.write(f"**Student**: {name} ({email})")
                    st.write(f"**Course**: {course.title()}")
                    st.write(f"**Completed**: {completed_at}")
                with col2:
                    st.metric("Score", f"{score}/{total}")
                    st.metric("Percentage", f"{percentage:.1f}%")
                
                st.progress(percentage/100)
                st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.info("📝 No quiz results available yet.")
    
    with tab2:
        st.write("### Students Who Attempted Quizzes")
        students = get_students_with_attempts()
        
        if students:
            for i, student in enumerate(students):
                name, email, created_at = student
                
                # Student card
                st.markdown('<div class="quiz-card">', unsafe_allow_html=True)
                col1, col2 = st.columns([2, 1])
                with col1:
                    st.write(f"**Name**: {name}")
                    st.write(f"**Email**: {email}")
                with col2:
                    st.write(f"**Registered**: {created_at}")
                st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.info("👥 No students have attempted quizzes yet.")
    
    st.markdown('</div>', unsafe_allow_html=True)

# -----------------------
# Authentication Functions
# -----------------------
def handle_oauth_callback():
    """Handle OAuth callback with proper error handling"""
    try:
        query_params = st.query_params
        if "code" in query_params and oauth_available:
            # Fetch token using the authorization response
            auth_response = f"{REDIRECT_URI}?code={query_params['code']}"
            if "state" in query_params:
                auth_response += f"&state={query_params['state']}"

            flow.fetch_token(authorization_response=auth_response)
            creds = flow.credentials

            # Verify ID token
            id_info = id_token.verify_oauth2_token(
                creds.id_token,
                google.auth.transport.requests.Request(),
                flow.client_config["client_id"],
                clock_skew_in_seconds=10
            )

            st.session_state.user = id_info
            st.session_state.role = "Student"
            
            # Save student info to database
            save_student_info(id_info['name'], id_info['email'], "Student")
            
            st.query_params.clear()
            return True
        return False
    except Exception as e:
        st.error(f"Authentication failed: {e}")
        return False

def show_login_page():
    """Display clean login page"""
    st.markdown('<div class="clean-container">', unsafe_allow_html=True)
    
    # App title
    st.markdown('<h1 class="app-title">🎓 EduTutor AI</h1>', unsafe_allow_html=True)
    st.markdown('<h2 style="text-align: center; color: #1a202c; margin-bottom: 2rem; font-weight: 600;">🔐 Welcome to Your Learning Journey</h2>', unsafe_allow_html=True)
    
    # Login card container
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        
        choice = st.radio("Choose your login type:", ["Student", "Teacher"], horizontal=True)

        if choice == "Student":
            if not oauth_available:
                st.markdown('<div class="error-notice">⚠️ Google OAuth is not configured. Please check your credentials file.</div>', unsafe_allow_html=True)
                
            # Check for OAuth callback
            if handle_oauth_callback():
                st.rerun()
                
            if oauth_available:
                auth_url, _ = flow.authorization_url(prompt="consent")
                st.markdown(f'''
                <div style="text-align: center; margin: 2rem 0;">
    <a href="{auth_url}" class="modern-button" 
       style="text-decoration: none; display: inline-block; color: black;">
        🌐 Login with Google
    </a>
</div>

                ''', unsafe_allow_html=True)
            else:
                st.info("Demo Mode: OAuth not configured. Contact administrator.")

        elif choice == "Teacher":
            st.markdown('<h3 style="text-align: center; color: #1a202c; margin: 1.5rem 0; font-weight: 600;">👨‍🏫 Teacher Login</h3>', unsafe_allow_html=True)
            
            with st.form("teacher_login"):
                email = st.text_input("📧 Email Address", placeholder="Enter your email")
                password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
                submitted = st.form_submit_button("🚀 Login as Teacher", use_container_width=True)
                
                if submitted:
                    # Example: Simple hardcoded check (replace with DB lookup)
                    if email == "teacher@example.com" and password == "1234":
                        st.session_state.user = {"name": "Teacher", "email": email}
                        st.session_state.role = "Teacher"
                        
                        # Save teacher info to database
                        save_student_info("Teacher", email, "Teacher")
                        
                        st.rerun()
                    else:
                        st.error("❌ Invalid teacher credentials! Please try again.")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

# -----------------------
# Main App
# -----------------------
def main():
    # Check if required components are available
    if not db_initialized:
        st.error("⚠️ Database initialization failed. Some features may not work properly.")
    
    # Initialize session state
    if "flow" not in st.session_state and oauth_available:
        st.session_state.flow = flow
    
    if "user" not in st.session_state:
        show_login_page()
    else:
        # User is logged in - show dashboard
        st.markdown('<div class="clean-container">', unsafe_allow_html=True)
        
        # Welcome message
        st.markdown('<div class="welcome-message">', unsafe_allow_html=True)
        st.success(f"✅ Welcome back, **{st.session_state.user['name']}**! ({st.session_state.role})")
        col1, col2 = st.columns([3, 1])
        with col1:
            st.write(f"📧 **Email**: {st.session_state.user['email']}")
        with col2:
            if st.button("🚪 Logout", use_container_width=True):
                # Clear all session state variables
                session_keys = list(st.session_state.keys())
                for key in session_keys:
                    del st.session_state[key]
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Dashboard for students
        if st.session_state.role == "Student":
            st.markdown('<h2 class="dashboard-title">🎓 Student Dashboard</h2>', unsafe_allow_html=True)
            
            # Show previous quiz results if any
            st.write("### 📈 Your Quiz History")
            results = get_all_quiz_results()
            user_results = [r for r in results if r[1] == st.session_state.user['email']]
            
            if user_results:
                for i, result in enumerate(user_results[:5]):  # Show only last 5 results
                    name, email, course, score, total, percentage, completed_at = result
                    
                    # Result card
                    st.markdown('<div class="quiz-card">', unsafe_allow_html=True)
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        st.write(f"**📚 Course**: {course.title()}")
                        st.write(f"**📅 Completed**: {completed_at}")
                    with col2:
                        st.metric("Score", f"{score}/{total}")
                        st.metric("Percentage", f"{percentage:.1f}%")
                    
                    st.progress(percentage/100)
                    st.markdown('</div>', unsafe_allow_html=True)
                
                if len(user_results) > 5:
                    st.info(f"Showing last 5 results. You have {len(user_results)} total attempts.")
            else:
                st.info("📝 You haven't completed any quizzes yet. Start your learning journey now!")
            
            # Show quiz section
            show_quiz_section()
        
        # Dashboard for teachers
        elif st.session_state.role == "Teacher":
            show_teacher_dashboard()
        
        st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()