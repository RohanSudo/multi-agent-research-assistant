"""
Multi-Agent Research Assistant — Web App
-----------------------------------------
FastAPI backend + LangGraph workflow + UI.
Uses Server-Sent Events (SSE) to stream agent progress to the UI in real time.
"""

import sys
import os
import json
from typing import TypedDict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from ddgs import DDGS

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(dotenv_path="../.env")

# --- AI SETUP ---
llm = ChatGroq(
    api_key=os.getenv("GROQ_API_KEY"),
    model="llama-3.3-70b-versatile"
)


# --- TOOL: Real web search ---
# This is what makes the researcher agent actually useful.
# Without this, the AI just guesses. With this, it searches the real internet.
def search_web(query, num_results=5):
    """Search DuckDuckGo and return real results. Free, no API key needed."""
    results = DDGS().text(query, max_results=num_results)
    return results


# --- LANGGRAPH STATE ---
class ResearchState(TypedDict):
    topic: str
    sources: list        # NEW: real URLs we found
    research: str
    analysis: str
    report: str


# --- AGENTS ---
def researcher(state):
    """Agent 1: Actually searches the internet, then summarizes what it found."""
    # Step 1: Use the search TOOL to get real data
    raw_results = search_web(state["topic"])

    # Step 2: Format the search results into text the AI can read
    search_data = ""
    sources = []
    for r in raw_results:
        search_data += f"Title: {r['title']}\nSummary: {r['body']}\nURL: {r['href']}\n\n"
        sources.append({"title": r["title"], "url": r["href"]})

    # Step 3: Ask the AI to analyze the REAL search results (not make stuff up)
    response = llm.invoke(
        f"""Based on these REAL search results about "{state['topic']}",
extract and summarize the 5 most important findings.
Only use information from these search results, do not make anything up.

SEARCH RESULTS:
{search_data}

List 5 key findings with brief explanations."""
    )
    return {"research": response.content, "sources": sources}


def analyst(state):
    response = llm.invoke(
        f"""Analyze this research and provide:
1. The 3 most important takeaways
2. Trends or patterns
3. Who this matters to

RESEARCH:
{state['research']}"""
    )
    return {"analysis": response.content}


def writer(state):
    response = llm.invoke(
        f"""Write a professional research briefing in markdown format.

FORMAT:
# Title
## Executive Summary
(3 sentences max)
## Key Findings
(bullet points)
## Implications
(who this affects and how)
## Conclusion
(2-3 sentences)

TOPIC: {state['topic']}
ANALYSIS:
{state['analysis']}

At the end, add a "## Sources" section listing where the information came from."""
    )
    return {"report": response.content}


# --- BUILD THE LANGGRAPH WORKFLOW ---
graph = StateGraph(ResearchState)
graph.add_node("researcher", researcher)
graph.add_node("analyst", analyst)
graph.add_node("writer", writer)
graph.add_edge(START, "researcher")
graph.add_edge("researcher", "analyst")
graph.add_edge("analyst", "writer")
graph.add_edge("writer", END)
workflow = graph.compile()


# --- FASTAPI APP ---
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")


class ResearchRequest(BaseModel):
    topic: str


@app.get("/", response_class=HTMLResponse)
def home():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.post("/research")
def research(req: ResearchRequest):
    """Run the workflow and stream each agent's status to the UI in real time.

    SSE (Server-Sent Events) = the server pushes updates to the browser as they happen.
    Like n8n's execution view where you see each node light up as it runs.
    """
    def generate():
        # stream() gives us each step as it happens
        for step in workflow.stream({"topic": req.topic}):
            # step is a dict like {"researcher": {"research": "..."}}
            # The key is the agent name that just finished
            agent_name = list(step.keys())[0]
            agent_output = step[agent_name]

            # Send an update to the browser
            event = {
                "agent": agent_name,
                "status": "done",
            }

            # If researcher done, include how many sources were found
            if agent_name == "researcher":
                sources = agent_output.get("sources", [])
                event["sources_count"] = len(sources)
                event["sources"] = sources

            # If the writer just finished, include the final report
            if agent_name == "writer":
                event["report"] = agent_output.get("report", "")

            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
