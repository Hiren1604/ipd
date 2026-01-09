// Embedding-related imports - commented out as not using embeddings system
// import createEmbedding from '@/app/utils/createEmbeddings';
// import { clearMessages, storeMessage } from '@/app/utils/database';
// import { LoadDocuments } from '@/app/utils/loadDocs';
// import { similaritySearch } from '@/app/utils/sqliteEmbeddings';
import { systemPrompt } from '@/app/utils/prompt';
import axios from 'axios';

export const maxDuration = 30;

const GEMINI_API_URL = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent';

export async function POST(req: Request) {
    try {
        const { messages } = await req.json();
        const userQuery = messages[messages.length - 1].content;
        
        // Get conversation history (excluding the current message)
        const conversationHistory = messages.slice(0, -1).map((msg: any) => ({
            role: msg.role,
            content: msg.content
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
        
        // Return as streaming response format compatible with useChat hook
        const encoder = new TextEncoder();
        const stream = new ReadableStream({
            start(controller) {
                try {
                    // Send the response in chunks to simulate streaming
                    // Split by characters for smoother streaming
                    const text = responseText;
                    let index = 0;
                    const chunkSize = 5; // Send 5 characters at a time
                    
                    const sendChunk = () => {
                        try {
                            if (index < text.length) {
                                const endIndex = Math.min(index + chunkSize, text.length);
                                const chunk = text.substring(index, endIndex);
                                
                                // Escape special characters for JSON string format
                                const escapedChunk = chunk
                                    .replace(/\\/g, '\\\\')
                                    .replace(/"/g, '\\"')
                                    .replace(/\n/g, '\\n')
                                    .replace(/\r/g, '\\r')
                                    .replace(/\t/g, '\\t');
                                
                                // Format: 0:"text"\n (0 is the message index, "text" is the content)
                                controller.enqueue(encoder.encode(`0:"${escapedChunk}"\n`));
                                index = endIndex;
                                setTimeout(sendChunk, 20);
                            } else {
                                controller.close();
                            }
                        } catch (streamError) {
                            console.error('=== STREAMING ERROR ===');
                            console.error(streamError);
                            console.error('=======================\n');
                            controller.close();
                        }
                    };
                    
                    sendChunk();
                } catch (error) {
                    console.error('=== STREAM INIT ERROR ===');
                    console.error(error);
                    console.error('=========================\n');
                    controller.close();
                }
            }
        });

        console.log('=== STREAMING RESPONSE INITIATED ===\n');
        
        return new Response(stream, {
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