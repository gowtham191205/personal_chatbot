from flask import Flask, render_template, request, redirect, url_for, jsonify
import subprocess
import json
import os

app = Flask(__name__)

HISTORY_FILE = "chat_history.json"

# Create empty history file if it doesn't exist
if not os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, "w") as f:
        f.write("[]")

# Function to call ollama with a prompt
def ask_ollama(prompt):
    try:
        result = subprocess.run(
            ["ollama", "run", "gemma:2b"],
            input=prompt.encode(),
            capture_output=True,
            timeout=20
        )
        return result.stdout.decode().strip()
    except subprocess.TimeoutExpired:
        return "❌ Error: Command timed out."
    except Exception as e:
        return f"❌ Error: {e}"

@app.route("/", methods=["GET", "POST"])
def index():
    response = ""
    user_input = ""

    if request.method == "POST":
        user_input = request.form.get("question")
        response = ask_ollama(user_input)

        # Save to history
        try:
            with open(HISTORY_FILE, "r") as f:
                chat_history = json.load(f)
        except json.JSONDecodeError:
            chat_history = []

        chat_history.append({"user": user_input, "bot": response})

        with open(HISTORY_FILE, "w") as f:
            json.dump(chat_history, f)

    return render_template("chat.html", response=response, question=user_input)

@app.route("/history")
def history():
    try:
        with open(HISTORY_FILE, "r") as f:
            chat_history = json.load(f)
    except Exception:
        chat_history = []
    return render_template("history.html", history=chat_history)

@app.route("/clear")
def clear():
    with open(HISTORY_FILE, "w") as f:
        f.write("[]")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
