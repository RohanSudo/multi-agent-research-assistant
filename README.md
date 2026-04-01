# Multi-Agent Research Assistant

A multi-agent AI system that researches any topic using three specialized agents working in sequence. Built with LangGraph, LangChain, and FastAPI.

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-green) ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-teal)

## How It Works

Three AI agents collaborate in a pipeline, orchestrated by LangGraph:

```
User enters topic
       |
  [Researcher Agent]  →  Searches the web (DuckDuckGo), collects real sources
       |
  [Analyst Agent]     →  Analyzes research, identifies key takeaways and trends
       |
  [Writer Agent]      →  Produces a structured research briefing with sources
       |
  Final report displayed in UI
```

Each agent's progress streams to the UI in real time via Server-Sent Events (SSE).

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Agent Orchestration | LangGraph (StateGraph) |
| LLM | Groq (Llama 3.3 70B) — free tier |
| Web Search Tool | DuckDuckGo (no API key needed) |
| Backend | FastAPI + Uvicorn |
| Frontend | Vanilla HTML/CSS/JS |
| Streaming | Server-Sent Events (SSE) |

## Architecture

```
┌──────────────────────────────────────────────┐
│  FastAPI Backend (app.py)                     │
│                                              │
│  ┌─────────────────────────────────────────┐ │
│  │  LangGraph Workflow                     │ │
│  │                                         │ │
│  │  START → Researcher → Analyst → Writer  │ │
│  │             │                           │ │
│  │         search_web()                    │ │
│  │         (DuckDuckGo)                    │ │
│  └─────────────────────────────────────────┘ │
│                                              │
│  SSE Stream → Browser UI                     │
└──────────────────────────────────────────────┘
```

### Key Concepts Demonstrated

- **Multi-agent orchestration** — LangGraph StateGraph manages agent execution flow
- **Tool use** — Researcher agent uses web search as an external tool
- **Shared state** — Agents communicate through a typed state dict (`ResearchState`)
- **Streaming** — Real-time agent status updates via SSE
- **API design** — FastAPI with Pydantic request validation

## Setup

```bash
# Clone
git clone https://github.com/YOUR_USERNAME/multi-agent-research-assistant.git
cd multi-agent-research-assistant

# Install dependencies
pip install -r requirements.txt

# Add your Groq API key (free at console.groq.com)
cp .env.example .env
# Edit .env and add your key

# Run
python -c "import uvicorn; uvicorn.run('app:app', host='127.0.0.1', port=5002)"
```

Open `http://localhost:5002` in your browser.

## Project Structure

```
├── app.py              # FastAPI server + LangGraph workflow + agents
├── static/
│   └── index.html      # Frontend UI with SSE streaming
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
└── README.md
```

## License

MIT
