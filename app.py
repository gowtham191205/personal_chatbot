from flask import Flask, render_template, request, redirect, url_for, session
from flask_cors import CORS
import requests
import json
import traceback
import os

app = Flask(__name__)
CORS(app)
app.secret_key = 'your_secret_key_here'

# ------------------ JSON files ------------------
USER_FILE = "user.json"
HISTORY_FILE = "history.json"
CHAT_HISTORY_FILE = "chat_history.json"

# ------------------ Helper Functions ------------------

def load_json(file_path):
    if not os.path.exists(file_path):
        return []
    with open(file_path, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_json(file_path, data):
    with open(file_path, "w") as f:
        json.dump(data, f, indent=4)

# ------------------ User Functions ------------------

def get_user_by_email(email):
    users = load_json(USER_FILE)
    return next((u for u in users if u["email"] == email), None)

def add_user(email, password, question, answer):
    users = load_json(USER_FILE)
    users.append({
        "email": email,
        "password": password,
        "security_question": question,
        "security_answer": answer
    })
    save_json(USER_FILE, users)

def update_user_password(email, new_password):
    users = load_json(USER_FILE)
    for u in users:
        if u["email"] == email:
            u["password"] = new_password
            break
    save_json(USER_FILE, users)

# ------------------ History Functions ------------------

def add_history(user_email, question, answer):
    history = load_json(HISTORY_FILE)
    history.append({"user_email": user_email, "question": question, "answer": answer})
    save_json(HISTORY_FILE, history)

def get_user_history(user_email):
    history = load_json(HISTORY_FILE)
    return [h for h in history if h["user_email"] == user_email]

def clear_user_history(user_email):
    history = load_json(HISTORY_FILE)
    history = [h for h in history if h["user_email"] != user_email]
    save_json(HISTORY_FILE, history)

# ------------------ Routes ------------------

@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = get_user_by_email(email)
        if user and user["password"] == password:
            session['email'] = email
            return redirect(url_for('chat'))
        else:
            return render_template('login.html', message="Invalid login. Try again.")
    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        question = request.form['security_question']
        answer = request.form['security_answer']

        if get_user_by_email(email):
            return render_template('signup.html', message="User already exists!")
        add_user(email, password, question, answer)
        return redirect(url_for('login'))
    return render_template('signup.html')


@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        user = get_user_by_email(email)
        if user:
            session['reset_email'] = email
            session['security_question'] = user['security_question']
            return redirect(url_for('verify_security_question'))
        else:
            return render_template('forgot_password.html', message="Email not found!")
    return render_template('forgot_password.html')


@app.route('/verify_security_question', methods=['GET', 'POST'])
def verify_security_question():
    if 'reset_email' not in session:
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        answer = request.form['security_answer']
        user = get_user_by_email(session['reset_email'])
        if user and user["security_answer"] == answer:
            return redirect(url_for('reset_password'))
        else:
            return render_template('verify_security_question.html',
                                   question=session['security_question'],
                                   message="Incorrect answer!")
    return render_template('verify_security_question.html', question=session['security_question'])


@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if 'reset_email' not in session:
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        new_password = request.form['password']
        update_user_password(session['reset_email'], new_password)
        session.pop('reset_email', None)
        session.pop('security_question', None)
        return redirect(url_for('login'))

    return render_template('reset_password.html')


@app.route('/chat', methods=['GET', 'POST'])
def chat():
    if 'email' not in session:
        return redirect(url_for('login'))

    question = None
    answer = None

    if request.method == 'POST':
        question = request.form['question']
        try:
            # Call Ollama API
            response = requests.post(
                "http://127.0.0.1:11434/api/generate",
                json={"model": "gemma:2b", "prompt": question},
                stream=True,
                timeout=60
            )

            if response.status_code == 200:
                answer_parts = []
                for line in response.iter_lines():
                    if line:
                        try:
                            json_line = json.loads(line.decode('utf-8'))
                            if "response" in json_line:
                                answer_parts.append(json_line["response"])
                        except json.JSONDecodeError:
                            continue
                answer = "".join(answer_parts) if answer_parts else "No response generated."
            else:
                answer = f"Ollama error: {response.text}"

        except Exception as e:
            answer = f"Unexpected error: {str(e)}\n{traceback.format_exc()}"

        # Save chat to JSON
        add_history(session['email'], question, answer)

    return render_template('chat.html', question=question, answer=answer)


@app.route('/history')
def history():
    if 'email' not in session:
        return redirect(url_for('login'))

    user_history = get_user_history(session['email'])
    return render_template('history.html', history=user_history)


@app.route('/clear_history')
def clear_history():
    if 'email' not in session:
        return redirect(url_for('login'))

    clear_user_history(session['email'])
    return redirect(url_for('history'))


@app.route('/logout')
def logout():
    session.pop('email', None)
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(debug=True)
