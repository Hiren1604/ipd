'use client'

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { useChat } from '@ai-sdk/react'
import { AnimatePresence, motion } from 'framer-motion'
import { Send, Sparkles, Scale } from 'lucide-react'
import { useState, useEffect } from 'react'
import Markdown from "react-markdown"

// Component to parse and display precedents in a structured card format
const PrecedentDisplay = ({ content }: { content: string }) => {
  type Precedent = {
    number: number;
    case_title: string;
    court: string;
    date: string;
    bench: string;
    equivalent_citations: string[];
    case_facts: string;
  };

  const normalizeValue = (value: string) => value || 'Not recorded';

  const parsePrecedents = (text: string): Precedent[] => {
    const precedents: Precedent[] = [];
    // Split by precedent headers, also handle cases where precedents are separated by blank lines
    const sections = text.split(/###\s*Precedent\s*/i);

    sections.forEach(section => {
      const headerMatch = section.match(/^(\d+):\s*([^\n]+)/);
      if (!headerMatch) return;

      const number = Number(headerMatch[1]);
      const case_title = headerMatch[2].trim();
      const details = section.slice(headerMatch[0].length).split('\n').map(line => line.trim()).filter(Boolean);

      const precedent: Precedent = {
        number,
        case_title,
        court: '',
        date: '',
        bench: '',
        equivalent_citations: [],
        case_facts: ''
      };

      let currentKey = '';
      let currentValue = '';

      details.forEach(line => {
        if (!line.includes(':')) {
          // Continuation of previous value (multi-line)
          if (currentKey && line.trim()) {
            currentValue += ' ' + line.trim();
          }
          return;
        }

        // Save previous key-value pair if exists
        if (currentKey) {
          const key = currentKey.toLowerCase().trim();
          if (key.startsWith('court')) precedent.court = currentValue.trim();
          else if (key.startsWith('date')) precedent.date = currentValue.trim();
          else if (key.startsWith('bench')) precedent.bench = currentValue.trim();
          else if (key.startsWith('equivalent_citations') || key.startsWith('equivalent citations')) {
            precedent.equivalent_citations = currentValue.split('|').map(c => c.trim()).filter(Boolean);
          }
          else if (key.startsWith('case facts') || key.startsWith('case summary') || key.startsWith('case_facts') || key.startsWith('facts') || key.startsWith('explanation')) {
            precedent.case_facts = currentValue.trim();
          }
        }

        // Start new key-value pair
        const [rawKey, ...rest] = line.split(':');
        currentKey = rawKey.trim();
        currentValue = rest.join(':').trim();
      });

      // Handle last key-value pair
      if (currentKey) {
        const key = currentKey.toLowerCase().trim();
        if (key.startsWith('court')) precedent.court = currentValue.trim();
        else if (key.startsWith('date')) precedent.date = currentValue.trim();
        else if (key.startsWith('bench')) precedent.bench = currentValue.trim();
        else if (key.startsWith('equivalent_citations') || key.startsWith('equivalent citations')) {
          precedent.equivalent_citations = currentValue.split('|').map(c => c.trim()).filter(Boolean);
        }
        else if (key.startsWith('case facts') || key.startsWith('case summary') || key.startsWith('case_facts')) {
          precedent.case_facts = currentValue.trim();
        }
      }

      precedents.push(precedent);
    });

    return precedents;
  };

  const precedents = parsePrecedents(content);

  // If no structured precedents found, check if it's a conversational response
  if (precedents.length === 0) {
    // Check if content looks like a structured precedent format
    const hasPrecedentFormat = /###\s*Precedent/i.test(content);
    
    if (!hasPrecedentFormat) {
      // This is a conversational response - display as formatted text with markdown support
      return (
        <div className="text-gray-300 leading-relaxed prose prose-invert max-w-none">
          <Markdown
            components={{
              p: ({ children }) => <p className="mb-4 leading-relaxed">{children}</p>,
              strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
              em: ({ children }) => <em className="italic">{children}</em>,
              ul: ({ children }) => <ul className="list-disc list-inside mb-4 space-y-2">{children}</ul>,
              ol: ({ children }) => <ol className="list-decimal list-inside mb-4 space-y-2">{children}</ol>,
              li: ({ children }) => <li className="ml-4">{children}</li>,
            }}
          >
            {content}
          </Markdown>
        </div>
      );
    }
    
    // Has precedent format but parsing failed - show raw content with markdown
    return (
      <div className="text-gray-300 leading-relaxed prose prose-invert max-w-none">
        <Markdown
          components={{
            p: ({ children }) => <p className="mb-3 leading-relaxed">{children}</p>,
            strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
          }}
        >
          {content}
        </Markdown>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {precedents.map((precedent) => (
        <div key={precedent.number} className="bg-[#1a1a1a] border border-gray-800 rounded-xl p-6 space-y-4 shadow-sm">
          <div className="pb-4 border-b border-gray-800">
            <div className="text-lg font-semibold text-white leading-tight">
              <Markdown
                components={{
                  p: ({ children }) => <span>{children}</span>,
                  strong: ({ children }) => <strong className="font-bold">{children}</strong>,
                }}
              >
                {normalizeValue(precedent.case_title)}
              </Markdown>
            </div>
          </div>

          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <p className="text-xs text-gray-500 mb-1.5 font-medium">Court</p>
              <div className="text-gray-200 text-sm leading-relaxed">
                <Markdown
                  components={{
                    p: ({ children }) => <span>{children}</span>,
                    strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
                  }}
                >
                  {normalizeValue(precedent.court)}
                </Markdown>
              </div>
            </div>
            <div>
              <p className="text-xs text-gray-500 mb-1.5 font-medium">Date</p>
              <div className="text-gray-200 text-sm leading-relaxed">
                <Markdown
                  components={{
                    p: ({ children }) => <span>{children}</span>,
                    strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
                  }}
                >
                  {normalizeValue(precedent.date)}
                </Markdown>
              </div>
            </div>
            <div>
              <p className="text-xs text-gray-500 mb-1.5 font-medium">Bench</p>
              <div className="text-gray-200 text-sm leading-relaxed">
                <Markdown
                  components={{
                    p: ({ children }) => <span>{children}</span>,
                    strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
                  }}
                >
                  {normalizeValue(precedent.bench)}
                </Markdown>
              </div>
            </div>
          </div>

          <div>
            <p className="text-xs text-gray-500 mb-2 font-medium">Equivalent Citations</p>
            <div className="flex flex-wrap gap-2">
              {precedent.equivalent_citations.length > 0
                ? precedent.equivalent_citations.map((citation, idx) => (
                  <span key={idx} className="px-3 py-1.5 rounded-md border border-gray-700 text-gray-200 text-sm bg-gray-900/50 font-mono">
                    {citation}
                  </span>
                ))
                : <p className="text-gray-400 text-sm">Not recorded</p>
              }
            </div>
          </div>

          {precedent.case_facts && (
            <div className="pt-2">
              <p className="text-xs text-gray-500 mb-2 font-medium">Case Facts & Explanation</p>
              <div className="text-gray-300 text-sm leading-relaxed prose prose-invert max-w-none">
                <Markdown
                  components={{
                    p: ({ children }) => <p className="mb-3 leading-relaxed">{children}</p>,
                    strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
                  }}
                >
                  {precedent.case_facts}
                </Markdown>
              </div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

export default function ChatInterface() {
  const [inputValue, setInputValue] = useState('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  
  const { messages, sendMessage, setMessages, error, status } = useChat({
    api: '/api/chat',
    onResponse: () => {
      setIsTyping(false);
      setErrorMessage(null);
      console.log('Response received, messages:', messages);
      console.log('Status:', status);
    },
    onError: (error) => {
      setIsTyping(false);
      console.error('Chat error:', error);
      
      // Handle 429 rate limit errors
      if (error.message?.includes('429') || error.message?.includes('quota') || error.message?.includes('rate limit')) {
        setErrorMessage('API quota exceeded. Please wait a moment and try again, or check your Gemini API plan and billing details.');
      } else {
        setErrorMessage('Failed to get response. Please try again.');
      }
    }
  });

  // Debug: Log messages when they change
  useEffect(() => {
    console.log('=== MESSAGES DEBUG ===');
    console.log('Messages count:', messages.length);
    console.log('Status:', status);
    console.log('All messages:', JSON.stringify(messages, null, 2));
    if (messages.length > 0) {
      const lastMsg = messages[messages.length - 1];
      console.log('Last message ID:', lastMsg.id);
      console.log('Last message role:', lastMsg.role);
      console.log('Last message content:', lastMsg.content);
      console.log('Last message content length:', lastMsg.content?.length);
    }
    console.log('=====================');
  }, [messages, status]);

  // Also check for errors from the useChat hook
  useEffect(() => {
    if (error) {
      setIsTyping(false);
      const errorMsg = error.message || 'An error occurred';
      if (errorMsg.includes('429') || errorMsg.includes('quota') || errorMsg.includes('rate limit')) {
        setErrorMessage('API quota exceeded. Please wait a moment and try again, or check your Gemini API plan and billing details.');
      } else {
        setErrorMessage(`Error: ${errorMsg}`);
      }
    }
  }, [error]);

  const [isTyping, setIsTyping] = useState(false);
  const [typingMessage, setTypingMessage] = useState<string>('');

  const typingMessages = [
    "Searching Indian Kanoon database...",
    "Analyzing legal precedents...",
    "Retrieving relevant case law...",
    "Compiling top precedents...",
    "Almost there...",
    "Reviewing case citations...",
    "Finalizing legal analysis..."
  ];

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setInputValue(e.target.value);
  };

  const handleSubmitWrapper = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (inputValue.trim()) {
      const randomMessage = typingMessages[Math.floor(Math.random() * typingMessages.length)];
      setTypingMessage(randomMessage);
      setIsTyping(true);
      sendMessage({ content: inputValue });
      setInputValue('');
    }
  };

  const resetChat = () => {
    setMessages([]);
  };

  const showWelcome = messages.length === 0;

  return (
    <div className="flex flex-col h-screen bg-[#0f0f0f]">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-4 flex items-center justify-between bg-[#0f0f0f]/80 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          <Scale className="w-6 h-6 text-blue-500" />
          <h1 className="text-2xl font-bold text-white">LexInsight</h1>
        </div>
        {messages.length > 0 && (
          <Button 
            onClick={resetChat} 
            variant="ghost" 
            className="bg-[#1a1a1a] text-gray-300 hover:text-white hover:bg-[#252525] border border-gray-800 rounded-lg px-4 py-2 transition-all"
          >
            New Chat
          </Button>
        )}
      </header>

      {/* Chat Messages Area */}
      <div className="flex-1 overflow-y-auto">
        {errorMessage && (
          <div className="mx-auto max-w-4xl px-6 py-4">
            <div className="bg-red-500/10 border border-red-500/50 rounded-lg p-4 text-red-400">
              <p className="font-semibold mb-1">Error</p>
              <p className="text-sm">{errorMessage}</p>
              <button
                onClick={() => setErrorMessage(null)}
                className="mt-2 text-sm underline hover:text-red-300"
              >
                Dismiss
              </button>
            </div>
          </div>
        )}
        {showWelcome ? (
          <div className="flex items-center justify-center min-h-full px-4">
            <div className="flex flex-col items-center max-w-3xl w-full text-center py-8">
              {/* Icon */}
              <div className="mb-10 relative">
                <div className="w-24 h-24 rounded-full bg-blue-600/20 flex items-center justify-center backdrop-blur-sm">
                  <Scale className="w-12 h-12 text-blue-500" />
                </div>
                <div className="absolute inset-0 rounded-full bg-blue-500/10 animate-pulse blur-xl"></div>
              </div>
              
              {/* Title */}
              <h2 className="text-5xl font-bold text-white mb-4 tracking-tight">Find Relevant Legal Cases</h2>
              
              {/* Subtitle */}
              <p className="text-gray-400 text-lg mb-12 max-w-xl mx-auto leading-relaxed">
                Search through Indian Kanoon database to find relevant case precedents with accurate citations for your legal research.
              </p>

              {/* Suggestion Cards */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 w-full max-w-4xl mt-4">
                <div className="bg-[#1a1a1a] border border-gray-800 rounded-xl p-5 hover:border-blue-500/50 transition-all cursor-pointer hover:shadow-lg hover:shadow-blue-500/10">
                  <h3 className="text-white font-semibold mb-2 text-sm">FIND PRECEDENTS</h3>
                  <p className="text-gray-400 text-sm leading-relaxed">Search for case law on contract disputes and breach of contract.</p>
                </div>
                <div className="bg-[#1a1a1a] border border-gray-800 rounded-xl p-5 hover:border-blue-500/50 transition-all cursor-pointer hover:shadow-lg hover:shadow-blue-500/10">
                  <h3 className="text-white font-semibold mb-2 text-sm">GET CITATIONS</h3>
                  <p className="text-gray-400 text-sm leading-relaxed">Retrieve accurate case citations for property law matters.</p>
                </div>
                <div className="bg-[#1a1a1a] border border-gray-800 rounded-xl p-5 hover:border-blue-500/50 transition-all cursor-pointer hover:shadow-lg hover:shadow-blue-500/10">
                  <h3 className="text-white font-semibold mb-2 text-sm">RESEARCH CASES</h3>
                  <p className="text-gray-400 text-sm leading-relaxed">Explore constitutional law precedents and judgments.</p>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="max-w-4xl mx-auto px-6 py-8 space-y-8">
            <AnimatePresence initial={false}>
              {messages.map(message => (
                <motion.div
                  key={message.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  transition={{ duration: 0.2 }}
                  className={`flex items-start gap-3 ${message.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}
                >
                  {message.role === 'assistant' && (
                    <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0 mt-1">
                      <Sparkles className="w-4 h-4 text-white" />
                    </div>
                  )}
                  <div
                    className={`rounded-2xl ${
                      message.role === 'user'
                        ? 'bg-blue-800 text-white max-w-[75%]'
                        : 'bg-[#1a1a1a] text-gray-100 max-w-[85%]'
                    } ${message.role === 'user' ? 'px-4 py-3' : 'p-0'} shadow-sm`}
                  >
                    {message.role === 'assistant' ? (
                      <div className="p-4">
                        <PrecedentDisplay content={message.content} />
                      </div>
                    ) : (
                      <p className="text-white text-sm leading-relaxed whitespace-pre-wrap break-words">
                        {message.content}
                      </p>
                    )}
                  </div>
                  {message.role === 'user' && (
                    <div className="w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center flex-shrink-0 mt-1">
                      <span className="text-white text-xs font-semibold">U</span>
                    </div>
                  )}
                </motion.div>
              ))}
            </AnimatePresence>

            {isTyping && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className="flex gap-3 items-start"
              >
                <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0 mt-1">
                  <Sparkles className="w-4 h-4 text-white" />
                </div>
                <div className="bg-[#1a1a1a] rounded-2xl p-4 shadow-sm">
                  <span className="text-sm text-gray-400 mb-3 block">{typingMessage}</span>
                  <div className="flex space-x-1.5">
                    <span className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></span>
                    <span className="w-2 h-2 bg-blue-500 rounded-full animate-pulse-delay-1"></span>
                    <span className="w-2 h-2 bg-blue-500 rounded-full animate-pulse-delay-2"></span>
                  </div>
                </div>
              </motion.div>
            )}
          </div>
        )}
      </div>

      {/* Input Area - Moved up with better styling */}
      <div className="border-t border-gray-800 px-6 py-5 bg-[#0f0f0f]/80 backdrop-blur-sm">
        <form onSubmit={handleSubmitWrapper} className="max-w-4xl mx-auto">
          <div className="flex items-center gap-3 bg-[#1a1a1a] border border-gray-800 rounded-2xl px-4 py-3 shadow-lg focus-within:border-blue-500/50 focus-within:ring-2 focus-within:ring-blue-500/20 transition-all">
            <input
              type="text"
              placeholder="Search for relevant legal cases and citations..."
              value={inputValue}
              onChange={handleInputChange}
              className="flex-1 bg-transparent text-white text-base placeholder-gray-500 border-0 focus-visible:ring-0 focus-visible:ring-offset-0 p-0 outline-none"
            />
            <Button 
              type="submit" 
              disabled={!inputValue.trim()}
              className="bg-blue-600 hover:bg-blue-700 text-white rounded-xl w-9 h-9 p-0 flex-shrink-0 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
            >
              <Send className="h-4 w-4" />
              <span className="sr-only">Send</span>
            </Button>
          </div>
        </form>
      </div>
    </div>
  )
}
