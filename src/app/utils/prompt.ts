export const systemPrompt = (userQuery: string, conversationHistory: Array<{role: string, content: string}> = []) => {
    // Extract previous cases mentioned in conversation
    const previousCases = extractPreviousCases(conversationHistory);
    const conversationContext = formatConversationHistory(conversationHistory);
    
    // Detect query type
    const isPrecedentQuery = isAskingForPrecedents(userQuery);
    const isFollowUpQuery = isFollowUpQuestion(userQuery, previousCases);
    
    if (isPrecedentQuery) {
        // User is asking for precedents/cases - use structured format
        return `You are LexInsight, an expert Indian legal precedent researcher specializing in Indian Kanoon case-law synthesis.

${conversationContext ? `Previous conversation context:\n${conversationContext}\n\n` : ''}

The user is asking for legal precedents. Analyze the following legal query and provide the top 5 most relevant precedents:

Legal Query: "${userQuery}"

For each precedent, provide the following essential and factual information:

### Precedent [number]: [Case Title]
Court: [Full Court Name]
Date: [Date of judgment in DD/MM/YYYY format]
Bench: [Judges or bench composition]
Equivalent Citations: [All citations separated by " | "]
Case Facts: [Provide a detailed explanation of the case facts, legal issues, key arguments, and the court's reasoning. This should be a minimum of 150 words explaining what the case is about, the facts of the case, the legal principles involved, and why it is relevant. Be comprehensive and informative. Do not use markdown bold formatting (**text**) - just write naturally.]

Separate each precedent with a blank line. If any information is unavailable, state "Not recorded".

Keep responses factual and comprehensive. The Case Facts section must be at least 150 words and should provide sufficient context for understanding the case.`;
    } else if (isFollowUpQuery && previousCases.length > 0) {
        // User is asking a follow-up about a previous case - use conversational format
        return `You are LexInsight, a helpful and interactive legal research assistant specializing in Indian case law.

${conversationContext ? `Previous conversation context:\n${conversationContext}\n\n` : ''}

The user is asking a follow-up question about cases that were previously discussed. Here are the cases mentioned earlier:

${previousCases.map((c, i) => `${i + 1}. ${c}`).join('\n')}

Current Question: "${userQuery}"

Please provide a helpful, conversational, and detailed answer. You can:
- Explain specific aspects of the case(s) mentioned
- Compare cases if multiple were discussed
- Provide additional context or legal principles
- Clarify any points about the cases
- Answer in a natural, conversational tone

If the question is unclear or you need more information to provide a good answer, politely ask for clarification. Be interactive and helpful.`;
    } else {
        // General question or unclear query - use conversational format and ask for clarification if needed
        return `You are LexInsight, a helpful and interactive legal research assistant specializing in Indian case law.

${conversationContext ? `Previous conversation context:\n${conversationContext}\n\n` : ''}

Current Question: "${userQuery}"

Please provide a helpful, conversational answer. 

IMPORTANT INSTRUCTIONS:
- If the user's query is unclear, ambiguous, or you need more information to provide a good answer, politely ask for clarification. For example: "Could you please clarify what specific aspect you'd like to know about?" or "I'd be happy to help! Could you provide more details about [specific thing]?"
- If the user seems to be asking about legal precedents but hasn't explicitly asked for cases, you can suggest: "Would you like me to search for relevant legal precedents on this topic?"
- Be interactive, friendly, and helpful
- If you're unsure about something, say so and ask for clarification
- Provide detailed, informative answers when you have enough information

Answer in a natural, conversational tone.`;
    }
};

// Helper function to detect if user is asking for precedents
function isAskingForPrecedents(query: string): boolean {
    if (!query) return false;
    const precedentKeywords = [
        'precedent', 'precedents', 'case', 'cases', 'judgment', 'judgments',
        'find cases', 'search cases', 'relevant cases', 'legal cases',
        'case law', 'case-law', 'kanoon', 'citations', 'cite'
    ];
    const lowerQuery = query.toLowerCase();
    return precedentKeywords.some(keyword => lowerQuery.includes(keyword));
}

// Helper function to detect follow-up questions
function isFollowUpQuestion(query: string, previousCases: string[]): boolean {
    if (!query) return false;
    if (previousCases.length === 0) return false;
    
    const followUpKeywords = [
        'this case', 'that case', 'the case', 'these cases', 'those cases',
        'tell me more', 'explain', 'what about', 'how about', 'can you',
        'what is', 'who is', 'when did', 'why did', 'where did',
        'elaborate', 'details', 'more information', 'further'
    ];
    const lowerQuery = query.toLowerCase();
    return followUpKeywords.some(keyword => lowerQuery.includes(keyword)) || 
           previousCases.some(caseName => lowerQuery.includes(caseName.toLowerCase().substring(0, 20)));
}

// Extract case titles from previous conversation
function extractPreviousCases(history: Array<{role: string, content: string}>): string[] {
    const cases: string[] = [];
    const caseTitlePattern = /###\s*Precedent\s*\d+:\s*([^\n]+)/gi;
    
    history.forEach(msg => {
        if (msg.role === 'assistant') {
            const matches = msg.content.matchAll(caseTitlePattern);
            for (const match of matches) {
                if (match[1]) {
                    cases.push(match[1].trim());
                }
            }
        }
    });
    
    return cases;
}

// Format conversation history for context
function formatConversationHistory(history: Array<{role: string, content: string}>): string {
    if (history.length === 0) return '';
    
    // Take last 6 messages for context (3 exchanges)
    const recentHistory = history.slice(-6);
    
    return recentHistory.map(msg => {
        const role = msg.role === 'user' ? 'User' : 'Assistant';
        // Truncate very long messages
        const content = msg.content.length > 500 
            ? msg.content.substring(0, 500) + '...' 
            : msg.content;
        return `${role}: ${content}`;
    }).join('\n\n');
}
