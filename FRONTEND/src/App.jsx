import { useState } from "react";
import { Send, Bot, Plus, MessageSquare, Settings, User } from "lucide-react";
import "./App.css";

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const sendMessage = async (e) => {
    e.preventDefault();

    if (!input.trim() || loading) return;

    const userMessage = input.trim();

    setMessages((prev) => [
      ...prev,
      { role: "user", content: userMessage },
    ]);

    setInput("");
    setLoading(true);

    try {
      const response = await fetch("http://127.0.0.1:8000/api/v1/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ message: userMessage }),
      });

      if (!response.ok) {
        throw new Error("Failed to get response from AAROMI");
      }

      const data = await response.json();

      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.reply },
      ]);
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Unable to connect to AAROMI. Please check whether the backend is running.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">

      <aside className="sidebar">
        <div className="brand">
          <Bot size={30} />
          <h2>AAROMI</h2>
        </div>

        <button
          className="new-chat"
          onClick={() => setMessages([])}
        >
          <Plus size={18} />
          New Chat
        </button>

        <div className="sidebar-menu">
          <p className="menu-label">WORKSPACE</p>

          <div className="menu-item active">
            <MessageSquare size={18} />
            Chat
          </div>

          <div className="menu-item">
            <User size={18} />
            Personal Knowledge
          </div>

          <div className="menu-item">
            <Settings size={18} />
            Settings
          </div>
        </div>

        <div className="sidebar-footer">
          <div className="status-dot"></div>
          <span>AAROMI is online</span>
        </div>
      </aside>

      <main className="chat-area">

        <header className="topbar">
          <div>
            <h3>AAROMI Assistant</h3>
            <p>Your personal AI companion</p>
          </div>

          <div className="online-badge">
            <span className="status-dot"></span>
            Online
          </div>
        </header>

        <section className="messages-container">

          {messages.length === 0 ? (
            <div className="welcome-screen">
              <div className="welcome-icon">
                <Bot size={42} />
              </div>

              <h1>How can I help you today?</h1>

              <p>
                I'm AAROMI, your personal AI assistant.
                Ask me anything to get started.
              </p>
            </div>
          ) : (
            <div className="messages-list">
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`message-row ${message.role}`}
                >
                  <div className="message-avatar">
                    {message.role === "assistant" ? (
                      <Bot size={19} />
                    ) : (
                      <User size={19} />
                    )}
                  </div>

                  <div className="message-content">
                    <span className="message-author">
                      {message.role === "assistant" ? "AAROMI" : "You"}
                    </span>

                    <p>{message.content}</p>
                  </div>
                </div>
              ))}

              {loading && (
                <div className="message-row assistant">
                  <div className="message-avatar">
                    <Bot size={19} />
                  </div>

                  <div className="message-content">
                    <span className="message-author">AAROMI</span>
                    <p className="typing">Thinking...</p>
                  </div>
                </div>
              )}
            </div>
          )}

        </section>

        <form className="input-container" onSubmit={sendMessage}>
          <input
            type="text"
            placeholder="Message AAROMI..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={loading}
          />

          <button
            type="submit"
            disabled={!input.trim() || loading}
            aria-label="Send message"
          >
            <Send size={19} />
          </button>
        </form>

        <p className="footer-note">
          AAROMI can make mistakes. Verify important information.
        </p>

      </main>
    </div>
  );
}

export default App;