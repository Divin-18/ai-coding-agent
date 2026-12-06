import os
from pathlib import Path

WORKSPACE = Path(__file__).parent / "workspace"
WORKSPACE = WORKSPACE.resolve()
WORKSPACE.mkdir(exist_ok=True)

BLOCKED = {
    ".git",
    ".env",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build"
}


def safe_path(path):
    target = (WORKSPACE / path).resolve()

    if not target.is_relative_to(WORKSPACE):
        raise ValueError("Access denied")

    for part in target.relative_to(WORKSPACE).parts:
        if part in BLOCKED or part.startswith(".env"):
            raise ValueError("Restricted path")

    return target


def list_files():
    files = []

    for root, dirs, filenames in os.walk(WORKSPACE):

        dirs[:] = [
            d for d in dirs
            if d not in BLOCKED
            and not d.startswith(".env")
        ]

        for filename in filenames:
            path = Path(root) / filename

            try:
                safe_path(str(path.relative_to(WORKSPACE)))
                files.append(str(path.relative_to(WORKSPACE)))
            except ValueError:
                continue

            if len(files) >= 500:
                return files

    return files


def read_file(path):
    target = safe_path(path)

    if not target.is_file():
        return {"error": "File not found"}

    if target.stat().st_size > 200_000:
        return {"error": "File is too large"}

    return target.read_text(encoding="utf-8")


def write_file(path, content):
    target = safe_path(path)

    target.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    target.write_text(
        content,
        encoding="utf-8"
    )

    return {
        "success": True,
        "message": f"File updated: {path}"
    }


def search_code(query):
    results = []

    for file in list_files():
        try:
            content = read_file(file)

            if not isinstance(content, str):
                continue

            for number, line in enumerate(
                content.splitlines(), start=1
            ):
                if query.lower() in line.lower():
                    results.append({
                        "file": file,
                        "line": number,
                        "content": line[:500]
                    })

                if len(results) >= 100:
                    return results

        except Exception:
            continue

    return results


TOOL_FUNCTIONS = {
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file,
    "search_code": search_code
}


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List all project files",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read an existing project file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string"
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or update a project file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string"
                    },
                    "content": {
                        "type": "string"
                    }
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_code",
            "description": "Search for code across project files",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string"
                    }
                },
                "required": ["query"]
            }
        }
    }
]