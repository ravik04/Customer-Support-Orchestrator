from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
from dotenv import load_dotenv
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Email MCP Server", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class EmailRequest(BaseModel):
    subject: str
    message: str
    customer_id: str

# Email configuration
EMAIL_CONFIG = {
    'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
    'smtp_port': int(os.getenv('SMTP_PORT', '587')),
    'smtp_username': os.getenv('SMTP_USERNAME', ''),
    'smtp_password': os.getenv('SMTP_PASSWORD', ''),
    'from_email': os.getenv('FROM_EMAIL', 'support@example.com'),
    'to_email': os.getenv('TO_EMAIL', 'support@example.com')
}

# Email log for tracking
EMAIL_LOG = []

def send_real_email(subject: str, message: str, to_email: str = None):
    """Send real email via SMTP."""
    try:
        if not EMAIL_CONFIG['smtp_username'] or not EMAIL_CONFIG['smtp_password']:
            logger.warning("SMTP credentials not configured, using mock email")
            return False, "SMTP credentials not configured"
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG['from_email']
        msg['To'] = to_email or EMAIL_CONFIG['to_email']
        msg['Subject'] = subject
        
        # Add body
        msg.attach(MIMEText(message, 'plain'))
        
        # Send email
        server = smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port'])
        server.starttls()
        server.login(EMAIL_CONFIG['smtp_username'], EMAIL_CONFIG['smtp_password'])
        text = msg.as_string()
        server.sendmail(EMAIL_CONFIG['from_email'], to_email or EMAIL_CONFIG['to_email'], text)
        server.quit()
        
        return True, "Email sent successfully"
        
    except Exception as e:
        logger.error(f"Email sending failed: {e}")
        return False, str(e)

@app.post("/send_email")
async def send_email(request: EmailRequest):
    """Send email via MCP with real SMTP or fallback to mock."""
    try:
        # Try to send real email first
        success, message = send_real_email(request.subject, request.message)
        
        email_data = {
            "timestamp": datetime.now().isoformat(),
            "subject": request.subject,
            "message": request.message,
            "customer_id": request.customer_id,
            "to": EMAIL_CONFIG['to_email'],
            "status": "sent" if success else "failed",
            "real_email": success
        }
        
        EMAIL_LOG.append(email_data)
        
        if success:
            return {
                "result": f"Real email sent successfully to support team",
                "ticket_id": f"TICKET-{len(EMAIL_LOG):04d}",
                "timestamp": email_data["timestamp"],
                "email_type": "real"
            }
        else:
            return {
                "result": f"Mock email logged (real email failed: {message})",
                "ticket_id": f"TICKET-{len(EMAIL_LOG):04d}",
                "timestamp": email_data["timestamp"],
                "email_type": "mock"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/emails")
async def get_emails():
    """Get all sent emails (for debugging)."""
    return {"emails": EMAIL_LOG}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "email-mcp-server"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
