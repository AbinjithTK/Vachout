import { useState, useRef, useEffect } from 'react';
import { postChat } from '../api/client';

interface Props { seriesId: number; }
interface Msg { role: 'user' | 'model'; text: string; engine?: string; }

const SUGGESTIONS = [
  "Who was the weakest player and why?",
  "What should we practice before next match?",
  "Break down our economy management",
  "Which rounds did we throw?",
  "How can we improve our attack side?",
  "Give me a 30-min practice plan",
  "Compare our attack vs defense performance",
];

const ENGINE_LABELS: Record<string, { label: string; color: string }> = {
  strands: { label: 'STRANDS AGENT', color: '#8b5cf6' },
  gemini: { label: 'GEMINI AI', color: '#00d4aa' },
  'rule-based': { label: 'ANALYTICS', color: '#ecb22e' },
};

export default function CoachChat({ seriesId }: Props) {
  const [messages, setMessages] = useState<Msg[]>([
    { role: 'model', text: "I'm VACHOUT, your AI coach. I've analyzed this match — ask me anything about player performance, strategy, or what to practice next." }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const send = async (text: string) => {
    if (!text.trim() || loading) return;
    const userMsg: Msg = { role: 'user', text: text.trim() };
    const updated = [...messages, userMsg];
    setMessages(updated);
    setInput('');
    setLoading(true);
    try {
      const res = await postChat(seriesId, updated.slice(1)); // skip initial greeting
      setMessages(prev => [...prev, { role: 'model', text: res.reply, engine: res.engine }]);
    } catch {
      setMessages(prev => [...prev, { role: 'model', text: "Couldn't reach the AI. Try again in a moment." }]);
    }
    setLoading(false);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 80px)' }}>
      <h2 style={{ fontSize: 22, fontWeight: 700, color: '#ff4655', marginBottom: 12, textTransform: 'uppercase', letterSpacing: 2 }}>
        AI Coach Chat
      </h2>
      <p style={{ color: '#5a6672', fontSize: 12, marginBottom: 16 }}>
        Powered by Gemini AI · Ask about players, strategy, economy, or practice drills
      </p>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 10, paddingRight: 8 }}>
        {messages.map((m, i) => (
          <div key={i} style={{
            alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
            maxWidth: '75%',
            background: m.role === 'user' ? '#ff465522' : '#1f2d3d',
            border: m.role === 'user' ? '1px solid #ff465544' : '1px solid #253545',
            borderRadius: m.role === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
            padding: '12px 16px',
          }}>
            {m.role === 'model' && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                <span style={{ fontSize: 10, color: '#ff4655', fontWeight: 700, letterSpacing: 1 }}>VACHOUT</span>
                {m.engine && ENGINE_LABELS[m.engine] && (
                  <span style={{
                    fontSize: 9, padding: '1px 6px', borderRadius: 3,
                    background: ENGINE_LABELS[m.engine].color + '22',
                    color: ENGINE_LABELS[m.engine].color,
                    fontWeight: 600, letterSpacing: 0.5,
                  }}>{ENGINE_LABELS[m.engine].label}</span>
                )}
              </div>
            )}
            <div style={{ fontSize: 14, color: '#ece8e1', lineHeight: 1.6, whiteSpace: 'pre-wrap' }}>{m.text}</div>
          </div>
        ))}
        {loading && (
          <div style={{ alignSelf: 'flex-start', background: '#1f2d3d', border: '1px solid #253545', borderRadius: '16px 16px 16px 4px', padding: '12px 16px' }}>
            <div style={{ fontSize: 10, color: '#ff4655', fontWeight: 700, marginBottom: 4, letterSpacing: 1 }}>VACHOUT</div>
            <div style={{ color: '#8b978f', fontSize: 14 }}>Thinking...</div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggestions */}
      {messages.length <= 2 && (
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', margin: '12px 0' }}>
          {SUGGESTIONS.map((s, i) => (
            <button key={i} onClick={() => send(s)} style={{
              background: '#1a2634', border: '1px solid #253545', borderRadius: 20,
              padding: '6px 14px', color: '#8b978f', fontSize: 12, cursor: 'pointer',
            }}>{s}</button>
          ))}
        </div>
      )}

      {/* Input */}
      <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && send(input)}
          placeholder="Ask your AI coach..."
          style={{
            flex: 1, background: '#1a2634', border: '1px solid #253545', borderRadius: 8,
            padding: '12px 16px', color: '#ece8e1', fontSize: 14, outline: 'none',
          }}
        />
        <button onClick={() => send(input)} disabled={loading || !input.trim()} style={{
          background: '#ff4655', color: '#fff', border: 'none', borderRadius: 8,
          padding: '12px 20px', cursor: 'pointer', fontWeight: 700, fontSize: 14,
          opacity: loading || !input.trim() ? 0.5 : 1,
        }}>Send</button>
      </div>
    </div>
  );
}
