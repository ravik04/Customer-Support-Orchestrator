from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import os
from workflow import graph, GraphState

load_dotenv()
app = FastAPI(title="Customer Support Orchestrator", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class QueryRequest(BaseModel):
    query: str
    customer_id: str  # For session tracking

@app.post("/query")
async def handle_query(request: QueryRequest):
    try:
        initial_state = GraphState(
            query=request.query,
            customer_id=request.customer_id,
            history=[],
            status="pending",
            response="",
            steps=0
        )
        final_state = graph.invoke(initial_state)
        return {"response": final_state["response"], "status": final_state["status"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "customer-support-orchestrator"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
