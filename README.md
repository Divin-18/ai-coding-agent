# Agentic AI Coding Assistant

[Try the live demo](https://agentic-ai-coding-assistant.vercel.app/)

Try “Create hello.py that prints Hello World”, then select **View Code**.

The Vercel deployment uses the frontend directory as its root. The FastAPI function in frontend/api/agent.py plans up to three files per task, generates each file through the LLM Gateway on Render and validates Python and JSON syntax. The gateway uses Groq. Prompts, filenames and relevant source code are sent to these services. Avoid secrets. Gateway rate limits apply.

The hosted workspace lives in tab memory and clears on refresh. The editor is read-only and generated code is never executed. Preview is disabled.

For local development, npm run dev in frontend uses the original Ollama backend at localhost port 8000. The local backend needs the ollama Python package and a running Ollama instance.
