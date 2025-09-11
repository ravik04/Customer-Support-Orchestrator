from langgraph.graph import StateGraph, END
from typing import TypedDict, List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import tool
import os
import time
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GraphState(TypedDict):
    query: str
    customer_id: str
    history: List[str]  # Conversation history
    status: str  # e.g., "resolved", "escalated"
    response: str
    steps: int  # Track number of steps for guardrails

# Initialize LLM with fallback
try:
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key and api_key != "your_actual_api_key_here":
        llm = ChatOpenAI(model="gpt-4o-mini", api_key=api_key)
        router_prompt = ChatPromptTemplate.from_template(
            """Classify the query: {query}
            Options: FAQ (simple questions), DB (needs customer data), ESCALATE (unresolved).
            Output only the option."""
        )
        router_chain = router_prompt | llm | StrOutputParser()
        llm_available = True
    else:
        llm_available = False
        logger.warning("OpenAI API key not configured, using fallback routing")
except Exception as e:
    llm_available = False
    logger.warning(f"Failed to initialize OpenAI LLM: {e}, using fallback routing")

# MCP Tools - connect to actual MCP servers
import requests

@tool
def sql_mcp(query: str, customer_id: str):
    """Fetch from DB via MCP."""
    try:
        response = requests.post("http://localhost:8001/query_db", 
                               json={"query": query, "customer_id": customer_id})
        if response.status_code == 200:
            return response.json()["result"]
        else:
            return f"Database error: {response.status_code}"
    except Exception as e:
        return f"Database connection error: {str(e)}"

@tool
def email_mcp(subject: str, message: str, customer_id: str):
    """Send email via MCP."""
    try:
        response = requests.post("http://localhost:8002/send_email", 
                               json={"subject": subject, "message": message, "customer_id": customer_id})
        if response.status_code == 200:
            return response.json()["result"]
        else:
            return f"Email error: {response.status_code}"
    except Exception as e:
        return f"Email connection error: {str(e)}"

@tool
def slack_mcp(message: str, channel: str):
    """Send Slack notification via MCP."""
    try:
        response = requests.post("http://localhost:8004/send_message", 
                               json={"message": message, "channel": channel})
        if response.status_code == 200:
            return response.json()["result"]
        else:
            return f"Slack error: {response.status_code}"
    except Exception as e:
        return f"Slack connection error: {str(e)}"

# Node functions
def router_node(state: GraphState) -> GraphState:
    """Route query to appropriate handler based on LLM classification."""
    try:
        if llm_available:
            decision = router_chain.invoke({"query": state["query"]}).strip().upper()
            logger.info(f"LLM Router decision: {decision} for query: {state['query']}")
        else:
            # Fallback routing based on keywords
            query_lower = state["query"].lower()
            if any(word in query_lower for word in ["balance", "account", "order", "subscription", "login"]):
                decision = "DB"
            elif any(word in query_lower for word in ["return", "policy", "shipping", "password", "faq"]):
                decision = "FAQ"
            else:
                decision = "ESCALATE"
            logger.info(f"Fallback Router decision: {decision} for query: {state['query']}")
        
        state["history"].append(state["query"])
        state["steps"] += 1
        
        if decision == "FAQ":
            return faq_node(state)
        elif decision == "DB":
            return db_lookup_node(state)
        else:
            return escalation_node(state)
    except Exception as e:
        logger.error(f"Router error: {e}")
        return escalation_node(state)

def faq_node(state: GraphState) -> GraphState:
    """Handle FAQ queries."""
    try:
        # Simulated FAQ lookup
        faq_responses = {
            "return policy": "Our return policy allows returns within 30 days with receipt.",
            "shipping": "Standard shipping takes 3-5 business days.",
            "account": "You can manage your account settings in the customer portal.",
            "password": "You can reset your password using the 'Forgot Password' link."
        }
        
        query_lower = state["query"].lower()
        response = "I found this information in our FAQ: "
        
        for keyword, answer in faq_responses.items():
            if keyword in query_lower:
                response += answer
                break
        else:
            response += "Please check our knowledge base at support.example.com"
        
        state["response"] = response
        state["status"] = "resolved"
        state["steps"] += 1
        
        logger.info(f"FAQ resolved: {state['query']}")
        return state
    except Exception as e:
        logger.error(f"FAQ error: {e}")
        state["status"] = "error"
        state["response"] = "Error processing FAQ request. Escalating."
        return escalation_node(state)

def db_lookup_node(state: GraphState) -> GraphState:
    """Handle database lookups with retries."""
    retries = 3
    for attempt in range(retries):
        try:
            # Use the MCP tool to query database
            result = sql_mcp.invoke({"query": "SELECT * FROM customers WHERE id = :customer_id", "customer_id": state["customer_id"]})
            state["response"] = f"Database lookup successful: {result}"
            state["status"] = "resolved"
            state["steps"] += 1
            
            logger.info(f"DB lookup successful: {state['query']}")
            return state
        except Exception as e:
            logger.warning(f"DB lookup attempt {attempt + 1} failed: {e}")
            if attempt == retries - 1:
                state["status"] = "error"
                state["response"] = "Failed to retrieve account information after retries. Escalating."
                return escalation_node(state)
            time.sleep(2 ** attempt)  # Exponential backoff

def escalation_node(state: GraphState) -> GraphState:
    """Handle escalation to human support."""
    try:
        # Create support ticket via email MCP
        subject = f"Support Request - Customer {state['customer_id']}"
        message = f"Customer query: {state['query']}\nCustomer ID: {state['customer_id']}\nStatus: Requires human intervention"
        
        email_result = email_mcp.invoke({"subject": subject, "message": message, "customer_id": state["customer_id"]})
        
        state["response"] = f"Your request has been escalated to our support team. {email_result}"
        state["status"] = "escalated"
        state["steps"] += 1
        
        logger.info(f"Escalated: {state['query']}")
        return state
    except Exception as e:
        logger.error(f"Escalation error: {e}")
        state["status"] = "error"
        state["response"] = "Error during escalation. Please try again later."
        return state

def slack_node(state: GraphState) -> GraphState:
    """Send Slack notification to support team."""
    try:
        message = f"Customer {state['customer_id']} needs assistance: {state['query']}"
        slack_result = slack_mcp.invoke({"message": message, "channel": "customer-support"})
        
        state["response"] += f" Support team has been notified via Slack. {slack_result}"
        state["status"] = "notified"
        state["steps"] += 1
        
        logger.info(f"Slack notification sent: {state['query']}")
        return state
    except Exception as e:
        logger.error(f"Slack error: {e}")
        state["response"] += " Error sending Slack notification."
        return state

def guardrail_check(state: GraphState) -> GraphState:
    """Check if we've exceeded maximum steps."""
    if state["steps"] >= 5:
        logger.warning(f"Max steps reached for customer {state['customer_id']}")
        state["status"] = "escalated"
        state["response"] = "Maximum processing steps reached. Escalating to human support."
        return escalation_node(state)
    return state

# Build graph
workflow = StateGraph(state_schema=GraphState)

# Add nodes
workflow.add_node("router", router_node)
workflow.add_node("faq", faq_node)
workflow.add_node("db_lookup", db_lookup_node)
workflow.add_node("escalation", escalation_node)
workflow.add_node("slack", slack_node)
workflow.add_node("guardrail", guardrail_check)

# Set entry point
workflow.set_entry_point("router")

# Add edges
workflow.add_edge("router", "guardrail")
workflow.add_edge("guardrail", END)
workflow.add_edge("escalation", "slack")
workflow.add_edge("slack", END)

# Compile graph with max iterations
graph = workflow.compile()
