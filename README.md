# Customer Support Orchestrator

A sophisticated customer support system built with FastAPI, LangGraph, and LangChain that intelligently routes customer queries through different handlers (FAQ, Database, Escalation) using LLM-powered decision making.

## 🏗️ Architecture

The system consists of:

- **Main Orchestrator** (FastAPI + LangGraph): Routes queries and manages workflow
- **MCP Servers**: Modular external services for database, email, and Slack integration
- **LLM Integration**: Uses OpenAI GPT-4o-mini for intelligent query classification
- **Guardrails**: Retry logic, max steps, and error handling

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- OpenAI API key
- Docker (optional, for containerized deployment)

### Local Development Setup

1. **Clone and setup environment:**
```bash
cd customer-support-orchestrator
python3 -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate
pip install -r requirements.txt
```

2. **Configure environment:**
```bash
# Edit .env file with your OpenAI API key
echo "OPENAI_API_KEY=your_actual_api_key_here" > .env
```

3. **Start MCP servers (in separate terminals):**
```bash
# Terminal 1: SQL MCP
uvicorn mcp_sql:app --host 0.0.0.0 --port 8001

# Terminal 2: Email MCP  
uvicorn mcp_email:app --host 0.0.0.0 --port 8002

# Terminal 3: Slack MCP
uvicorn mcp_slack:app --host 0.0.0.0 --port 8003
```

4. **Start main orchestrator:**
```bash
# Terminal 4: Main application
python main.py
```

### Docker Deployment

```bash
# Build and run all services
docker-compose up --build

# Or run in background
docker-compose up -d --build
```

## 🧪 Testing

### Manual Testing

Test the API with curl:

```bash
# FAQ Query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is your return policy?", "customer_id": "123"}'

# Database Query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is my account balance?", "customer_id": "123"}'

# Escalation Query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "I need to speak to a manager immediately", "customer_id": "123"}'
```

### Automated Testing

Run the comprehensive test suite:

```bash
python test_workflow.py
```

## 📊 API Endpoints

### Main Orchestrator (Port 8000)

- `POST /query` - Process customer queries
- `GET /health` - Health check

### MCP Servers

- **SQL MCP (Port 8001)**: `POST /query_db` - Database operations
- **Email MCP (Port 8002)**: `POST /send_email` - Email notifications
- **Slack MCP (Port 8003)**: `POST /send_message` - Slack notifications

## 🔄 Workflow

1. **Query Reception**: Customer query received via `/query` endpoint
2. **LLM Classification**: GPT-4o-mini classifies query as FAQ, DB, or ESCALATE
3. **Routing**: Query routed to appropriate handler based on classification
4. **Processing**: Handler processes query using relevant MCP services
5. **Response**: Formatted response returned to customer
6. **Escalation**: If needed, creates support ticket and notifies team via Slack

## 🛡️ Guardrails

- **Retry Logic**: Database operations retry up to 3 times with exponential backoff
- **Max Steps**: Workflow stops after 5 steps to prevent infinite loops
- **Error Handling**: Comprehensive error handling with graceful degradation
- **Logging**: Detailed logging for debugging and monitoring

## 📁 Project Structure

```
customer-support-orchestrator/
├── main.py              # FastAPI main application
├── workflow.py          # LangGraph workflow definition
├── mcp_sql.py          # SQL MCP server
├── mcp_email.py        # Email MCP server
├── mcp_slack.py        # Slack MCP server
├── test_workflow.py    # Test suite
├── requirements.txt    # Python dependencies
├── Dockerfile          # Main app container
├── Dockerfile.mcp      # MCP servers container
├── docker-compose.yml  # Multi-service orchestration
├── .env               # Environment variables
└── README.md          # This file
```

## 🔧 Configuration

### Environment Variables

- `OPENAI_API_KEY`: Your OpenAI API key (required)

### MCP Server Configuration

Each MCP server can be configured independently:

- **SQL MCP**: Modify `MOCK_DB_DATA` in `mcp_sql.py` for different customer data
- **Email MCP**: Update email templates and recipients in `mcp_email.py`
- **Slack MCP**: Configure channels and message formats in `mcp_slack.py`

## 🚀 Production Deployment

### Kubernetes

Create Kubernetes deployments for each service:

```yaml
# Example deployment for main orchestrator
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orchestrator
spec:
  replicas: 3
  selector:
    matchLabels:
      app: orchestrator
  template:
    metadata:
      labels:
        app: orchestrator
    spec:
      containers:
      - name: orchestrator
        image: orchestrator:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: openai-secret
              key: api-key
```

### Monitoring

- Health checks available at `/health` endpoints
- Logs provide detailed workflow execution information
- Consider integrating with monitoring tools like Prometheus/Grafana

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details
