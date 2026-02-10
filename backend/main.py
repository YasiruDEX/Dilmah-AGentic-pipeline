"""
FastAPI Backend Server for Item Code Agent.

Provides REST API endpoints for the React frontend.
"""

import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List

from backend.agent import generate_item_code, chat_with_knowledge_base, get_agent_categories, classify_only, TOOLS
from backend.memory import get_memory_agent


# Create FastAPI app
app = FastAPI(
    title="Item Code Agent API",
    description="Generate item codes from product descriptions using AI",
    version="3.0.0"
)

# Configure CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ThinkingStep(BaseModel):
    """A step in the agent's thinking process."""
    step_number: int
    step_name: str
    tool_used: str
    input_data: str
    output_data: str
    duration_ms: int
    status: str


class GenerateRequest(BaseModel):
    """Request body for item code generation."""
    description: str
    category: Optional[str] = None


class ConfirmRequest(BaseModel):
    """Request body for confirming item code correctness."""
    item_code: str
    description: str


class ClassifyRequest(BaseModel):
    description: str


class GenerateResponse(BaseModel):
    """Response body for item code generation."""
    item_code: str
    item_description: str
    category: str
    confidence: float
    thinking_steps: list[ThinkingStep] = []
    remarks: str = ""
    missing_info: list[str] = []
    source_document: str = "N/A"
    retrieved_context: str = ""
    error: Optional[str] = None


class ChatMessage(BaseModel):
    """A chat message."""
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    """Request body for chat."""
    message: str
    history: list[ChatMessage] = []


class ChatResponse(BaseModel):
    """Response body for chat."""
    response: str
    error: Optional[str] = None


class CategoryInfo(BaseModel):
    """Information about a category."""
    name: str
    description: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", version="3.0.0")


@app.get("/categories", response_model=list[CategoryInfo])
async def list_categories():
    """List all available item categories."""
    raw_cats = get_agent_categories()
    return [CategoryInfo(name=c["name"], description=c["description"]) for c in raw_cats]


@app.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    """
    Generate an item code from a product description.
    """
    if not request.description or len(request.description.strip()) < 3:
        raise HTTPException(
            status_code=400,
            detail="Product description must be at least 3 characters"
        )
    
    try:
        result = generate_item_code(request.description.strip(), request.category)
        
        return GenerateResponse(
            item_code=result.get("item_code", ""),
            item_description=result.get("item_description", ""),
            category=result.get("category", ""),
            confidence=result.get("confidence", 0.0),
            thinking_steps=result.get("thinking_steps", []),
            remarks=result.get("remarks", ""),
            missing_info=result.get("missing_info", []),
            source_document=result.get("source_document", "N/A"),
            retrieved_context=result.get("retrieved_context", ""),
            error=result.get("error") if result.get("error") else None
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate item code: {str(e)}"
        )


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat with the knowledge base for general questions.
    """
    if not request.message or len(request.message.strip()) < 2:
        raise HTTPException(
            status_code=400,
            detail="Message must be at least 2 characters"
        )
    
    try:
        history = [{"role": m.role, "content": m.content} for m in request.history]
        response = chat_with_knowledge_base(request.message.strip(), history)
        
        return ChatResponse(response=response)
    except Exception as e:
        return ChatResponse(
            response="I apologize, but I encountered an error processing your request.",
            error=str(e)
        )





@app.post("/confirm")
async def confirm_match(request: ConfirmRequest):
    """Confirm an item code match and save to memory."""
    mem = get_memory_agent()
    success = mem.add_match(request.item_code, request.description)
    return {"success": success}


@app.post("/classify")
async def classify_item(request: ClassifyRequest):
    """Classify item without generating code."""
    return classify_only(request.description)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
