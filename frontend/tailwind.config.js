/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Deep dark background palette
        bg: {
          base:    "#0a0c10",
          surface: "#10141c",
          panel:   "#151a26",
          card:    "#1c2333",
          border:  "#252e42",
        },
        // Accent teal/emerald (healthy)
        teal: {
          400: "#34d399",
          500: "#10b981",
          600: "#059669",
        },
        // Health band colors
        excellent: { DEFAULT: "#22d3a5", text: "#6effd9" },
        good:      { DEFAULT: "#84cc16", text: "#bef264" },
        moderate:  { DEFAULT: "#f59e0b", text: "#fcd34d" },
        poor:      { DEFAULT: "#f97316", text: "#fed7aa" },
        critical:  { DEFAULT: "#ef4444", text: "#fca5a5" },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "fade-in":    "fadeIn 0.4s ease-out",
        "slide-up":   "slideUp 0.3s ease-out",
      },
      keyframes: {
        fadeIn:  { "0%": { opacity: "0" },              "100%": { opacity: "1" } },
        slideUp: { "0%": { transform: "translateY(12px)", opacity: "0" }, "100%": { transform: "translateY(0)", opacity: "1" } },
      },
      boxShadow: {
        "glow-teal":     "0 0 20px rgba(16, 185, 129, 0.2)",
        "glow-red":      "0 0 20px rgba(239, 68, 68, 0.25)",
        "glow-amber":    "0 0 20px rgba(245, 158, 11, 0.2)",
        "card":          "0 4px 24px rgba(0,0,0,0.4)",
      },
    },
  },
  plugins: [],
}
