let autoContinueEnabled = false;
let inactivityTimer = null;
let lastUserActivity = Date.now();
let onAutoContinueTrigger = null;

export function clearEmptyState() {
    const empty = document.getElementById('empty-state');
    if (empty) empty.remove();
}

export function setEmptyStateIfNeeded() {
    const messagesDiv = document.getElementById('messages');
    if (!messagesDiv) return;
    const hasMessages = messagesDiv.querySelector('[data-msg]');
    const hasEmpty = document.getElementById('empty-state');
    if (!hasMessages && !hasEmpty) {
        const placeholder = document.createElement('div');
        placeholder.id = 'empty-state';
        placeholder.className = 'chat-message text-center text-mc-gray italic text-sm';
        placeholder.textContent = "It's so empty here... say something!";
        messagesDiv.appendChild(placeholder);
    }
}

export function setAutoContinueCallback(fn) {
    onAutoContinueTrigger = fn;
}

export function showToast(message, type = 'info', duration = 3000) {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = `fixed top-5 left-5 z-50 border-2 text-white text-shadow-mc px-5 py-4 font-minecraft text-sm opacity-0 -translate-y-5 transition-all duration-300 max-w-xs`;

    if (type === 'success') {
        toast.classList.add('border-mc-green', 'bg-[rgba(42,85,42,0.95)]');
    } else if (type === 'error') {
        toast.classList.add('border-mc-red', 'bg-[rgba(85,42,42,0.95)]');
    } else {
        toast.classList.add('border-mc-blue', 'bg-[rgba(42,42,85,0.95)]');
    }
    toast.classList.add('toast');
    toast.textContent = message;

    document.body.appendChild(toast);
    setTimeout(() => { toast.classList.remove('opacity-0', '-translate-y-5'); }, 10);

    setTimeout(() => {
        toast.classList.add('opacity-0', '-translate-y-5');
        setTimeout(() => { if (toast.parentNode) toast.remove(); }, 300);
    }, duration);
}

export function toggleAutoContinue(isGenerating) {
    autoContinueEnabled = !autoContinueEnabled;
    const onOption = document.getElementById('toggle-on');
    const offOption = document.getElementById('toggle-off');

    if (autoContinueEnabled) {
        onOption.classList.remove('hidden');
        offOption.classList.add('hidden');
        showToast('Auto-continue ON', 'info', 2000);
        resetInactivityTimer(isGenerating);
    } else {
        offOption.classList.remove('hidden');
        onOption.classList.add('hidden');
        showToast('Auto-continue OFF', 'info', 2000);
        clearInactivityTimer();
    }
}

export function updateUserActivity(isGenerating) {
    lastUserActivity = Date.now();
    resetInactivityTimer(isGenerating);
}

function resetInactivityTimer(isGenerating) {
    clearInactivityTimer();
    if (!autoContinueEnabled || isGenerating) return;

    inactivityTimer = setTimeout(() => {
        if (autoContinueEnabled && !isGenerating && (Date.now() - lastUserActivity >= 12000)) {
            showToast('Auto-continuing conversation...', 'info', 2000);
            if (onAutoContinueTrigger) onAutoContinueTrigger();
        }
    }, 12000);
}

export function clearInactivityTimer() {
    if (inactivityTimer) {
        clearTimeout(inactivityTimer);
        inactivityTimer = null;
    }
}

export function initDropdown(onLanguageChange) {
    const dropdownSelected = document.getElementById('dropdown-selected');
    const dropdownOptions = document.getElementById('dropdown-options');
    const customDropdown = document.querySelector('.custom-dropdown');

    if (!dropdownSelected || !dropdownOptions) return;

    dropdownSelected.addEventListener('click', () => {
        customDropdown.classList.toggle('open');
    });

    dropdownOptions.addEventListener('click', (e) => {
        if (e.target.classList.contains('dropdown-option')) {
            const val = e.target.dataset.value;
            const text = e.target.textContent;
            dropdownSelected.innerHTML = text + ' <span class="text-[8px] ml-1 transition-transform duration-200">&#9660;</span>';
            onLanguageChange(val);
            customDropdown.classList.remove('open');
        }
    });

    document.addEventListener('click', (e) => {
        if (!customDropdown.contains(e.target)) {
            customDropdown.classList.remove('open');
        }
    });
}
