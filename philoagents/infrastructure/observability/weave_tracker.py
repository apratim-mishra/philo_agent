"""
WandB/Weave observability integration for tracking agent interactions.
"""

from typing import Optional, Any
from datetime import datetime

try:
    import wandb
    import weave
    WEAVE_AVAILABLE = True
except ImportError:
    WEAVE_AVAILABLE = False

from philoagents.config import settings


class WeaveTracker:
    """Tracks agent interactions using WandB Weave."""
    
    def __init__(
        self,
        project: str = None,
        entity: str = None,
    ):
        self.project = project or settings.weave_project
        self.entity = entity or settings.wandb_entity
        self._initialized = False
        
        if WEAVE_AVAILABLE:
            self._init_weave()
    
    def _init_weave(self):
        """Initialize Weave tracking."""
        if not settings.wandb_api_key:
            return
        
        try:
            wandb.login(key=settings.wandb_api_key)
            weave.init(f"{self.entity}/{self.project}" if self.entity else self.project)
            self._initialized = True
        except Exception as e:
            print(f"Warning: Failed to initialize Weave: {e}")
    
    @property
    def is_active(self) -> bool:
        """Check if tracking is active."""
        return WEAVE_AVAILABLE and self._initialized
    
    def log_chat_request(
        self,
        personality_id: str,
        message: str,
        provider: str,
        metadata: Optional[dict] = None,
    ):
        """Log a chat request."""
        if not self.is_active:
            return
        
        try:
            wandb.log({
                "chat/request": {
                    "personality_id": personality_id,
                    "message_length": len(message),
                    "provider": provider,
                    "timestamp": datetime.utcnow().isoformat(),
                    **(metadata or {}),
                }
            })
        except Exception:
            pass
    
    def log_chat_response(
        self,
        personality_id: str,
        response: str,
        latency_ms: Optional[float] = None,
        tokens_used: Optional[int] = None,
    ):
        """Log a chat response."""
        if not self.is_active:
            return
        
        try:
            log_data = {
                "chat/response": {
                    "personality_id": personality_id,
                    "response_length": len(response),
                    "timestamp": datetime.utcnow().isoformat(),
                }
            }
            
            if latency_ms is not None:
                log_data["chat/response"]["latency_ms"] = latency_ms
            if tokens_used is not None:
                log_data["chat/response"]["tokens_used"] = tokens_used
            
            wandb.log(log_data)
        except Exception:
            pass
    
    def log_rag_retrieval(
        self,
        personality_id: str,
        query: str,
        num_results: int,
        top_score: Optional[float] = None,
    ):
        """Log a RAG retrieval operation."""
        if not self.is_active:
            return
        
        try:
            wandb.log({
                "rag/retrieval": {
                    "personality_id": personality_id,
                    "query_length": len(query),
                    "num_results": num_results,
                    "top_score": top_score,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            })
        except Exception:
            pass
    
    def log_error(
        self,
        error_type: str,
        message: str,
        personality_id: Optional[str] = None,
    ):
        """Log an error."""
        if not self.is_active:
            return
        
        try:
            wandb.log({
                "errors": {
                    "type": error_type,
                    "message": message,
                    "personality_id": personality_id,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            })
        except Exception:
            pass
    
    def create_trace(self, name: str) -> Any:
        """Create a trace context for detailed tracking."""
        if not self.is_active:
            return None
        
        # Weave automatically traces decorated functions
        # This is a placeholder for manual trace creation
        return None
    
    def finish(self):
        """Finish the tracking session."""
        if self.is_active:
            try:
                wandb.finish()
            except Exception:
                pass


# Decorator for tracing functions
def trace(name: str = None):
    """Decorator to trace function calls with Weave."""
    def decorator(func):
        if WEAVE_AVAILABLE:
            return weave.op()(func)
        return func
    return decorator

