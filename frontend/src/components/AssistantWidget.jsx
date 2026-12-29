import React, { useState } from 'react';
import { Bot, Send, Sparkles, X } from 'lucide-react';
import { api } from '../api/client';

export default function AssistantWidget() {
  const [open, setOpen] = useState(false);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Hi CUCEK! Ask me about Pulincunnu hostels, SWTD ferry / bus schedules, canteen menu, campus facilities, or events. I only cite verified platform records.',
      citations: [],
    },
  ]);

  const ask = async (e) => {
    e.preventDefault();
    const q = question.trim();
    if (!q || loading) return;
    setMessages((m) => [...m, { role: 'user', text: q }]);
    setQuestion('');
    setLoading(true);
    try {
      const res = await api.post('/community/assistant/', { question: q }, { auth: false });
      setMessages((m) => [
        ...m,
        { role: 'assistant', text: res.answer, citations: res.citations || [], grounded: res.grounded },
      ]);
    } catch (err) {
      setMessages((m) => [...m, { role: 'assistant', text: err.message, citations: [] }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <button type="button" className="assistant-fab" onClick={() => setOpen((o) => !o)}>
        <Sparkles size={17} />
        <span>Ask CUCEK AI</span>
      </button>

      {open && (
        <div className="assistant-drawer" role="dialog" aria-label="CUCEK Grounded Campus Assistant">
          <div
            style={{
              padding: '12px 16px',
              background: '#08130d',
              borderBottom: '1px solid var(--border-subtle)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Bot size={18} color="#34d399" />
              <div>
                <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>CUCEK Campus Assistant</div>
                <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>Grounded strictly in verified database records</div>
              </div>
            </div>
            <button type="button" onClick={() => setOpen(false)} style={{ background: 'none', border: 'none', color: '#a4c3b2', cursor: 'pointer' }}>
              <X size={18} />
            </button>
          </div>

          <div style={{ flex: 1, overflowY: 'auto', padding: 14, display: 'flex', flexDirection: 'column', gap: 10 }}>
            {messages.map((m, idx) => (
              <div
                key={idx}
                style={{
                  alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
                  maxWidth: '90%',
                  padding: '10px 12px',
                  borderRadius: 12,
                  background: m.role === 'user' ? 'rgba(16, 185, 129, 0.2)' : '#09140e',
                  border: '1px solid var(--border-subtle)',
                  fontSize: '0.84rem',
                  whiteSpace: 'pre-line',
                }}
              >
                <div>{m.text}</div>
                {m.citations && m.citations.length > 0 && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginTop: 8 }}>
                    {m.citations.map((c, i) => (
                      <span key={i} className="badge" style={{ fontSize: '0.68rem', padding: '2px 7px' }}>
                        {c.label}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          <form onSubmit={ask} style={{ padding: 10, borderTop: '1px solid var(--border-subtle)', display: 'flex', gap: 8 }}>
            <input
              className="input"
              placeholder="e.g. ferry schedule, canteen food, hostel..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button type="submit" className="btn btn-primary btn-sm" disabled={loading}>
              <Send size={15} />
            </button>
          </form>
        </div>
      )}
    </>
  );
}
