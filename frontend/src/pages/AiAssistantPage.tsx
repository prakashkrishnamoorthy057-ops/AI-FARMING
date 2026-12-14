import React, { useEffect, useState } from 'react';
import { Bot, Send, Mic, User as UserIcon } from 'lucide-react';
import api from '../services/api';
import { useLanguage } from '../contexts/LanguageContext';
import { useToast } from '../contexts/ToastContext';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';

interface ChatMsg {
  id?: number;
  role: 'user' | 'assistant';
  content: string;
}

const SUGGESTED_QUESTIONS = [
  'என் பயிர் இலைகள் ஏன் மஞ்சளாக மாறுகின்றன?',
  'எந்தப் பயிர் என் மண்ணுக்கு ஏற்றது?',
  'எப்போது தண்ணீர் பாய்ச்ச வேண்டும்?',
  'இன்றைய சந்தை விலை என்ன?',
];

export const AiAssistantPage: React.FC = () => {
  const { lang } = useLanguage();
  const { showToast } = useToast();
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [geminiReady, setGeminiReady] = useState(false);

  useEffect(() => {
    api.get('/chat').then((res) => {
      setMessages(res.data.messages || []);
      setGeminiReady(Boolean(res.data.gemini_configured));
    });
  }, []);

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setMessages((prev) => [...prev, { role: 'user', content: trimmed }]);
    setInput('');
    setSending(true);
    try {
      const res = await api.post('/chat', { message: trimmed, language: lang });
      setMessages((prev) => [...prev, { role: 'assistant', content: res.data.reply }]);
    } catch (err: any) {
      showToast(
        err?.response?.data?.error?.message || 'GEMINI_API_KEY is not configured on the backend.',
        'error'
      );
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-4 animate-fade-in-up">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#166534]">
            {lang === 'ta' ? 'AI விவசாய உதவியாளர்' : 'AI Farming Assistant'}
          </h1>
          <p className="text-sm text-[#6B7280]">
            {lang === 'ta'
              ? 'தமிழ் மற்றும் ஆங்கிலத்தில் உங்கள் விவசாய சந்தேகங்களைக் கேளுங்கள்'
              : 'Ask farming questions in Tamil or English'}
          </p>
        </div>
        <Badge variant={geminiReady ? 'green' : 'amber'}>
          {geminiReady ? 'Gemini API Connected' : 'Demo Assistant (Set GEMINI_API_KEY on backend)'}
        </Badge>
      </div>

      {/* Suggested Questions */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_QUESTIONS.map((q) => (
          <button
            key={q}
            onClick={() => sendMessage(q)}
            className="text-xs font-semibold px-3 py-1.5 rounded-full bg-white border border-emerald-200 text-[#166534] hover:bg-emerald-50 cursor-pointer transition-colors"
          >
            {q}
          </button>
        ))}
      </div>

      <Card className="flex flex-col h-[540px]">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center text-[#6B7280] space-y-2">
              <Bot className="w-12 h-12 text-[#22C55E]" />
              <p className="text-sm font-medium">
                {lang === 'ta'
                  ? 'வணக்கம்! மேலே உள்ள கேள்விகளில் ஒன்றைத் தேர்ந்தெடுக்கவும் அல்லது உங்கள் கேள்வியைத் தட்டச்சு செய்யவும்.'
                  : 'Hello! Pick a suggested question above or type your farming query below.'}
              </p>
            </div>
          )}
          {messages.map((m, i) => (
            <div
              key={i}
              className={`flex items-start gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {m.role === 'assistant' && (
                <div className="w-8 h-8 rounded-full bg-[#166534] text-white flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
              )}
              <div
                className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  m.role === 'user'
                    ? 'bg-[#166534] text-white rounded-br-none'
                    : 'bg-[#F8FAF7] border border-emerald-100 text-[#1F2937] rounded-bl-none'
                }`}
              >
                {m.content}
              </div>
              {m.role === 'user' && (
                <div className="w-8 h-8 rounded-full bg-emerald-100 text-[#166534] flex items-center justify-center shrink-0">
                  <UserIcon className="w-4 h-4" />
                </div>
              )}
            </div>
          ))}
          {sending && (
            <div className="text-xs text-[#6B7280] italic">AI Assistant is thinking...</div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="p-3 border-t border-emerald-100 flex items-center gap-2 bg-white rounded-b-2xl"
        >
          <button
            type="button"
            onClick={() => showToast('Voice input UI ready — connect Web Speech API in browser', 'info')}
            className="p-2.5 rounded-xl border border-emerald-100 text-[#166534] hover:bg-emerald-50 cursor-pointer"
            title="Microphone"
          >
            <Mic className="w-4 h-4" />
          </button>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={lang === 'ta' ? 'உங்கள் கேள்வியை இங்கே தட்டச்சு செய்யவும்...' : 'Type your farming question...'}
            className="flex-1 px-4 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-[#166534]"
          />
          <Button type="submit" disabled={sending || !input.trim()}>
            <Send className="w-4 h-4" />
          </Button>
        </form>
      </Card>
    </div>
  );
};
