
import json
import os
import re
import ast

from ollama import Client
from dotenv import load_dotenv
from tools import (
    write_file,
    read_file,
    safe_path,
    list_files
)

load_dotenv()

MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")

client = Client(
    host=os.getenv(
        "OLLAMA_HOST",
        "http://localhost:11434"
    ),
    timeout=180.0
)

SYSTEM_PROMPT = """
You are an AI coding assistant.

Generate complete and correct source code
based on the user's request.

Return only source code.
Do not include markdown code blocks.
Do not include explanations.
Never return incomplete code.
"""


def ask_model(system_prompt, task):

    response = client.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": task
            }
        ],
        options={
            "temperature": 0,
            "num_ctx": 8192
        }
    )

    return response.message.content.strip()


def generate_plan(task):

    existing_files = list_files()

    error = ""
    previous_response = ""

    for attempt in range(1, 4):

        print(f"\nPlanning attempt: {attempt}/3")

        response = ask_model(
            """
            You are a software project planner.

            Your responsibility is to identify files
            needed to complete a coding task.

            Rules:
            - Understand the user's requirements.
            - Identify the appropriate technology.
            - For new projects, identify required files.
            - For existing projects, identify files
              that need to be created or modified.
            - Include necessary configuration files.
            - Avoid unnecessary files.
            - Do not generate source code.
            - Return one file path per line.
            - Prefix every file path with FILE:

            Example output:
            FILE: package.json
            FILE: index.html
            FILE: src/main.jsx
            FILE: src/App.jsx
            """,
            f"""
            USER REQUEST:
            {task}

            EXISTING WORKSPACE FILES:
            {existing_files}

            PREVIOUS RESPONSE:
            {previous_response}

            PREVIOUS ERROR:
            {error}

            Return the required file paths only.
            """
        )

        print("\nRaw planning response:")
        print(response)

        files = []

        pattern = (
            r"(?<![\w./\\-])"
            r"(?:[\w@.-]+[/\\])*"
            r"[\w@.-]+\.[a-zA-Z0-9]+"
            r"(?![\w./\\-])"
        )

        for line in response.splitlines():

            line = line.strip()

            if line.startswith("```"):
                continue

            matches = re.findall(pattern, line)

            for filename in matches:

                filename = filename.replace("\\", "/")

                try:

                    safe_path(filename)

                    if filename not in files:
                        files.append(filename)

                except ValueError:
                    continue

        if files:

            print("\nGenerated plan:")

            for filename in files:
                print(filename)

            return files

        error = (
            "No valid file paths found. "
            "Return actual relative file paths, "
            "not source code or explanations."
        )

        previous_response = response

        print(error)

    raise ValueError(
        "Unable to generate a valid project plan "
        "after 3 attempts"
    )


def clean_code(content):

    content = re.sub(
        r"^```[^\n]*\n",
        "",
        content
    )

    content = re.sub(
        r"\n?```$",
        "",
        content
    )

    return content.strip()


def run_agent(task):

    print("\nUser task:", task)
    print("Model:", MODEL)

    files = generate_plan(task)

    print("\nExecution plan:")

    for filename in files:
        print(filename)

    activities = []
    generated_files = {}

    for filename in files:

        print(f"\nGenerating: {filename}")

        existing_content = read_file(filename)

        if not isinstance(existing_content, str):

            if safe_path(filename).exists():
                raise ValueError(
                    f"Cannot read {filename}"
                )

            existing_content = ""

        content = ask_model(
            SYSTEM_PROMPT,
            f"""
            User request:
            {task}

            Project files:
            {files}

            Previously generated files:
            {generated_files}

            Current file:
            {filename}

            Existing content:
            {existing_content}

            Generate only the complete content
            for the current file.

            Ensure compatibility with the
            other project files.
            """
        )

        content = clean_code(content)

        if not content:
            raise ValueError(
                f"Empty content for {filename}"
            )

        if filename.endswith(".py"):
            ast.parse(content)

        if filename.endswith(".json"):
            json.loads(content)

        result = write_file(filename, content)

        saved_content = read_file(filename)

        if saved_content != content:
            raise ValueError(
                f"Verification failed: {filename}"
            )

        generated_files[filename] = content

        activities.append({
            "tool": "write_file",
            "path": filename,
            "status": "completed"
        })

        print(f"Successfully saved: {filename}")

    return {
        "success": True,
        "result": "Project files generated successfully",
        "files": files,
        "activities": activities
    }

if __name__ == "__main__":

    print("AI Coding Agent Started")
    print(f"Model: {MODEL}")

    while True:

        task = input("\nYou: ")

        if task.lower() in ["exit", "quit"]:
            break

        try:
            result = run_agent(task)
            print("\nAgent:", result["result"])

        except Exception as e:
            print("Error:", str(e))
