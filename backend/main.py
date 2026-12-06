from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from tools import read_file

from agent import run_agent
from tools import list_files

app = FastAPI(
    title="Ollama Coding Agent",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class AgentRequest(BaseModel):
    task: str


@app.get("/")
def health_check():
    return {
        "message": "Ollama coding agent is running"
    }


@app.get("/file")
def get_file(path: str):

    content = read_file(path)

    if isinstance(content, dict):
        raise HTTPException(
            status_code=404,
            detail=content.get("error")
        )

    return {
        "path": path,
        "content": content
    }


@app.post("/agent")
def execute_agent(request: AgentRequest):

    try:

        return run_agent(request.task)

    except Exception as e:

        print("Agent error:", str(e))

        raise HTTPException(
            status_code=500,
            detail="Agent execution failed"
        )