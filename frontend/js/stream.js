import { showToast, clearInactivityTimer, updateUserActivity, clearEmptyState, setEmptyStateIfNeeded } from './ui.js?v=3';
import { translations, currentLanguage } from './i18n.js?v=3';

let isGenerating = false;
let currentController = null;
let generationTimeout = null;

export function getIsGenerating() {
    return isGenerating;
}

function setGenerateButtonState(generating) {
    const btn = document.getElementById('generate-btn');
    if (!btn) return;

    const t = translations[currentLanguage];
    if (generating) {
        btn.textContent = t?.cancel || 'CANCEL';
        btn.classList.remove('text-mc-yellow', 'hover:bg-white/20', 'border-transparent', 'bg-black/50');
        btn.classList.add('text-mc-red', 'border-mc-red', 'bg-red-900/60', 'hover:bg-red-900/70');
    } else {
        btn.textContent = t?.continueChat || 'Continue Chat';
        btn.classList.add('text-mc-yellow', 'hover:bg-white/20', 'border-transparent', 'bg-black/50');
        btn.classList.remove('text-mc-red', 'border-mc-red', 'bg-red-900/60', 'hover:bg-red-900/70');
    }
}

function resetUIAfterGeneration() {
    isGenerating = false;
    const sendBtn = document.getElementById('send-btn');
    if (sendBtn) {
        sendBtn.disabled = false;
        sendBtn.textContent = translations[currentLanguage]?.send || 'SEND';
    }
    document.getElementById('message-input').disabled = false;
    setGenerateButtonState(false);
    document.getElementById('message-input').focus();
}

export function cancelGeneration() {
    if (!isGenerating) return;

    if (currentController) {
        currentController.abort();
    }

    currentController = null;
    document.getElementById('typing-area').innerHTML = '';
    resetUIAfterGeneration();
    clearTimeout(generationTimeout);

    showToast('Generation cancelled', 'info', 2000);
}

export async function startGeneration(messages) {
    if (isGenerating) return;
    isGenerating = true;

    const sendBtn = document.getElementById('send-btn');
    document.getElementById('send-btn').disabled = true;
    document.getElementById('message-input').disabled = true;
    setGenerateButtonState(true);

    sendBtn.textContent = translations[currentLanguage]?.loading || 'LOADING';
    document.getElementById('typing-area').innerHTML = '';

    clearInactivityTimer();

    const GENERATION_TIMEOUT_MS = 120000;
    const resetGenerationTimeout = () => {
        clearTimeout(generationTimeout);
        generationTimeout = setTimeout(() => {
            if (isGenerating) {
                cancelGeneration();
                showToast('Generation timed out, please try again.', 'error', 3000);
            }
        }, GENERATION_TIMEOUT_MS);
    };
    resetGenerationTimeout();

    try {
        currentController = new AbortController();
        const requestData = { messages };

        const response = await fetch('/chat-stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestData),
            signal: currentController.signal
        });

        if (!response.ok) throw new Error('API Error: ' + response.status);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        const messagesDiv = document.getElementById('messages');
        let buffer = '';

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            resetGenerationTimeout();
            const lines = buffer.split('\n');
            buffer = lines.pop(); // keep incomplete line

            let eventType = '';
            for (const line of lines) {
                if (line.startsWith('event: ')) {
                    eventType = line.slice(7).trim();
                } else if (line.startsWith('data: ')) {
                    const data = line.slice(6);
                    if (eventType === 'message' && data) {
                        clearEmptyState();
                        messagesDiv.insertAdjacentHTML('beforeend', data);
                        messagesDiv.scrollTop = messagesDiv.scrollHeight;
                    }
                    eventType = '';
                } else if (line === '') {
                    eventType = '';
                }
            }
        }

        document.getElementById('typing-area').innerHTML = '';
    } catch (err) {
        if (err.name === 'AbortError') {
            showToast('Generation cancelled', 'info', 2000);
        } else {
            showToast('Error: ' + err.message, 'error', 4000);
        }
        document.getElementById('typing-area').innerHTML = '';
    } finally {
        clearTimeout(generationTimeout);
        currentController = null;
        resetUIAfterGeneration();
        updateUserActivity(false);
        setEmptyStateIfNeeded();
    }
}
