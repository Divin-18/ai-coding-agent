import { useState } from "react";
import Editor from "@monaco-editor/react";
import "./App.css";

const hosted = import.meta.env.PROD;
const API_URL = hosted ? "/api" : "http://localhost:8000";

function App() {
  const [task, setTask] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([]);
  const [contents, setContents] = useState({});
  const [files, setFiles] = useState([]);
  const [activities, setActivities] = useState([]);
  const [selectedFile, setSelectedFile] = useState("");
  const [fileContent, setFileContent] = useState("");
  const [activeTab, setActiveTab] = useState("chat");
  const [showExplorer, setShowExplorer] = useState(false);

  const generateCode = async () => {
    if (!task.trim() || loading) return;

    const prompt = task;

    setLoading(true);
    setTask("");
    setActivities([]);

    setMessages((prev) => [...prev, { role: "user", content: prompt }]);

    try {
      const response = await fetch(`${API_URL}/agent`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ task: prompt, files: contents }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Agent request failed");
      }

      if (hosted) {
        setContents(data.contents);
        if (selectedFile) setFileContent(data.contents[selectedFile] || "");
      }
      setFiles(data.files || []);
      setActivities(data.activities || []);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.result || "Generation completed",
          success: data.success === true,
        },
      ]);
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Error: ${error.message}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const openFile = async (path) => {
    if (hosted) {
      setSelectedFile(path);
      setFileContent(contents[path]);
      setActiveTab("code");
      return;
    }
    try {
      const response = await fetch(
        `${API_URL}/file?path=${encodeURIComponent(path)}`,
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to open file");
      }

      setSelectedFile(path);
      setFileContent(data.content);
      setActiveTab("code");
    } catch (error) {
      alert(error.message);
    }
  };
  const getLanguage = (filename) => {
    const extension = filename.split(".").pop();

    const languages = {
      js: "javascript",
      jsx: "javascript",
      ts: "typescript",
      tsx: "typescript",
      css: "css",
      html: "html",
      json: "json",
      py: "python",
      md: "markdown",
    };

    return languages[extension] || "plaintext";
  };
  const handleViewCode = () => {
    setShowExplorer(true);
    setActiveTab("code");

    if (files.length > 0) {
      const defaultFile =
        files.find((file) => file.endsWith("App.jsx")) || files[0];

      openFile(defaultFile);
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h2>AI Coding Agent</h2>
        <span className="model">{hosted ? "LLM Gateway · Temporary files" : "Llama 3.2 · Local"}</span>
      </header>

      <div className={`layout ${showExplorer ? "" : "explorer-hidden"}`}>
        {showExplorer && (
          <aside className="sidebar">
            <h4>FILE EXPLORER</h4>

            {files.length === 0 && <p className="muted">No generated files</p>}

            {files.map((file) => (
              <div
                className={`file ${selectedFile === file ? "selected" : ""}`}
                key={file}
                onClick={() => openFile(file)}
              >
                📄 {file}
              </div>
            ))}
          </aside>
        )}

        <main className="chat">
          <div className="editor-tabs">
            <button onClick={() => setActiveTab("chat")}>Chat</button>

            <button onClick={() => setActiveTab("code")}>Code</button>
          </div>

          {activeTab === "code" && (
            <div className="editor-container">
              <div className="editor-filename">
                {selectedFile || "Select a file"}
              </div>

              <Editor
                height="100%"
                theme="vs-dark"
                language={getLanguage(selectedFile)}
                value={fileContent}
                options={{
                  readOnly: true,
                  minimap: { enabled: false },
                  fontSize: 14,
                  automaticLayout: true,
                }}
              />
            </div>
          )}
          <div
            className="messages"
            style={{
              display: activeTab === "chat" ? "block" : "none",
            }}
          >
            {messages.length === 0 && (
              <div className="welcome">
                <h1>What do you want to build?</h1>
                <p>Create applications using natural language.</p>

                <button
                  className="suggestion"
                  onClick={() =>
                    setTask(
                      "Create a complete React app using Vite that displays Hello World.",
                    )
                  }
                >
                  Create a React application
                </button>
              </div>
            )}

            {messages.map((message, index) => (
              <div key={index} className={`message ${message.role}`}>
                <strong>{message.role === "user" ? "You" : "AI Agent"}</strong>

                <div className="message-content">
                  <p>{message.content}</p>

                  {message.role === "assistant" && message.success && (
                    <div className="message-actions">
                      <button
                        className="view-code-btn"
                        onClick={handleViewCode}
                      >
                        {"</>"} View Code
                      </button>

                      <button className="preview-btn" disabled>
                        Preview
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="loading">Generating project files...</div>
            )}
          </div>

          <div className="prompt-box">
            <textarea
              value={task}
              onChange={(e) => setTask(e.target.value)}
              placeholder={hosted ? "Describe a small project (up to 3 files). Avoid secrets. Refresh clears files." : "Describe what you want to build..."}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  generateCode();
                }
              }}
            />

            <button onClick={generateCode} disabled={loading || !task.trim()}>
              {loading ? "Generating..." : "Generate ↑"}
            </button>
          </div>
        </main>

        <aside className="activity">
          <h4>AGENT ACTIVITY</h4>

          {loading && <p className="muted">Agent is working...</p>}

          {!loading && activities.length === 0 && (
            <p className="muted">No activity yet</p>
          )}

          {activities.map((item, index) => (
            <div className="activity-item" key={index}>
              <span>{item.status === "completed" ? "✓" : "✕"}</span>
              <div>
                <strong>{item.tool}</strong>
                <p>{item.path}</p>
                {item.error && <p>{item.error}</p>}
              </div>
            </div>
          ))}
        </aside>
      </div>
    </div>
  );
}

export default App;
