/**
 * PhiloAgents - Frontend Game Logic
 * Handles personality selection, chat interactions, and WebSocket communication
 */

const API_BASE = 'http://localhost:8000';
const WS_BASE = 'ws://localhost:8000';

// State
let selectedPersonality = null;
let chatHistory = [];
let ws = null;
let availableProviders = [];

// DOM Elements
const personalityList = document.getElementById('personality-list');
const personalityInfo = document.getElementById('personality-info');
const chatMessages = document.getElementById('chat-messages');
const chatForm = document.getElementById('chat-form');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const llmProvider = document.getElementById('llm-provider');

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
    await Promise.all([
        loadProviders(),
        loadPersonalities(),
    ]);
    setupEventListeners();
});

// Load available LLM providers
async function loadProviders() {
    try {
        const response = await fetch(`${API_BASE}/providers`);
        if (!response.ok) throw new Error('Failed to load providers');
        
        const data = await response.json();
        availableProviders = data.providers;
        
        // Update dropdown
        llmProvider.innerHTML = '';
        data.providers.forEach(provider => {
            const option = document.createElement('option');
            option.value = provider.id;
            option.textContent = `${provider.name} (${provider.model})`;
            option.disabled = !provider.available;
            if (provider.id === data.default) {
                option.selected = true;
            }
            llmProvider.appendChild(option);
        });
    } catch (error) {
        console.error('Error loading providers:', error);
        // Fallback
        renderDefaultProviders();
    }
}

function renderDefaultProviders() {
    const providers = [
        { id: 'groq', name: 'Groq (Llama 3.3 70B)' },
        { id: 'openai', name: 'OpenAI (GPT-4o-mini)' },
        { id: 'kimi', name: 'Kimi (Moonshot)' },
        { id: 'zai', name: 'Z.AI' },
    ];
    
    llmProvider.innerHTML = '';
    providers.forEach(p => {
        const option = document.createElement('option');
        option.value = p.id;
        option.textContent = p.name;
        llmProvider.appendChild(option);
    });
}

// Load personalities from API
async function loadPersonalities() {
    try {
        const response = await fetch(`${API_BASE}/personalities`);
        if (!response.ok) throw new Error('Failed to load personalities');
        
        const data = await response.json();
        renderPersonalities(data.personalities);
    } catch (error) {
        console.error('Error loading personalities:', error);
        // Fallback to static list for demo
        renderPersonalities(getStaticPersonalities());
    }
}

// Static fallback personalities
function getStaticPersonalities() {
    return [
        { id: 'plato', name: 'Plato', era: '428-348 BCE', description: 'Ancient Greek philosopher, founder of the Academy', ethics: 'low', category: 'philosophers' },
        { id: 'aristotle', name: 'Aristotle', era: '384-322 BCE', description: 'Greek philosopher, student of Plato', ethics: 'low', category: 'philosophers' },
        { id: 'marcus_aurelius', name: 'Marcus Aurelius', era: '121-180 CE', description: 'Roman Emperor and Stoic philosopher', ethics: 'low', category: 'philosophers' },
        { id: 'seneca', name: 'Seneca', era: '4 BCE - 65 CE', description: 'Roman Stoic philosopher', ethics: 'low', category: 'philosophers' },
        { id: 'lincoln', name: 'Abraham Lincoln', era: '1809-1865', description: '16th President of the United States', ethics: 'low', category: 'leaders' },
        { id: 'darwin', name: 'Charles Darwin', era: '1809-1882', description: 'English naturalist, evolutionist', ethics: 'low', category: 'leaders' },
        { id: 'mark_twain', name: 'Mark Twain', era: '1835-1910', description: 'American author and humorist', ethics: 'low', category: 'leaders' },
        { id: 'terence_mckenna', name: 'Terence McKenna', era: '1946-2000', description: 'Ethnobotanist and psychedelic advocate', ethics: 'medium', category: 'modern' },
        { id: 'noam_chomsky', name: 'Noam Chomsky', era: '1928-present', description: 'Linguist and political critic', ethics: 'medium', category: 'modern' },
    ];
}

// Render personality cards
function renderPersonalities(personalities) {
    personalityList.innerHTML = '';
    
    // Group by category
    const groups = {};
    personalities.forEach(p => {
        const category = p.category || 'other';
        if (!groups[category]) groups[category] = [];
        groups[category].push(p);
    });
    
    // Render each group
    const categoryOrder = ['philosophers', 'leaders', 'modern', 'controversial', 'other'];
    
    categoryOrder.forEach(category => {
        const group = groups[category];
        if (!group || group.length === 0) return;
        
        group.forEach(personality => {
            const card = document.createElement('div');
            card.className = 'personality-card';
            card.dataset.id = personality.id;
            card.innerHTML = `
                <div class="personality-name">${personality.name}</div>
                <div class="personality-era">${personality.era}</div>
                <span class="personality-ethics ethics-${personality.ethics}">${personality.ethics}</span>
            `;
            card.addEventListener('click', () => selectPersonality(personality));
            personalityList.appendChild(card);
        });
    });
}

// Select a personality
function selectPersonality(personality) {
    // Update selection
    selectedPersonality = personality;
    
    // Update UI
    document.querySelectorAll('.personality-card').forEach(card => {
        card.classList.toggle('selected', card.dataset.id === personality.id);
    });
    
    // Update info panel
    let warningHtml = '';
    if (personality.ethics === 'high') {
        warningHtml = `
            <div class="ethics-warning">
                ⚠️ Historical simulation for educational purposes only
            </div>
        `;
    }
    
    personalityInfo.innerHTML = `
        <div class="selected-personality">
            <div>
                <div class="selected-name">${personality.name}</div>
                <div class="selected-description">${personality.description}</div>
                ${warningHtml}
            </div>
        </div>
    `;
    
    // Enable chat
    messageInput.disabled = false;
    sendBtn.disabled = false;
    messageInput.placeholder = `Ask ${personality.name} a question...`;
    messageInput.focus();
    
    // Clear chat history
    chatHistory = [];
    chatMessages.innerHTML = '';
    
    // Show welcome message
    addMessage('assistant', `Greetings. I am ${personality.name}. What would you like to discuss?`, personality.name);
    
    // Connect WebSocket
    connectWebSocket(personality.id);
}

// WebSocket connection
function connectWebSocket(personalityId) {
    if (ws) {
        ws.close();
    }
    
    const provider = llmProvider.value;
    ws = new WebSocket(`${WS_BASE}/ws/chat/${personalityId}?provider=${provider}`);
    
    ws.onopen = () => {
        console.log('WebSocket connected');
    };
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        if (data.type === 'token') {
            appendToLastMessage(data.content);
        } else if (data.type === 'complete') {
            finalizeMessage();
        } else if (data.type === 'error') {
            handleError(data.message);
        }
    };
    
    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
    };
    
    ws.onclose = () => {
        console.log('WebSocket closed');
    };
}

// Handle errors
function handleError(message) {
    const streamingMsg = document.getElementById('streaming-message');
    if (streamingMsg) {
        const content = streamingMsg.querySelector('.message-content');
        content.classList.remove('message-typing');
        content.textContent = `Error: ${message}`;
    } else {
        addMessage('assistant', `Error: ${message}`, 'System');
    }
    finalizeMessage();
}

// Add a message to the chat
function addMessage(role, content, name = null) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message message-${role}`;
    
    if (role === 'assistant' && name) {
        messageDiv.innerHTML = `
            <div class="message-name">${name}</div>
            <div class="message-content">${escapeHtml(content)}</div>
        `;
    } else {
        messageDiv.innerHTML = `<div class="message-content">${escapeHtml(content)}</div>`;
    }
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    // Add to history
    chatHistory.push({ role, content });
}

// Add streaming message placeholder
function addStreamingMessage(name) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message message-assistant';
    messageDiv.id = 'streaming-message';
    messageDiv.innerHTML = `
        <div class="message-name">${name}</div>
        <div class="message-content message-typing">...</div>
    `;
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Append to streaming message
function appendToLastMessage(token) {
    const streamingMsg = document.getElementById('streaming-message');
    if (streamingMsg) {
        const content = streamingMsg.querySelector('.message-content');
        if (content.classList.contains('message-typing')) {
            content.classList.remove('message-typing');
            content.textContent = '';
        }
        content.textContent += token;
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}

// Finalize streaming message
function finalizeMessage() {
    const streamingMsg = document.getElementById('streaming-message');
    if (streamingMsg) {
        streamingMsg.removeAttribute('id');
        const content = streamingMsg.querySelector('.message-content').textContent;
        chatHistory.push({ role: 'assistant', content });
    }
    
    // Re-enable input
    messageInput.disabled = false;
    sendBtn.disabled = false;
    messageInput.focus();
}

// Send message
async function sendMessage(message) {
    if (!selectedPersonality || !message.trim()) return;
    
    // Add user message
    addMessage('user', message);
    
    // Disable input while processing
    messageInput.disabled = true;
    sendBtn.disabled = true;
    
    // Add streaming placeholder
    addStreamingMessage(selectedPersonality.name);
    
    // Send via WebSocket or fallback to REST
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({
            message: message,
            history: chatHistory.slice(0, -1) // Exclude the message we just added
        }));
    } else {
        // Fallback to REST API
        try {
            const response = await fetch(`${API_BASE}/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    personality_id: selectedPersonality.id,
                    message: message,
                    history: chatHistory.slice(0, -1),
                    provider: llmProvider.value
                })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Request failed');
            }
            
            const data = await response.json();
            
            // Update streaming message
            const streamingMsg = document.getElementById('streaming-message');
            if (streamingMsg) {
                const content = streamingMsg.querySelector('.message-content');
                content.classList.remove('message-typing');
                content.textContent = data.response;
            }
            
            finalizeMessage();
        } catch (error) {
            console.error('Error sending message:', error);
            handleError(error.message);
        }
    }
}

// Event listeners
function setupEventListeners() {
    chatForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const message = messageInput.value.trim();
        if (message) {
            sendMessage(message);
            messageInput.value = '';
        }
    });
    
    // Reconnect WebSocket when provider changes
    llmProvider.addEventListener('change', () => {
        if (selectedPersonality) {
            connectWebSocket(selectedPersonality.id);
        }
    });
}

// Utility: Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
