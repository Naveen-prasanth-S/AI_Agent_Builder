import boto3
import uuid
from datetime import datetime

# -------------------------
# AWS CONFIG
# -------------------------
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

agents_table = dynamodb.Table('agents')
chat_table = dynamodb.Table('chat_history')

# -------------------------
# SAVE AGENT
# -------------------------
def save_agent(agent):
    agent_id = str(uuid.uuid4())

    item = {
        "agent_id": agent_id,
        "name": agent.get("name"),
        "role": agent.get("role"),
        "tone": agent.get("tone"),
        "instructions": agent.get("instructions")
    }

    agents_table.put_item(Item=item)
    return item


# -------------------------
# GET ALL AGENTS
# -------------------------
def get_all_agents():
    response = agents_table.scan()
    return response.get("Items", [])


# -------------------------
# ADD CHAT
# -------------------------
def add_chat(agent_name, role, message):
    chat_table.put_item(
        Item={
            "agent_name": agent_name,
            "timestamp": str(datetime.utcnow()),
            "role": role,
            "message": message
        }
    )


# -------------------------
# GET CHAT HISTORY
# -------------------------
def get_chat_history(agent_name):
    response = chat_table.query(
        KeyConditionExpression=boto3.dynamodb.conditions.Key('agent_name').eq(agent_name)
    )
    return response.get("Items", [])

print("Tables available:", dynamodb.tables.all())