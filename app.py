from flask import Flask, render_template, request, jsonify
from input_processor import process_input, run_agent
from rag import search_rag

# ✅ STORAGE IMPORTS
from storage import save_agent, get_all_agents, add_chat, get_chat_history

# ✅ NEW IMPORTS (ADD-ON)
import os
import json
import boto3
import tempfile

s3 = boto3.client('s3')
BUCKET_NAME = "ai-agent-storage-naveens"
from file_processor import extract_text
from multi_agent import create_multi_agents
from rag import add_to_rag

app = Flask(__name__)

# ----------------------------
# GLOBAL STORAGE (OPTIONAL)
# ----------------------------
agents = []   # (kept, but not used)

# ----------------------------
# FILE UPLOAD CONFIG (ADD-ON)
# ----------------------------
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ----------------------------
# HOME PAGE
# ----------------------------
@app.route("/")
def home():
    return render_template("index.html")

# ----------------------------
# CREATE AGENT
# ----------------------------
@app.route("/create-agent", methods=["POST"])
def create_agent():
    data = request.json
    user_input = data.get("input")

    if not user_input:
        return jsonify({"error": "No input provided"}), 400

    # Generate agent
    agent = process_input(user_input)

    if "error" in agent:
        return jsonify(agent)

    # Save agent
    save_agent(agent)

    # Get all agents
    all_agents = get_all_agents()

    return jsonify({
        "agent": agent,
        "all_agents": all_agents
    })

# ----------------------------
# GET ALL AGENTS
# ----------------------------
@app.route("/agents", methods=["GET"])
def get_agents():
    return jsonify(get_all_agents())

# ----------------------------
# CHAT WITH AGENT (OPTIMIZED)
# ----------------------------
@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    agent = data.get("agent")
    message = data.get("message")

    if not agent or not message:
        return jsonify({"error": "Missing agent or message"}), 400

    try:
        agent_name = agent.get("name")

        # Save user message
        add_chat(agent_name, "user", message)

        # Get chat history
        history = get_chat_history(agent_name)

        # 🔥 OPTIMIZATION: Limit history
        history = history[-5:]

        # Build conversation
        conversation = ""
        for chat in history:
            conversation += f"{chat['role'].capitalize()}: {chat['message']}\n"

        prompt = f"""
You are {agent.get('name')}

Role: {agent.get('role')}
Tone: {agent.get('tone')}
Instructions: {agent.get('instructions')}

Conversation:
{conversation}

Reply briefly and clearly.
"""

        agents = create_multi_agents(message)

        final_response = ""

        for a in agents:
            sub_prompt = f"""
        Agent: {a['name']}
        Role: {a['role']}

        User Query:
        {message}

        Previous Output:
        {final_response}
        """

            result = run_agent(a, sub_prompt)
            final_response += "\n" + result

        response = final_response
        # Save agent reply
        add_chat(agent_name, "agent", response)

        return jsonify({"response": response})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =========================================================
# 🔥 NEW FEATURE: FILE UPLOAD + DOCUMENT MEMORY
# =========================================================
@app.route("/upload", methods=["POST"])
def upload_file():
    file = request.files.get("file")
    agent = request.form.get("agent")

    if not file or not agent:
        return jsonify({"error": "Missing file or agent"}), 400

    try:
        agent = json.loads(agent)
        agent_name = agent.get("name")

        # Save file
        file_key = f"{agent_name}/{file.filename}"

        s3.upload_fileobj(
        file,
        BUCKET_NAME,
        file_key
    )

        file_url = f"https://{BUCKET_NAME}.s3.amazonaws.com/{file_key}"

        # Extract text
        with tempfile.NamedTemporaryFile(delete=False) as temp:
            s3.download_fileobj(BUCKET_NAME, file_key, temp)
            temp_path = temp.name

            from rag import add_to_rag   # at top

            add_to_rag(extracted_text)

        # 🔥 Add document into chat memory
        add_chat(agent_name, "user", extracted_text)

        # Get updated history
        history = get_chat_history(agent_name)
        history = history[-5:]

        conversation = ""
        for chat in history:
            conversation += f"{chat['role'].capitalize()}: {chat['message']}\n"

        prompt = f"""
You are {agent.get('name')}

Role: {agent.get('role')}
Tone: {agent.get('tone')}
Instructions: {agent.get('instructions')}

Conversation:
{conversation}

Understand the uploaded document and respond clearly.
"""

        # Generate response
        response = run_agent(agent, prompt)

        # Save response
        add_chat(agent_name, "agent", response)

        return jsonify({
            "response": response,
            "preview": extracted_text[:300]
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ----------------------------
# RUN SERVER
# ----------------------------
if __name__ == "__main__":
    app.run(debug=True)