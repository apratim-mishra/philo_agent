"""
FastAPI application with REST and WebSocket endpoints for PhiloAgents.
"""

import json
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from philoagents.config import settings, LLM_PROVIDERS
from philoagents.domain.personalities import personality_loader, Personality
from philoagents.domain.agents import create_agent, PersonalityAgent
from philoagents.infrastructure.vectordb import PineconeStore
from philoagents.infrastructure.observability import WeaveTracker


# Pydantic models for API
class ChatRequest(BaseModel):
    """Request body for chat endpoint."""
    personality_id: str
    message: str
    history: list[dict] = []
    provider: str = "groq"


class ChatResponse(BaseModel):
    """Response body for chat endpoint."""
    response: str
    personality_id: str
    provider: str


class PersonalityInfo(BaseModel):
    """Personality info for API response."""
    id: str
    name: str
    era: str
    description: str
    ethics: str
    category: str = ""


class PersonalitiesResponse(BaseModel):
    """Response body for personalities list."""
    personalities: list[PersonalityInfo]


class ProvidersResponse(BaseModel):
    """Response body for available LLM providers."""
    providers: list[dict]
    default: str


# Application state
class AppState:
    """Application state container."""
    vector_store: Optional[PineconeStore] = None
    tracker: Optional[WeaveTracker] = None
    agents: dict[str, PersonalityAgent] = {}


state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    print("Starting PhiloAgents API...")
    personality_loader.load_all()
    print(f"Loaded {len(personality_loader.list_all())} personalities")
    
    # Initialize vector store if configured
    if settings.pinecone_api_key:
        try:
            state.vector_store = PineconeStore()
            print("Pinecone vector store initialized")
        except Exception as e:
            print(f"Warning: Could not initialize Pinecone: {e}")
    
    # Initialize observability
    if settings.wandb_api_key:
        try:
            state.tracker = WeaveTracker()
            print("Weave observability initialized")
        except Exception as e:
            print(f"Warning: Could not initialize Weave: {e}")
    
    print(f"API ready at http://{settings.api_host}:{settings.api_port}")
    
    yield
    
    # Shutdown
    print("Shutting down PhiloAgents API...")
    state.agents.clear()
    if state.tracker:
        state.tracker.finish()


# Create FastAPI app
app = FastAPI(
    title="PhiloAgents API",
    description="AI agents that bring historical philosophers to life",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],  # Allow all for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_or_create_agent(
    personality_id: str,
    provider: str = "groq"
) -> PersonalityAgent:
    """Get or create an agent for a personality."""
    cache_key = f"{personality_id}_{provider}"
    
    if cache_key not in state.agents:
        try:
            state.agents[cache_key] = create_agent(
                personality_id=personality_id,
                llm_provider=provider,
                use_rag=state.vector_store is not None,
                vector_store=state.vector_store,
            )
        except ValueError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to create agent: {e}")
    
    return state.agents[cache_key]


# REST Endpoints
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "PhiloAgents API",
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "vector_store": state.vector_store is not None,
        "tracker": state.tracker is not None,
        "personalities_loaded": len(personality_loader.list_all()),
    }


@app.get("/providers", response_model=ProvidersResponse)
async def list_providers():
    """List available LLM providers."""
    providers = []
    for provider_id, config in LLM_PROVIDERS.items():
        # Check if API key is configured
        api_key = getattr(settings, f"{provider_id}_api_key", "")
        providers.append({
            "id": provider_id,
            "name": config.name,
            "model": config.default_model,
            "available": bool(api_key),
        })
    
    return ProvidersResponse(
        providers=providers,
        default=settings.default_llm_provider,
    )


@app.get("/personalities", response_model=PersonalitiesResponse)
async def list_personalities():
    """List all available personalities."""
    personalities = personality_loader.list_all()
    
    return PersonalitiesResponse(
        personalities=[
            PersonalityInfo(
                id=p.id,
                name=p.name,
                era=p.era,
                description=p.description,
                ethics=p.ethics,
                category=p.category,
            )
            for p in personalities
        ]
    )


@app.get("/personalities/{personality_id}")
async def get_personality(personality_id: str):
    """Get a specific personality."""
    personality = personality_loader.get(personality_id)
    
    if not personality:
        raise HTTPException(status_code=404, detail="Personality not found")
    
    return {
        "id": personality.id,
        "name": personality.name,
        "era": personality.era,
        "description": personality.description,
        "ethics": personality.ethics,
        "category": personality.category,
        "warning": personality.warning,
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message and get a response."""
    # Validate provider
    if request.provider not in LLM_PROVIDERS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown provider: {request.provider}. Available: {list(LLM_PROVIDERS.keys())}"
        )
    
    agent = get_or_create_agent(request.personality_id, request.provider)
    
    # Track with Weave if available
    if state.tracker:
        state.tracker.log_chat_request(
            personality_id=request.personality_id,
            message=request.message,
            provider=request.provider,
        )
    
    try:
        response = await agent.chat(request.message, request.history)
    except Exception as e:
        if state.tracker:
            state.tracker.log_error("chat_error", str(e), request.personality_id)
        raise HTTPException(status_code=500, detail=f"Chat error: {e}")
    
    if state.tracker:
        state.tracker.log_chat_response(
            personality_id=request.personality_id,
            response=response,
        )
    
    return ChatResponse(
        response=response,
        personality_id=request.personality_id,
        provider=request.provider,
    )


# WebSocket Endpoint
@app.websocket("/ws/chat/{personality_id}")
async def websocket_chat(
    websocket: WebSocket,
    personality_id: str,
    provider: str = Query(default="groq"),
):
    """WebSocket endpoint for streaming chat."""
    await websocket.accept()
    
    # Validate provider
    if provider not in LLM_PROVIDERS:
        await websocket.send_json({
            "type": "error",
            "message": f"Unknown provider: {provider}"
        })
        await websocket.close()
        return
    
    try:
        agent = get_or_create_agent(personality_id, provider)
    except HTTPException as e:
        await websocket.send_json({"type": "error", "message": e.detail})
        await websocket.close()
        return
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            
            try:
                request = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue
            
            message = request.get("message", "")
            history = request.get("history", [])
            
            if not message:
                await websocket.send_json({"type": "error", "message": "Empty message"})
                continue
            
            # Stream response
            try:
                async for token in agent.chat_stream(message, history):
                    await websocket.send_json({"type": "token", "content": token})
                
                await websocket.send_json({"type": "complete"})
                
            except Exception as e:
                await websocket.send_json({"type": "error", "message": str(e)})
    
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket error: {e}")


# Static files for frontend
try:
    from pathlib import Path
    frontend_path = Path(__file__).parent.parent.parent / "frontend"
    if frontend_path.exists():
        app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")
        
        @app.get("/game")
        async def serve_frontend():
            """Serve the frontend."""
            return FileResponse(str(frontend_path / "index.html"))
except Exception:
    pass


def create_app() -> FastAPI:
    """Factory function to create the FastAPI app."""
    return app
