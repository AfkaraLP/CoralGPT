/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
        "./frontend/**/*.{html,js}",
        "./minecraftchat.html",
        "./main.py",
    ],
    safelist: [
        "text-mc-red",
        "text-mc-gold",
        "text-mc-yellow",
        "text-mc-green",
        "text-mc-aqua",
        "text-mc-blue",
        "text-mc-purple",
        "text-mc-gray",
    ],
    theme: {
        extend: {
            colors: {
                mc: {
                    red: "#FF5555",
                    gold: "#FFAA00",
                    yellow: "#FFFF55",
                    green: "#55FF55",
                    aqua: "#55FFFF",
                    blue: "#5555FF",
                    purple: "#FF55FF",
                    gray: "#AAAAAA",
                },
            },
            fontFamily: {
                minecraft: ["'Minecraft'", "monospace"],
            },
            keyframes: {
                loading: {
                    "0%, 80%, 100%": { transform: "scale(0)", opacity: "0.5" },
                    "40%": { transform: "scale(1)", opacity: "1" },
                },
            },
            animation: {
                loading: "loading 1.4s ease-in-out infinite",
            },
        },
    },
    plugins: [],
};
