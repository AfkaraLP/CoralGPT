import { startGeneration, cancelGeneration, getIsGenerating } from './stream.js';
import { showToast, toggleAutoContinue, updateUserActivity, setAutoContinueCallback, initDropdown, clearEmptyState, setEmptyStateIfNeeded } from './ui.js';
import { translations, currentLanguage, updateLanguage } from './i18n.js';

const MC_COLORS = ['red', 'gold', 'yellow', 'green', 'aqua', 'blue', 'purple', 'gray'];

function getColorForUser(user) {
    let hash = 0;
    for (let i = 0; i < user.length; i++) hash = user.charCodeAt(i) + ((hash << 5) - hash);
    return MC_COLORS[Math.abs(hash) % MC_COLORS.length];
}

function renderOwnMessage(username, text) {
    const messagesDiv = document.getElementById('messages');
    const color = getColorForUser(username);
    const safeUser = username.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    const safeText = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

    clearEmptyState();

    const html = `<div class="chat-message group relative bg-black/50 break-words text-white text-shadow-mc text-base" data-msg><span class="font-bold text-mc-${color}">[${safeUser}]</span>: <span>${safeText}</span><button class="absolute right-0 top-0 bottom-0 text-[10px] bg-red-900/70 text-white px-2 opacity-0 group-hover:opacity-100 cursor-pointer font-minecraft h-full flex items-center" onclick="this.closest('[data-msg]').remove()">x</button></div>`;
    messagesDiv.insertAdjacentHTML('beforeend', html);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function rebuildHistoryFromDOM() {
    const msgs = document.querySelectorAll('[data-msg]');
    const history = [];
    let lastMessage = null;

    const all = Array.from(msgs);
    const historyMsgs = all.slice(0, -1);
    const lastMsgEl = all[all.length - 1];

    historyMsgs.forEach(el => {
        const spans = el.querySelectorAll('span');
        if (spans.length >= 2) {
            const userMatch = spans[0].textContent.match(/^\[([^\]]+)\]$/);
            const text = spans[1].textContent.trim();
            if (userMatch && text) {
                history.push({ username: userMatch[1], message: text });
            }
        }
    });

    if (lastMsgEl) {
        const spans = lastMsgEl.querySelectorAll('span');
        if (spans.length >= 2) {
            const userMatch = spans[0].textContent.match(/^\[([^\]]+)\]$/);
            const text = spans[1].textContent.trim();
            if (userMatch && text) {
                lastMessage = { username: userMatch[1], message: text };
            }
        }
    }

    const length = Math.floor(Math.random() * 8) + 5;
    return { history: history.slice(-length), last_message: lastMessage };
}

function forceGenerate() {
    if (getIsGenerating()) return;
    const msgs = document.querySelectorAll('[data-msg]');
    if (msgs.length === 0) {
        startGeneration([], null);
        return;
    }
    const { history, last_message } = rebuildHistoryFromDOM();
    startGeneration(history, last_message);
}

function validateUsername(username) {
    return /^[a-zA-Z0-9]{1,16}$/.test(username);
}

function sendMessage() {
    if (getIsGenerating()) return;
    const msgInput = document.getElementById('message-input');
    const userInput = document.getElementById('username-input');
    let currentUser = userInput.value.trim() || 'Anonymous';

    if (currentUser !== 'Anonymous' && !validateUsername(currentUser)) {
        currentUser = 'Anonymous';
        userInput.value = currentUser;
    }

    let text = msgInput.value.trim();
    if (text.length > 100) {
        text = text.substring(0, 100);
        msgInput.value = text;
        return;
    }
    if (!text) return;

    renderOwnMessage(currentUser, text);
    msgInput.value = '';
    updateUserActivity(false);

    const { history } = rebuildHistoryFromDOM();
    const lastMessage = { username: currentUser, message: text };
    startGeneration(history, lastMessage);
}

function clearChat() {
    document.getElementById('messages').innerHTML = '';
    setEmptyStateIfNeeded();
}

function handleGenerateClick() {
    if (getIsGenerating()) {
        cancelGeneration();
    } else {
        forceGenerate();
    }
}

// --- Initialization ---

// Expose globals needed by onclick handlers in HTML
window.clearChat = clearChat;
window.forceGenerate = forceGenerate;
window.cancelGeneration = cancelGeneration;
window.handleGenerateClick = handleGenerateClick;
window.toggleAutoContinue = () => toggleAutoContinue(getIsGenerating());

// Ensure placeholder is present on load
setEmptyStateIfNeeded();

// Set auto-continue callback
setAutoContinueCallback(forceGenerate);

// Bind send button and enter key
document.getElementById('send-btn').addEventListener('click', sendMessage);
document.getElementById('message-input').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
    else updateUserActivity(getIsGenerating());
});

document.getElementById('message-input').addEventListener('input', (e) => {
    updateUserActivity(getIsGenerating());
    if (e.target.value.length > 100) e.target.value = e.target.value.substring(0, 100);
});

document.getElementById('username-input').addEventListener('input', (e) => {
    updateUserActivity(getIsGenerating());
    const sanitized = e.target.value.replace(/[^a-zA-Z0-9]/g, '').substring(0, 16);
    if (e.target.value !== sanitized) e.target.value = sanitized;
});

// Dropdown / language
initDropdown(updateLanguage);
const savedLang = localStorage.getItem('language') || 'en';
updateLanguage(savedLang);
const initOption = document.querySelector(`#dropdown-options [data-value="${savedLang}"]`);
if (initOption) {
    document.getElementById('dropdown-selected').innerHTML = initOption.textContent + ' <span class="text-[8px] ml-1 transition-transform duration-200">&#9660;</span>';
}

// Initial generation on load
window.addEventListener('load', () => {
    startGeneration([], null);
});
