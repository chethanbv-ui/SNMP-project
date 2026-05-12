import React, { useState, useRef, useEffect } from 'react';
import { Send, Settings, Activity, Trash2, Shield, Network } from 'lucide-react';
import './index.css';

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  // Settings state
  const [targetHost, setTargetHost] = useState('demo.snmplabs.com');
  const [community, setCommunity] = useState('public');
  const [model, setModel] = useState('llama-3.3-70b-versatile');

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:8080/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_query: userMessage,
          target_host: targetHost,
          community_string: community,
          model_choice: model
        })
      });

      const data = await response.json();
      
      if (!response.ok) {
        throw new Error(data.detail || 'Failed to fetch response');
      }

      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: data.response,
        rawData: data.raw_data,
        oid: data.oid
      }]);
    } catch (error) {
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: `Error: ${error.message}. Ensure the FastAPI backend is running.` 
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const clearChat = () => setMessages([]);

  return (
    <div className="app-container">
      {/* Sidebar */}
      <aside className="sidebar glass-panel">
        <div className="sidebar-header">
          <h1 className="gradient-text">SNMP Agent</h1>
          <p>Intelligent Network Management</p>
        </div>

        <div className="sidebar-section">
          <h2><Network size={18} /> Network Settings</h2>
          <div className="input-group">
            <label>Target Host</label>
            <input 
              type="text" 
              className="glass-input" 
              value={targetHost}
              onChange={(e) => setTargetHost(e.target.value)}
            />
          </div>
          <div className="input-group">
            <label>Community String</label>
            <input 
              type="password" 
              className="glass-input" 
              value={community}
              onChange={(e) => setCommunity(e.target.value)}
            />
          </div>
        </div>

        <div className="sidebar-section">
          <h2><Activity size={18} /> Model Settings</h2>
          <div className="input-group">
            <label>LLM Engine</label>
            <select 
              className="glass-input"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            >
              <option value="llama-3.3-70b-versatile">Llama 3.3 70B (Versatile)</option>
              <option value="llama3-8b-8192">Llama 3 8B (Fast)</option>
            </select>
          </div>
        </div>

        <div style={{ marginTop: 'auto' }}>
          <button className="glass-button danger" style={{ width: '100%' }} onClick={clearChat}>
            <Trash2 size={16} /> Clear Chat History
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content">
        {/* Top Stats */}
        <div className="stats-container">
          <div className="stat-card glass-panel">
            <span className="stat-label">System Status</span>
            <span className="stat-value" style={{ color: 'var(--accent-secondary)' }}>Operational</span>
          </div>
          <div className="stat-card glass-panel">
            <span className="stat-label">Target Network</span>
            <span className="stat-value">{targetHost}</span>
          </div>
          <div className="stat-card glass-panel">
            <span className="stat-label">Active Engine</span>
            <span className="stat-value">{model.split('-')[1].toUpperCase()}</span>
          </div>
        </div>

        {/* Chat Interface */}
        <div className="chat-container glass-panel">
          <div className="chat-messages">
            {messages.length === 0 && (
              <div style={{ margin: 'auto', textAlign: 'center', color: 'var(--text-muted)' }}>
                <Shield size={48} style={{ opacity: 0.5, marginBottom: '1rem' }} />
                <h3>SNMP Intelligence Active</h3>
                <p>Ask me about system uptime, description, or other SNMP metrics.</p>
              </div>
            )}
            
            {messages.map((msg, idx) => (
              <div key={idx} className={`message-wrapper ${msg.role}`}>
                <div className={`message ${msg.role}`}>
                  {msg.content}
                </div>
                {msg.rawData && (
                  <div className="raw-data">
                    <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginBottom: '4px' }}>
                      OID: {msg.oid}
                    </div>
                    {msg.rawData}
                  </div>
                )}
              </div>
            ))}
            
            {isLoading && (
              <div className="typing-indicator">
                <div className="dot"></div>
                <div className="dot"></div>
                <div className="dot"></div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="chat-input-container">
            <form onSubmit={handleSubmit} className="chat-input-form">
              <input
                type="text"
                className="chat-input"
                placeholder="Ask SNMP Agent: 'What is the system uptime?'"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={isLoading}
              />
              <button type="submit" className="send-button" disabled={!input.trim() || isLoading}>
                <Send size={18} />
              </button>
            </form>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
