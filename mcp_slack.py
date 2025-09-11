from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
from dotenv import load_dotenv
from datetime import datetime
import requests
import json
import logging

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Slack MCP Server", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class SlackRequest(BaseModel):
    message: str
    channel: str

# Slack configuration
SLACK_CONFIG = {
    'webhook_url': os.getenv('SLACK_WEBHOOK_URL', ''),
    'default_channel': os.getenv('SLACK_DEFAULT_CHANNEL', '#customer-support')
}

# Slack message storage
SLACK_MESSAGES = []

def send_real_slack_message(message: str, channel: str = None):
    """Send real Slack message via webhook."""
    try:
        if not SLACK_CONFIG['webhook_url']:
            logger.warning("Slack webhook URL not configured, using mock message")
            return False, "Slack webhook URL not configured"
        
        # Prepare the message payload
        payload = {
            "text": message,
            "channel": channel or SLACK_CONFIG['default_channel']
        }
        
        # Send to Slack webhook
        response = requests.post(
            SLACK_CONFIG['webhook_url'],
            data=json.dumps(payload),
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 200:
            return True, "Message sent to Slack"
        else:
            return False, f"Slack API error: {response.status_code}"
            
    except Exception as e:
        logger.error(f"Slack sending failed: {e}")
        return False, str(e)

@app.post("/send_message")
async def send_slack_message(request: SlackRequest):
    """Send Slack message via MCP with real webhook or fallback to mock."""
    try:
        # Try to send real Slack message first
        success, message = send_real_slack_message(request.message, request.channel)
        
        slack_data = {
            "timestamp": datetime.now().isoformat(),
            "message": request.message,
            "channel": request.channel,
            "status": "sent" if success else "failed",
            "real_slack": success
        }
        
        SLACK_MESSAGES.append(slack_data)
        
        if success:
            return {
                "result": f"Real Slack message sent to #{request.channel}",
                "message_id": f"MSG-{len(SLACK_MESSAGES):04d}",
                "timestamp": slack_data["timestamp"],
                "slack_type": "real"
            }
        else:
            return {
                "result": f"Mock Slack message logged (real message failed: {message})",
                "message_id": f"MSG-{len(SLACK_MESSAGES):04d}",
                "timestamp": slack_data["timestamp"],
                "slack_type": "mock"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/messages")
async def get_messages():
    """Get all sent Slack messages (for debugging)."""
    return {"messages": SLACK_MESSAGES}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "slack-mcp-server"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
