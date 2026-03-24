import argparse
import json
import os
import re
import requests

from agent_templates import TEMPLATES


DEFAULT_OLLAMA_MODEL = "phi3:mini"
DEFAULT_OLLAMA_URL = "http://localhost:11434"

# -------------------------------
# STEP 0: CLEAN INPUT
# -------------------------------
def clean_input(user_input):
    return user_input.replace("abd", "and")


# -------------------------------
# STEP 1: CLASSIFY TASK TYPE
# -------------------------------
def classify_task(user_input):
    text = user_input.lower()

    if any(x in text for x in ["email", "reply", "message"]):
        return "communication"

    elif any(x in text for x in ["analyze", "data", "trend"]):
        return "analysis"

    elif any(x in text for x in ["write", "content", "blog"]):
        return "content"

    elif any(x in text for x in ["study", "learn", "explain"]):
        return "education"

    elif any(x in text for x in ["reminder", "schedule", "attendance", "task"]):
        return "automation"

    return "general"


# -------------------------------
# STEP 2: GENERATE STRONG PROMPT
# -------------------------------
def generate_agent_prompt(user_input, task_type_hint):
    return f"""
You are an AI system that generates structured agent configurations.

CRITICAL RULES:
- Infer the best task type from the user's request
- Use the suggested task type only as a hint, not a fixed answer
- Output MUST be valid JSON
- Do NOT include explanation
- Do NOT include text outside JSON

Wrap output ONLY between <json> and </json>

Format:
<json>
{{
  "task_type": "",
  "name": "",
  "role": "",
  "tone": "",
  "instructions": ""
}}
</json>

Example 1:
User: create an agent for emails
<json>
{{
  "task_type": "communication",
  "name": "Email Assistant",
  "role": "Communication Agent",
  "tone": "Professional",
  "instructions": "Write clear and professional emails"
}}
</json>

Example 2:
User: create resume screening agent
<json>
{{
  "task_type": "information_extraction",
  "name": "Resume Screening Assistant",
  "role": "HR Analysis Agent",
  "tone": "Professional",
  "instructions": "Analyze resumes and shortlist top candidates"
}}
</json>

Now generate:

Suggested Task Type Hint: {task_type_hint}

User Request:
"{user_input}"
"""


# -------------------------------
# STEP 3: OLLAMA CONFIG
# -------------------------------
def resolve_ollama_config(model=None, base_url=None):
    resolved_model = model or os.getenv("OLLAMA_MODEL") or os.getenv("LLM_MODEL") or DEFAULT_OLLAMA_MODEL
    resolved_base_url = base_url or os.getenv("OLLAMA_URL") or os.getenv("LLM_BASE_URL") or DEFAULT_OLLAMA_URL

    return {
        "model": resolved_model,
        "base_url": resolved_base_url.rstrip("/")
    }


# -------------------------------
# STEP 4: CALL OLLAMA
# -------------------------------
def call_ollama(prompt, model=DEFAULT_OLLAMA_MODEL, base_url=None, timeout=80):
    response = requests.post(
        f"{(base_url or DEFAULT_OLLAMA_URL).rstrip('/')}/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": False
        },
        timeout=timeout
    )
    response.raise_for_status()
    return response.json()["response"]


def call_llm(prompt, ollama_config):
    try:
        return call_ollama(
            prompt=prompt,
            model=ollama_config["model"],
            base_url=ollama_config["base_url"]
        )
    except requests.HTTPError as error:
        detail = ""
        if error.response is not None:
            try:
                detail = json.dumps(error.response.json())
            except ValueError:
                detail = error.response.text
        return f"Error: {error}. {detail}".strip()
    except Exception as error:
        return f"Error: {error}"


# -------------------------------
# STEP 5: EXTRACT JSON
# -------------------------------
def extract_json(response):
    try:
        if not isinstance(response, str):
            raise ValueError("Model response is not text")

        response = response.strip()

        # 🔥 Direct JSON (fast path)
        if response.startswith("{") and response.endswith("}"):
            return json.loads(response)

        # 🔥 Extract JSON block (fallback)
        start = response.find("{")
        end = response.rfind("}") + 1

        if start != -1 and end != -1:
            json_part = response[start:end]
            return json.loads(json_part)

        raise ValueError("No valid JSON found")

    except Exception:
        return {
            "error": "JSON extraction failed",
            "raw_output": response
        }

# -------------------------------
# STEP 6: SAFE GENERATION
# -------------------------------
def safe_generate(prompt, ollama_config):
    try:
        response = call_llm(prompt, ollama_config)

        print("RAW MODEL OUTPUT:", response)  # 🔍 debug

        parsed = extract_json(response)

        if "error" in parsed:
            return {
                "error": "Invalid JSON from model",
                "raw_output": response
            }

        return parsed

    except Exception as e:
        return {
            "error": str(e)
        }


# -------------------------------
# STEP 7: MAIN PROCESS
# -------------------------------
def process_input(user_input, model=None, base_url=None):

    task_type = classify_task(user_input)

    # ✅ STEP 1: Create agent from template (FAST)
    if task_type in TEMPLATES:
        template = TEMPLATES[task_type]

        agent = {
            "task_type": task_type,
            "name": user_input.title() + " Agent",
            "role": template["role"],
            "tone": template["tone"],
            "instructions": template["instructions"]
        }

        # ✅ STEP 2: Enhance using AI (SMART 🔥)
        try:
            enhanced = run_agent(
                agent,
                f"Improve this agent instructions for: {user_input}"
            )

            if enhanced:
                agent["instructions"] = enhanced

        except Exception as e:
            print("Enhancement failed:", e)

        return agent

    # 🔁 FALLBACK → LLM
    prompt = generate_agent_prompt(user_input, task_type)
    return safe_generate(prompt, resolve_ollama_config())

def run_agent(agent, user_query, model=None, base_url=None):

    ollama_config = resolve_ollama_config(model=model, base_url=base_url)

    prompt = f"""
You are {agent.get("name")}

Role: {agent.get("role")}
Tone: {agent.get("tone")}
Instructions: {agent.get("instructions")}

User: {user_query}
"""

    return call_llm(prompt, ollama_config)


# -------------------------------
# 🔥 NEW: RUN AGENT (FIX)
# -------------------------------
def generate_agent_prompt(user_input, task_type_hint):
    return f"""
You are an AI that creates agent configurations.

Return ONLY valid JSON. No explanation.

Rules:
- Choose correct task_type
- Generate meaningful name
- Role must describe what agent does
- Tone must match purpose
- Instructions must be clear and useful

JSON format:
{{
  "task_type": "",
  "name": "",
  "role": "",
  "tone": "",
  "instructions": ""
}}

Examples:

User: create email assistant
{{
  "task_type": "communication",
  "name": "Email Assistant",
  "role": "Helps write and reply to emails",
  "tone": "Professional",
  "instructions": "Write clear, polite and professional emails"
}}

User: analyze sales data
{{
  "task_type": "analysis",
  "name": "Sales Analyst",
  "role": "Analyzes business data and trends",
  "tone": "Analytical",
  "instructions": "Provide insights, trends, and summaries"
}}

Now generate for:

User: {user_input}
"""
    return call_llm(prompt, ollama_config)


# -------------------------------
# CLI
# -------------------------------
def parse_args():
    parser = argparse.ArgumentParser(description="Prompt-to-Agent Builder using Ollama models")
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", dest="base_url", default=None)
    parser.add_argument("--input", dest="user_input", default=None)
    return parser.parse_args()


# -------------------------------
# MAIN
# -------------------------------
if __name__ == "__main__":
    args = parse_args()

    print("=== Prompt-to-Agent Builder (Ollama) ===\n")

    user_input = args.user_input or input("Enter your request: ")

    model = args.model or os.getenv("OLLAMA_MODEL") or DEFAULT_OLLAMA_MODEL

    agent = process_input(
        user_input=user_input,
        model=model,
        base_url=args.base_url
    )

    print("\n=== OUTPUT ===\n")
    print(json.dumps(agent, indent=2))