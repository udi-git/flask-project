import sqlite3
import requests
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)

DISCORD_WEBHOOK_URL = 'https://discord.com/api/webhooks/1511352183508176979/Z08YFjddEcZJLd6ZQiWRhZrmmAVWLWY2v74G52A34BSt5cblLFNncIHwHpFNCG8kQejF'

def connect_db():
    conn = sqlite3.connect('database.db')
    return conn

def init_db():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages(
                id INTEGER PRIMARY KEY,
                content TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
    conn.commit()
    conn.close()


def save_message_db(message):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO messages (content) VALUES (?)', (message,))
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

#-----------------------
#Endpoint1 - input text
#-----------------------
@app.route('/input_text', methods = ['POST'])
def input_text():
    incoming_data = request.get_json()

    if incoming_data is None or 'content' not in incoming_data:
        return jsonify({'message': 'No content provided',}), 400

    user_message = incoming_data['content']

    if not user_message.strip():
        return jsonify({'message': 'Message cannot be empty',}), 400

    local_endpoint_2_url = 'http://127.0.0.1:5000/discord_integration'
    try:
        requests.post(local_endpoint_2_url, json={"content": user_message})
    except requests.exceptions.RequestException as e:
        return jsonify({'message': f'Failed to connect to Endpoint 2: {e}'}), 500

    return jsonify({'status': 'success', 'message': 'Input validated and sent to Endpoint 2'}), 200

#--------------------------------
#Endpoint 2- Discord Integration
#--------------------------------
@app.route('/discord_integration', methods=['POST'])
def discord_integration():
    incoming_data = request.get_json()
    user_message = incoming_data['content']

    payload = {"content": user_message}
    try:
        requests.post(DISCORD_WEBHOOK_URL, json=payload)
    except requests.exceptions.RequestException as e:
        print(f"Failed to post message to Discord server: {e}")

    save_message_db(user_message)

    print(f"Message sent to Discord: {user_message}")
    return jsonify({'status': 'success', 'message': 'Message sent and saved'}), 201

#-------------------------------
#Endpoint 3 - Message Retrieval
#-------------------------------
@app.route('/get_messages', methods = ['GET'])
def get_messages():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content FROM messages WHERE timestamp >= datetime('now', '-30 minutes')")
    messages = cursor.fetchall()
    conn.close()

    messages_list = []
    for message in messages:
        messages_list.append({'id': message[0], 'content': message[1]})

    return jsonify({'messages': messages_list}), 200


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
