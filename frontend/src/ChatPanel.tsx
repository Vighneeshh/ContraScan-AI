// frontend/src/ChatPanel.tsx
import React, { useState } from 'react';
import { Send, Loader2, Bot, User } from 'lucide-react';
import { API_BASE_URL } from './api';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

interface ChatPanelProps {
  contractId: string;
}

export const ChatPanel: React.FC<ChatPanelProps> = ({ contractId }) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userQuestion = input;
    setInput('');
    setIsLoading(true);

    // Append the user's message to the chat layout instantly
    const updatedMessages = [...messages, { role: 'user', content: userQuestion } as Message];
    setMessages(updatedMessages);

    // Append a temporary blank message frame for the oncoming AI text stream
    setMessages((prev) => [...prev, { role: 'assistant', content: '' }]);

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contractId, question: userQuestion }),
      });

      if (!response.ok) {
        throw new Error(`Chat request failed with status ${response.status}`);
      }
      if (!response.body) throw new Error('No stream body received.');

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let accumulatedAnswer = '';
      let buffer = '';
      let streamFinished = false;

      // Stream processing loop
      while (!streamFinished) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const dataStr = line.slice(6).trim();
            if (dataStr === '[DONE]') {
              // Stop BOTH loops and release the connection
              streamFinished = true;
              await reader.cancel();
              break;
            }
            if (!dataStr) continue;

            try {
              const parsed = JSON.parse(dataStr);
              if (parsed.error) {
                throw new Error(parsed.error);
              }
              if (parsed.text) {
                accumulatedAnswer += parsed.text;

                // Dynamically update the very last message in the array as data flows in
                setMessages((prev) => {
                  const next = [...prev];
                  next[next.length - 1] = { role: 'assistant', content: accumulatedAnswer };
                  return next;
                });
              }
            } catch (err) {
              if (err instanceof SyntaxError) {
                // Ignore malformed JSON fragments
                continue;
              }
              throw err;
            }
          }
        }
      }
    } catch (error) {
      console.error(error);
      setMessages((prev) => {
        const last = prev[prev.length - 1];
        if (last?.role === 'assistant' && last.content === '') {
          return [...prev.slice(0, -1), { role: 'assistant', content: 'Error streaming chat response.' }];
        }
        return prev;
      });
      alert('Error streaming chat response.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-[500px] bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      {/* Top Banner */}
      <div className="px-6 py-4 border-b border-gray-100 bg-gray-50/50 flex items-center gap-2">
        <Bot className="h-5 w-5 text-blue-600" />
        <h3 className="font-semibold text-gray-800">Ask Contract AI</h3>
      </div>

      {/* Message Feed Window */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4 bg-gray-50/30">
        {messages.length === 0 && (
          <div className="text-center text-gray-400 text-sm mt-10">
            Ask anything about this document. E.g., "What is the notice period for termination?" or "Are there any indemnity caps?"
          </div>
        )}
        
        {messages.map((msg, index) => (
          <div key={index} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role !== 'user' && (
              <div className="h-8 w-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 shrink-0">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div className={`p-3 rounded-xl text-sm max-w-[75%] whitespace-pre-line ${
              msg.role === 'user' ? 'bg-blue-600 text-white rounded-tr-none' : 'bg-white border border-gray-200 text-gray-800 rounded-tl-none shadow-sm'
            }`}>
              {msg.content === '' ? <Loader2 className="h-4 w-4 animate-spin text-blue-500" /> : msg.content}
            </div>
            {msg.role === 'user' && (
              <div className="h-8 w-8 rounded-full bg-gray-200 flex items-center justify-center text-gray-600 shrink-0">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Input Action Form bar */}
      <form onSubmit={sendMessage} className="p-4 border-t border-gray-100 bg-white flex gap-2">
        <input 
          type="text" 
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type your question here..."
          className="flex-1 text-sm border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:border-blue-500"
          disabled={isLoading}
        />
        <button 
          type="submit" 
          className="bg-blue-600 hover:bg-blue-700 text-white rounded-lg p-2 px-4 flex items-center gap-2 text-sm font-medium transition-colors"
          disabled={isLoading}
        >
          {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
        </button>
      </form>
    </div>
  );
};