"""
LangGraph-based personality agents with RAG tool support.

This module implements the core agent logic using LangGraph for orchestration.
The agent flow:
1. Safety check (for high-ethics personalities)
2. RAG retrieval (if enabled)
3. LLM generation with personality prompt
"""

from typing import Annotated, TypedDict, Optional, Literal
from dataclasses import dataclass
import asyncio

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from philoagents.config import settings, BLOCKED_TOPICS
from philoagents.domain.personalities import Personality, get_personality
from philoagents.domain.prompts import build_system_prompt, format_rag_context, SAFETY_REFUSAL
from philoagents.infrastructure.llm import LLMClient, Message, get_client
from philoagents.infrastructure.vectordb import PineconeStore


class AgentState(TypedDict):
    """State for the personality agent graph."""
    messages: Annotated[list, add_messages]
    personality_id: str
    context: Optional[str]
    needs_rag: bool
    safety_blocked: bool
    response: Optional[str]


@dataclass
class AgentConfig:
    """Configuration for a personality agent."""
    personality: Personality
    llm_provider: str = "groq"
    temperature: float = 0.7
    max_tokens: int = 1024
    use_rag: bool = True
    n_context_chunks: int = 5


class PersonalityAgent:
    """
    LangGraph-based personality agent with RAG support.
    
    The agent uses a graph-based workflow:
    1. Safety check - blocks dangerous queries for high-ethics personalities
    2. RAG retrieval - fetches relevant context from vector store
    3. Generate - creates response using LLM with personality prompt
    """
    
    def __init__(
        self,
        config: AgentConfig,
        vector_store: Optional[PineconeStore] = None,
    ):
        self.config = config
        self.personality = config.personality
        self.vector_store = vector_store
        self.llm_client = get_client(config.llm_provider)
        
        # Build the graph
        self._graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph agent workflow."""
        workflow = StateGraph(AgentState)
        
        # Add nodes - all are sync functions that may call async internally
        workflow.add_node("safety_check", self._safety_check)
        workflow.add_node("rag_retrieval", self._rag_retrieval)
        workflow.add_node("generate", self._generate)
        workflow.add_node("safety_response", self._safety_response)
        
        # Set entry point
        workflow.set_entry_point("safety_check")
        
        # Add conditional routing after safety check
        workflow.add_conditional_edges(
            "safety_check",
            self._route_after_safety,
            {
                "blocked": "safety_response",
                "needs_rag": "rag_retrieval",
                "generate": "generate",
            }
        )
        
        # Linear edges
        workflow.add_edge("rag_retrieval", "generate")
        workflow.add_edge("generate", END)
        workflow.add_edge("safety_response", END)
        
        return workflow.compile()
    
    def _get_last_user_message(self, messages: list) -> str:
        """Extract the last user message from the message list."""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                return msg.content
            if hasattr(msg, "type") and msg.type == "human":
                return msg.content if hasattr(msg, "content") else str(msg)
        return ""
    
    def _safety_check(self, state: AgentState) -> dict:
        """Check for blocked topics in high-ethics mode."""
        # Low/medium ethics personalities skip safety check
        if self.personality.ethics != "high":
            return {
                "safety_blocked": False,
                "needs_rag": self.config.use_rag and self.vector_store is not None,
            }
        
        # Check message content for blocked topics
        last_message = self._get_last_user_message(state["messages"])
        message_lower = last_message.lower()
        
        for blocked in BLOCKED_TOPICS:
            if blocked in message_lower:
                return {"safety_blocked": True, "needs_rag": False}
        
        return {
            "safety_blocked": False,
            "needs_rag": self.config.use_rag and self.vector_store is not None,
        }
    
    def _rag_retrieval(self, state: AgentState) -> dict:
        """Retrieve relevant context from vector store."""
        if not self.vector_store:
            return {"context": None}
        
        last_message = self._get_last_user_message(state["messages"])
        if not last_message:
            return {"context": None}
        
        # Query vector store
        try:
            results = self.vector_store.query(
                personality_id=self.personality.id,
                query_text=last_message,
                top_k=self.config.n_context_chunks,
            )
            
            if results:
                chunks = [{"text": r.text, "source": r.source} for r in results]
                context = format_rag_context(chunks)
                return {"context": context}
        except Exception as e:
            print(f"RAG retrieval error: {e}")
        
        return {"context": None}
    
    def _generate(self, state: AgentState) -> dict:
        """Generate response using LLM. Runs async code in sync context."""
        # Build system prompt with context
        system_prompt = build_system_prompt(
            self.personality,
            context=state.get("context")
        )
        
        # Convert LangChain messages to our Message format
        messages = [Message(role="system", content=system_prompt)]
        
        for msg in state["messages"]:
            if isinstance(msg, HumanMessage) or (hasattr(msg, "type") and msg.type == "human"):
                messages.append(Message(role="user", content=msg.content))
            elif isinstance(msg, AIMessage) or (hasattr(msg, "type") and msg.type == "ai"):
                messages.append(Message(role="assistant", content=msg.content))
        
        # Run async LLM call in sync context
        async def _call_llm():
            return await self.llm_client.chat(
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
            )
        
        # Get or create event loop
        try:
            loop = asyncio.get_running_loop()
            # If we're already in an async context, create a task
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _call_llm())
                response = future.result()
        except RuntimeError:
            # No running loop, we can use asyncio.run directly
            response = asyncio.run(_call_llm())
        
        return {
            "messages": [AIMessage(content=response.content)],
            "response": response.content,
        }
    
    def _safety_response(self, state: AgentState) -> dict:
        """Return safety refusal message."""
        return {
            "messages": [AIMessage(content=SAFETY_REFUSAL)],
            "response": SAFETY_REFUSAL,
        }
    
    def _route_after_safety(self, state: AgentState) -> Literal["blocked", "needs_rag", "generate"]:
        """Route based on safety check result."""
        if state.get("safety_blocked"):
            return "blocked"
        if state.get("needs_rag"):
            return "needs_rag"
        return "generate"
    
    async def chat(self, message: str, history: list[dict] = None) -> str:
        """
        Send a message and get a response.
        
        Args:
            message: User's message
            history: Previous conversation history as list of {role, content} dicts
            
        Returns:
            Agent's response string
        """
        # Build message list
        messages = []
        
        if history:
            for msg in history:
                if msg["role"] == "user":
                    messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    messages.append(AIMessage(content=msg["content"]))
        
        messages.append(HumanMessage(content=message))
        
        # Initial state
        initial_state: AgentState = {
            "messages": messages,
            "personality_id": self.personality.id,
            "context": None,
            "needs_rag": self.config.use_rag,
            "safety_blocked": False,
            "response": None,
        }
        
        # Run the graph
        result = await self._graph.ainvoke(initial_state)
        
        # Return the response
        if result.get("response"):
            return result["response"]
        
        # Fallback: get last AI message
        for msg in reversed(result.get("messages", [])):
            if isinstance(msg, AIMessage):
                return msg.content
        
        return "I apologize, I couldn't generate a response."
    
    async def chat_stream(self, message: str, history: list[dict] = None):
        """
        Stream a response token by token.
        
        This bypasses the graph for streaming, directly calling the LLM.
        Safety checks are still performed.
        
        Args:
            message: User's message
            history: Previous conversation history
            
        Yields:
            Response tokens as they're generated
        """
        # Safety check for high-ethics personalities
        if self.personality.ethics == "high":
            message_lower = message.lower()
            for blocked in BLOCKED_TOPICS:
                if blocked in message_lower:
                    yield SAFETY_REFUSAL
                    return
        
        # RAG retrieval
        context = None
        if self.config.use_rag and self.vector_store:
            try:
                results = self.vector_store.query(
                    personality_id=self.personality.id,
                    query_text=message,
                    top_k=self.config.n_context_chunks,
                )
                if results:
                    chunks = [{"text": r.text, "source": r.source} for r in results]
                    context = format_rag_context(chunks)
            except Exception:
                pass
        
        # Build messages
        system_prompt = build_system_prompt(self.personality, context=context)
        messages = [Message(role="system", content=system_prompt)]
        
        if history:
            for msg in history:
                messages.append(Message(role=msg["role"], content=msg["content"]))
        
        messages.append(Message(role="user", content=message))
        
        # Stream response
        async for token in self.llm_client.chat_stream(
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        ):
            yield token
    
    def chat_sync(self, message: str, history: list[dict] = None) -> str:
        """Synchronous version of chat for non-async contexts."""
        return asyncio.run(self.chat(message, history))


def create_agent(
    personality_id: str,
    llm_provider: str = None,
    use_rag: bool = True,
    vector_store: PineconeStore = None,
) -> PersonalityAgent:
    """
    Factory function to create a personality agent.
    
    Args:
        personality_id: ID of the personality (e.g., "plato", "marcus_aurelius")
        llm_provider: LLM provider to use (groq, openai, kimi, zai)
        use_rag: Whether to use RAG for context retrieval
        vector_store: Pinecone vector store instance (required for RAG)
        
    Returns:
        Configured PersonalityAgent instance
        
    Raises:
        ValueError: If personality_id is unknown
    """
    personality = get_personality(personality_id)
    if not personality:
        available = [p.id for p in get_personality.__self__.list_all()] if hasattr(get_personality, '__self__') else []
        raise ValueError(f"Unknown personality: {personality_id}")
    
    config = AgentConfig(
        personality=personality,
        llm_provider=llm_provider or settings.default_llm_provider,
        temperature=settings.agent_temperature,
        max_tokens=settings.agent_max_tokens,
        use_rag=use_rag and vector_store is not None,
        n_context_chunks=settings.agent_context_chunks,
    )
    
    return PersonalityAgent(config=config, vector_store=vector_store)
