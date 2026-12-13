"""Vercel entry point for the hosted coding agent. No shared disk or code execution."""
import ast
import json
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()
GATEWAY = "https://llm-gateway-api-gebi.onrender.com/chat"


class Task(BaseModel):
    task: str = Field(min_length=1, max_length=1200)
    files: dict[str, str] = Field(default_factory=dict, max_length=20)


def ask(prompt):
    req = Request(GATEWAY, data=json.dumps({"message": prompt}).encode(),
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=75) as result:
            return json.load(result)["response"].strip()
    except HTTPError as exc:
        if exc.code == 429:
            raise HTTPException(429, "Demo quota reached. Wait a minute and try again.")
        raise HTTPException(502, "Gateway unavailable. Try again shortly.")
    except (OSError, ValueError, KeyError):
        raise HTTPException(502, "Gateway did not respond. Please retry.")


def valid(path):
    return len(path) <= 120 and all(
        re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", part)
        for part in path.split("/")
    )


@app.post("/api/agent")
def run_agent(body: Task):
    files = body.files.copy()
    if any(not valid(k) or len(v) > 12000 for k, v in files.items()):
        raise HTTPException(400, "Invalid workspace")
    task = body.task.strip()
    listing = ", ".join(files)[:650]
    plan = ask("Plan a small coding task. Return only relative file paths, one per line, "
               "each prefixed FILE: . Only files to create or edit. Prefer one file, "
               "maximum three. Use index.html with inline CSS and JS for simple web apps "
               "unless a framework is requested. No commentary.\nExisting: " + listing +
               "\nTask: " + task)
    paths = list(dict.fromkeys(
        name for line in plan.splitlines()
        if valid(name := line.removeprefix("FILE:").strip(" `")) and "." in name
    ))
    if not 1 <= len(paths) <= 3 or len(set(paths) | files.keys()) > 20:
        raise HTTPException(422, "Try a smaller task and specify a filename.")
    activities = []
    for path in paths:
        prompt = ("Write complete concise source code only, no markdown. Under 220 tokens. "
                  "Only output the requested file.\nTask: " + task +
                  "\nProject: " + ", ".join(paths) + "\nFile: " + path + "\nExisting code:\n")
        if len(prompt) + len(files.get(path, "")) > 4000:
            raise HTTPException(422, "File too large for this demo. Try a smaller edit.")
        code = ask(prompt + files.get(path, ""))
        code = re.sub(r"^\x60{3}[^\n]*\n|\n?\x60{3}$", "", code).strip()
        try:
            if not code:
                raise ValueError()
            if path.endswith(".py"):
                ast.parse(code)
            if path.endswith(".json"):
                json.loads(code)
        except (ValueError, SyntaxError, RecursionError):
            raise HTTPException(422, "Incomplete code. Try a simpler request.")
        files[path] = code
        activities.append({"tool": "write_file", "path": path, "status": "completed"})
    return {"files": list(files), "contents": files, "activities": activities,
            "success": True, "result": "Generated " + ", ".join(paths)}
