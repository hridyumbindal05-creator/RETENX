import React, { useEffect, useState } from 'react';
import { Bot, Send } from 'lucide-react';
import { apiFetch } from '../api/client';

interface Message {
  role: 'user' | 'assistant';
  text: string;
  mode?: string;
  refs?: string[];
}

export const AIAssistant: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      text: 'Hello! I am RETENX AI. Ask me any business question about customer churn, revenue at risk, segments, or retention strategy. All answers are grounded in live database metrics.',
    },
  ]);
  const [input, setInput] = useState('');
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    apiFetch('/ai/suggestions').then((res) => setSuggestions(res.suggested_questions || []));
  }, []);

  const sendQuestion = async (q: string) => {
    if (!q.trim() || loading) return;
    setMessages((prev) => [...prev, { role: 'user', text: q }]);
    setInput('');
    setLoading(true);
    try {
      const res = await apiFetch('/ai/ask', {
        method: 'POST',
        body: JSON.stringify({ question: q }),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.answer,
          mode: res.mode,
          refs: res.metric_references,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [...prev, { role: 'assistant', text: `Error: ${err.message}` }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">RETENX AI Business Assistant</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Grounded Q&A powered by Gemini API (when configured) with automatic Offline SQL Analytical fallback
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {suggestions.map((s) => (
          <button
            key={s}
            onClick={() => sendQuestion(s)}
            className="px-3 py-1.5 rounded-full text-xs bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 hover:border-teal-500 transition-colors"
          >
            {s}
          </button>
        ))}
      </div>

      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-col h-[480px]">
        <div className="flex-1 p-4 space-y-4 overflow-y-auto">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[85%] rounded-xl px-4 py-3 text-sm whitespace-pre-wrap ${
                  m.role === 'user'
                    ? 'bg-teal-600 text-white'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100'
                }`}
              >
                {m.role === 'assistant' && (
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold text-teal-600 dark:text-teal-400 mb-1">
                    <Bot className="w-3.5 h-3.5" /> RETENX AI {m.mode ? `(${m.mode})` : ''}
                  </div>
                )}
                {m.text}
                {m.refs && m.refs.length > 0 && (
                  <p className="text-[10px] text-slate-500 mt-2">Sources: {m.refs.join(', ')}</p>
                )}
              </div>
            </div>
          ))}
          {loading && <div className="text-xs text-slate-400">Analyzing live database metrics...</div>}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendQuestion(input);
          }}
          className="p-3 border-t border-slate-200 dark:border-slate-800 flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a business question..."
            className="flex-1 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-teal-600 hover:bg-teal-500 text-white flex items-center gap-1.5 text-sm font-medium"
          >
            <Send className="w-4 h-4" /> Ask
          </button>
        </form>
      </div>
    </div>
  );
};
