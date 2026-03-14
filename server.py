from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import sqlite3
import json

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

active_users = {}

DB = "chat.db"


# ---------------- DATABASE ---------------- #

def init_db():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS messages(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        avatar TEXT,
        message TEXT,
        image TEXT,
        timestamp TEXT,
        reactions TEXT,
        seen_by TEXT
    )
    """)

    conn.commit()
    conn.close()


def save_message(msg):

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO messages(username,avatar,message,image,timestamp,reactions,seen_by)
    VALUES(?,?,?,?,?,?,?)
    """, (
        msg["username"],
        msg["avatar"],
        msg["message"],
        msg["image"],
        msg["timestamp"],
        json.dumps(msg["reactions"]),
        json.dumps(msg["seen_by"])
    ))

    conn.commit()

    msg_id = cur.lastrowid

    conn.close()

    return msg_id


def load_messages():

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("SELECT * FROM messages")

    rows = cur.fetchall()

    conn.close()

    messages = []

    for r in rows:
        messages.append({
            "id": r[0],
            "username": r[1],
            "avatar": r[2],
            "message": r[3],
            "image": r[4],
            "timestamp": r[5],
            "reactions": json.loads(r[6]) if r[6] else {},
            "seen_by": json.loads(r[7]) if r[7] else []
        })

    return messages


# ---------------- ROUTES ---------------- #

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():

    file = request.files["file"]
    filename = secure_filename(file.filename)

    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(path)

    return jsonify({"url": "/uploads/" + filename})


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ---------------- SOCKET EVENTS ---------------- #

@socketio.on("join")
def join(data):

    username = data["username"]

    active_users[request.sid] = username

    emit("users_list", list(active_users.values()), broadcast=True)

    history = load_messages()

    emit("chat_history", history)


@socketio.on("disconnect")
def disconnect():

    if request.sid in active_users:
        del active_users[request.sid]

    emit("users_list", list(active_users.values()), broadcast=True)


@socketio.on("typing")
def typing(data):

    emit("typing", data, broadcast=True, include_self=False)


@socketio.on("send_message")
def handle_message(data):

    username = data["username"]
    avatar = data["avatar"]
    message = data.get("message")
    image = data.get("image")

    timestamp = datetime.now().strftime("%H:%M")

    msg = {
        "username": username,
        "avatar": avatar,
        "message": message,
        "image": image,
        "timestamp": timestamp,
        "reactions": {},
        "seen_by": []
    }

    msg_id = save_message(msg)

    msg["id"] = msg_id

    emit("receive_message", msg, broadcast=True)


@socketio.on("react")
def react(data):

    msg_id = data["msg_id"]
    emoji = data["emoji"]
    username = data["username"]

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("SELECT reactions FROM messages WHERE id=?", (msg_id,))
    row = cur.fetchone()

    reactions = json.loads(row[0]) if row and row[0] else {}

    if emoji not in reactions:
        reactions[emoji] = []

    if username not in reactions[emoji]:
        reactions[emoji].append(username)

    cur.execute(
        "UPDATE messages SET reactions=? WHERE id=?",
        (json.dumps(reactions), msg_id)
    )

    conn.commit()
    conn.close()

    emit("reaction_update", {
        "msg_id": msg_id,
        "reactions": reactions
    }, broadcast=True)


# ---------------- RUN SERVER ---------------- #

if __name__ == "__main__":
    init_db()
    print("gchat running...")
    socketio.run(app, host="0.0.0.0", port=8080, debug=True, allow_unsafe_werkzeug=True)
