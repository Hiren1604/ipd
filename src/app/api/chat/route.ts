// Embedding-related imports - commented out as not using embeddings system
// import createEmbedding from '@/app/utils/createEmbeddings';
// import { clearMessages, storeMessage } from '@/app/utils/database';
// import { LoadDocuments } from '@/app/utils/loadDocs';
// import { similaritySearch } from '@/app/utils/sqliteEmbeddings';
import { systemPrompt } from '@/app/utils/prompt';
import axios from 'axios';

export const maxDuration = 30;

// Using gemini-3-flash-preview (may require billing)
const GEMINI_API_URL = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent';

export async function POST(req: Request) {
    try {
        const body = await req.json();
        console.log('=== REQUEST BODY ===');
        console.log(JSON.stringify(body, null, 2));
        console.log('===================\n');
        
        // Handle different request formats from useChat
        let messages = body.messages || [];
        
        // If messages is empty or invalid, return error
        if (!Array.isArray(messages) || messages.length === 0) {
            return new Response(JSON.stringify({ 
                error: 'Invalid request: messages array is required and must not be empty' 
            }), {
                status: 400,
                headers: { 'Content-Type': 'application/json' }
            });
        }

        // Helper to normalize message text coming from AI SDK useChat
        const getMessageText = (message: any): string => {
            if (!message) return '';
            // New AI SDK UI shape: parts[{ text }]
            const parts = (message as any).parts;
            if (Array.isArray(parts) && parts.length > 0) {
                return parts
                    .map((part: any) => {
                        if (typeof part === 'string') return part;
                        if (typeof part?.text === 'string') return part.text;
                        return '';
                    })
                    .join('');
            }

            // Fallbacks: text or content
            if (typeof (message as any).text === 'string') return (message as any).text;
            const content = (message as any).content;
            if (typeof content === 'string') return content;
            if (Array.isArray(content)) {
                return content
                    .map((part: any) => {
                        if (typeof part === 'string') return part;
                        if (typeof part?.text === 'string') return part.text;
                        return '';
                    })
                    .join('');
            }
            return '';
        };

        const lastMessage = messages[messages.length - 1];
        const userQuery = getMessageText(lastMessage);
        
        // Get conversation history (excluding the current message), normalized to plain text
        const conversationHistory = messages.slice(0, -1).map((msg: any) => ({
            role: msg.role,
            content: getMessageText(msg)
        }));
        
        console.log('=== USER QUERY ===');
        console.log(userQuery);
        console.log('=== CONVERSATION HISTORY ===');
        console.log(JSON.stringify(conversationHistory, null, 2));
        console.log('==================\n');
        
        // Embedding-related code - commented out as not using embeddings system
        // const relevantDocs = await similaritySearch(userQuery);
        // let context = "";
        // let count = 1;
        // for (const doc of relevantDocs) {
        //     context += "Source " + count + ":\n" + doc.text + "\n\n";
        //     count += 1;
        // }
        
        // Database/embedding operations - commented out
        // try {
        //     clearMessages();
        //     for (const message of messages) {
        //         await storeMessage(message);
        //     }
        //     const loadDocs = new LoadDocuments('_data');
        //     loadDocs.loadDocuments();
        // } catch (dbError) {
        //     console.error('=== DATABASE ERROR (non-fatal) ===');
        //     console.error(dbError);
        //     console.error('==================================\n');
        // }

        // Support both VITE_GEMINI_API_KEY (for compatibility) and GEMINI_API_KEY (Next.js standard)
        const GEMINI_API_KEY = process.env.GEMINI_API_KEY || process.env.VITE_GEMINI_API_KEY;
        
        if (!GEMINI_API_KEY) {
            return new Response(JSON.stringify({ error: 'Gemini API key is not configured. Please add GEMINI_API_KEY to your .env.local file' }), {
                status: 500,
                headers: { 'Content-Type': 'application/json' }
            });
        }

        try {
        const systemInstruction = systemPrompt(userQuery, conversationHistory);
        
        console.log('=== SYSTEM PROMPT ===');
        console.log(systemInstruction);
        console.log('==============================\n');
        
        // Build conversation history for Gemini API (last 10 messages for context)
        const geminiHistory = conversationHistory.slice(-10).map((msg: any) => ({
            role: msg.role === 'user' ? 'user' : 'model',
            parts: [{ text: msg.content }]
        }));
        
        // Build request body with system instruction (Gemini 2.0 supports systemInstruction)
        const requestBody: any = {
            systemInstruction: {
                parts: [{ text: systemInstruction }]
            },
            contents: [
                ...geminiHistory,
                {
                    role: 'user',
                    parts: [{
                        text: userQuery
                    }]
                }
            ],
            generationConfig: {
                temperature: 0.7,
                topK: 40,
                topP: 0.95,
                maxOutputTokens: 4096,
            }
        };
        
        const response = await axios.post(
            `${GEMINI_API_URL}?key=${GEMINI_API_KEY}`,
            requestBody,
            {
                headers: {
                    'Content-Type': 'application/json',
                }
            }
        );

        console.log('=== RAW GEMINI RESPONSE ===');
        console.log(JSON.stringify(response.data, null, 2));
        console.log('===========================\n');

        const responseText = response.data?.candidates?.[0]?.content?.parts?.[0]?.text || 'No response from AI';
        
        console.log('=== EXTRACTED RESPONSE TEXT ===');
        console.log(responseText);
        console.log('===============================\n');
        
        // Return full plain text (no streaming protocol) so the frontend can render everything
        return new Response(responseText, {
            headers: {
                'Content-Type': 'text/plain; charset=utf-8',
            },
        });
        } catch (error: any) {
            console.error('=== ERROR CALLING GEMINI API ===');
            console.error('Error:', error);
            console.error('Error Message:', error.message);
            console.error('Error Response:', error.response?.data);
            console.error('Error Stack:', error.stack);
            console.error('===============================\n');
            
            // Handle rate limit errors (429) with user-friendly message
            if (error.response?.status === 429) {
                const errorData = error.response?.data?.error;
                const retryAfter = errorData?.message?.match(/retry in ([\d.]+)s/i)?.[1];
                const userMessage = errorData?.message?.includes('quota') 
                    ? 'API quota exceeded. Please wait a moment and try again, or check your Gemini API plan and billing details.'
                    : 'Rate limit exceeded. Please wait a moment and try again.';
                
                return new Response(JSON.stringify({ 
                    error: userMessage,
                    code: 429,
                    retryAfter: retryAfter ? parseFloat(retryAfter) : null,
                    details: errorData?.message || 'Too many requests'
                }), {
                    status: 429,
                    headers: { 'Content-Type': 'application/json' }
                });
            }
            
            return new Response(JSON.stringify({ 
                error: error.message || 'Failed to generate response',
                details: error.response?.data || null
            }), {
                status: 500,
                headers: { 'Content-Type': 'application/json' }
            });
        }
    } catch (parseError: any) {
        console.error('=== REQUEST PARSING ERROR ===');
        console.error('Error:', parseError);
        console.error('Error Message:', parseError.message);
        console.error('============================\n');
        
        return new Response(JSON.stringify({ 
            error: 'Failed to parse request',
            details: parseError.message
        }), {
            status: 400,
            headers: { 'Content-Type': 'application/json' }
        });
    }
}