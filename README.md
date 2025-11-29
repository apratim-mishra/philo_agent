# PhiloAgents

**Gaming simulation AI agents that bring historical philosophers to life.**

An interactive game environment where AI brings historical philosophers, scientists, and historical figures to life. Engage in deep conversations with Plato, debate ethics with Aristotle, or discuss the nature of intelligence with Darwin himself.

## Features

- **LangGraph Agents** - Sophisticated agent architecture with RAG tool support
- **Multi-LLM Support** - Groq (Llama 3.3 70B), OpenAI, Kimi, Z.AI
- **Pinecone RAG** - Semantic retrieval from authentic historical writings
- **WandB/Weave Observability** - Full prompt tracking and monitoring
- **Real-time Chat** - WebSocket streaming for responsive conversations
- **Beautiful Frontend** - Classical-inspired HTML/JS interface

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required API keys:

- `GROQ_API_KEY` - For Llama 3.3 70B inference (free tier available)
- `PINECONE_API_KEY` - For vector storage (free tier available)

Optional:

- `OPENAI_API_KEY` - For GPT models
- `KIMI_API_KEY` - For Moonshot AI
- `WANDB_API_KEY` - For observability

### 3. Populate Vector Database

```bash
# Populate a specific philosopher
make populate PERSONALITY=marcus_aurelius

# Or populate all safe personalities
make populate-all
```

### 4. Run the Server

```bash
make run
```

Open http://localhost:8000/game in your browser.

## Project Structure

```
philo_agent/
├── data/
│   └── personalities/           # Personality configurations
│       ├── philosophers.yaml    # Classical philosophers
│       ├── leaders.yaml         # Historical leaders
│       ├── modern.yaml          # Modern intellectuals
│       ├── controversial.yaml   # High-ethics personalities
│       └── corpus.md            # Data source documentation
├── philoagents/                 # Main Python package
│   ├── config.py                # Centralized settings
│   ├── application/             # FastAPI endpoints
│   ├── domain/                  # Agents, prompts, personalities
│   └── infrastructure/          # LLM, vector store, observability
├── frontend/                    # HTML/JS game UI
├── tools/                       # CLI scripts
├── requirements.txt
├── Makefile
└── README.md
```

## Available Personalities

### Philosophers (Low Ethics)

- **Plato** (428-348 BCE) - Theory of Forms, Republic
- **Aristotle** (384-322 BCE) - Nicomachean Ethics, Politics
- **Marcus Aurelius** (121-180 CE) - Meditations, Stoicism
- **Seneca** (4 BCE-65 CE) - Letters from a Stoic
- **Epictetus** (50-135 CE) - Discourses

### Historical Figures (Low Ethics)

- **Abraham Lincoln** (1809-1865) - Speeches and Letters
- **Charles Darwin** (1809-1882) - Origin of Species
- **Mark Twain** (1835-1910) - Essays and Fiction
- **Oscar Wilde** (1854-1900) - Plays and Essays

### Modern Intellectuals (Medium Ethics)

- **Terence McKenna** (1946-2000) - Psychedelic philosophy
- **Timothy Leary** (1920-1996) - Consciousness research
- **Noam Chomsky** (1928-present) - Linguistics, politics
- **Jordan Peterson** (1962-present) - Psychology, meaning

### Controversial (High Ethics - Educational Only)

- Historical figures for academic research only
- Includes safety checks and ethical framing

## API Endpoints

| Endpoint              | Method | Description                |
| --------------------- | ------ | -------------------------- |
| `/`                   | GET    | API info                   |
| `/health`             | GET    | Health check               |
| `/personalities`      | GET    | List all personalities     |
| `/personalities/{id}` | GET    | Get personality details    |
| `/chat`               | POST   | Send message, get response |
| `/ws/chat/{id}`       | WS     | Streaming chat             |
| `/game`               | GET    | Frontend UI                |

## LLM Providers

Switch providers via the frontend dropdown or API parameter:

| Provider | Model         | Speed  | Notes              |
| -------- | ------------- | ------ | ------------------ |
| `groq`   | Llama 3.3 70B | Fast   | Free tier, default |
| `openai` | GPT-4o-mini   | Medium | Pay-per-use        |
| `kimi`   | Moonshot      | Medium | Chinese LLM        |
| `zai`    | Z1            | Medium | Newer provider     |

## Development

```bash
# Run with hot reload
make dev

# Serve frontend separately
make frontend

# Run tests
make test

# Clean cache
make clean
```

## Architecture

Based on the [PhiloAgents Course](https://github.com/neural-maze/philoagents-course) architecture:

1. **Frontend** - HTML/CSS/JS chat interface
2. **Backend** - FastAPI with WebSocket support
3. **Agents** - LangGraph with RAG tools
4. **Vector Store** - Pinecone for semantic search
5. **LLM** - Multi-provider abstraction
6. **Observability** - WandB/Weave tracking

## License

MIT License - Educational use encouraged.

Personality texts are from public domain sources (Project Gutenberg, Internet Archive).
