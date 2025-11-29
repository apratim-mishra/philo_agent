#!/usr/bin/env python3
"""
Run the PhiloAgents API server.

Usage:
    python tools/run_server.py
    python tools/run_server.py --host 0.0.0.0 --port 8000
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import argparse
import uvicorn

from philoagents.config import settings


def main():
    parser = argparse.ArgumentParser(description="Run PhiloAgents API server")
    parser.add_argument("--host", default=settings.api_host, help="Host to bind to")
    parser.add_argument("--port", type=int, default=settings.api_port, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    print(f"""
╔════════════════════════════════════════════════════════════╗
║                    PhiloAgents API                         ║
║        AI Agents that Bring Philosophers to Life           ║
╚════════════════════════════════════════════════════════════╝

Starting server at http://{args.host}:{args.port}

Endpoints:
  • API Docs:    http://localhost:{args.port}/docs
  • Game UI:     http://localhost:{args.port}/game
  • Health:      http://localhost:{args.port}/health
  • Chat:        http://localhost:{args.port}/chat (POST)
  • WebSocket:   ws://localhost:{args.port}/ws/chat/{{personality_id}}

Press Ctrl+C to stop.
""")
    
    uvicorn.run(
        "philoagents.application.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
