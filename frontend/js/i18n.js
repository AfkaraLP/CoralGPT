export const translations = {
    en: {
        continueChat: "Continue Chat",
        cancel: "Cancel",
        reset: "Reset",
        generating: "Generating response...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Press Enter to chat...",
        send: "SEND",
        loading: "LOADING"
    },
    it: {
        continueChat: "Continua Chat",
        cancel: "Annulla",
        reset: "Resetta",
        generating: "Generando risposta...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Premi Invio per chattare...",
        send: "INVIA",
        loading: "CARICAMENTO"
    },
    fr: {
        continueChat: "Continuer le Chat",
        cancel: "Annuler",
        reset: "Reinitialiser",
        generating: "Generation de la reponse...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Appuyez sur Entree pour chatter...",
        send: "ENVOYER",
        loading: "CHARGEMENT"
    },
    es: {
        continueChat: "Continuar Chat",
        cancel: "Cancelar",
        reset: "Reiniciar",
        generating: "Generando respuesta...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Presiona Enter para chatear...",
        send: "ENVIAR",
        loading: "CARGANDO"
    },
    de: {
        continueChat: "Chat Fortsetzen",
        cancel: "Abbrechen",
        reset: "Zuruecksetzen",
        generating: "Antwort wird generiert...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Druecke Enter zum Chatten...",
        send: "SENDEN",
        loading: "LADEN"
    },
    pt: {
        continueChat: "Continuar Chat",
        cancel: "Cancelar",
        reset: "Reinicializar",
        generating: "Gerando resposta...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Pressione Enter para conversar...",
        send: "ENVIAR",
        loading: "CARREGANDO"
    },
    ru: {
        continueChat: "Prodolzhit Chat",
        cancel: "Otmena",
        reset: "Sbros",
        generating: "Generatsiya otveta...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Nazhmite Enter dlya chata...",
        send: "OTPRAVIT",
        loading: "ZAGRUZKA"
    },
    zh: {
        continueChat: "Continue Chat",
        cancel: "Cancel",
        reset: "Reset",
        generating: "Generating...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Press Enter to chat...",
        send: "SEND",
        loading: "LOADING"
    },
    ja: {
        continueChat: "Continue Chat",
        cancel: "Cancel",
        reset: "Reset",
        generating: "Generating...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Press Enter to chat...",
        send: "SEND",
        loading: "LOADING"
    },
    ko: {
        continueChat: "Continue Chat",
        cancel: "Cancel",
        reset: "Reset",
        generating: "Generating...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Press Enter to chat...",
        send: "SEND",
        loading: "LOADING"
    },
    ar: {
        continueChat: "Continue Chat",
        cancel: "Cancel",
        reset: "Reset",
        generating: "Generating...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Press Enter to chat...",
        send: "SEND",
        loading: "LOADING"
    },
    hi: {
        continueChat: "Continue Chat",
        cancel: "Cancel",
        reset: "Reset",
        generating: "Generating...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Press Enter to chat...",
        send: "SEND",
        loading: "LOADING"
    },
    nl: {
        continueChat: "Chat Hervatten",
        cancel: "Annuleren",
        reset: "Opnieuw Instellen",
        generating: "Antwoord genereren...",
        autoChatLabel: "AUTO-CHAT:",
        playerPlaceholder: "Notch",
        pressEnterToChat: "Druk op Enter om te chatten...",
        send: "VERZENDEN",
        loading: "LADEN"
    }
};

export let currentLanguage = 'en';

export function updateLanguage(lang) {
    currentLanguage = lang;
    const t = translations[lang];

    const generateBtn = document.getElementById('generate-btn');
    const resetBtn = document.getElementById('reset-btn');
    const sendBtn = document.getElementById('send-btn');

    if (generateBtn) {
        const isGenerating = generateBtn.classList.contains('text-mc-red');
        generateBtn.textContent = isGenerating ? t.cancel : t.continueChat;
    }
    if (resetBtn) resetBtn.textContent = t.reset;
    if (sendBtn && !sendBtn.disabled) sendBtn.textContent = t.send;

    const usernameInput = document.getElementById('username-input');
    const messageInput = document.getElementById('message-input');

    if (usernameInput) usernameInput.placeholder = 'Notch';
    if (messageInput) messageInput.placeholder = t.pressEnterToChat;

    localStorage.setItem('language', lang);
}
