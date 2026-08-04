/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        void: "#0B1015",
        panel: "#111820",
        raised: "#161F29",
        gutter: "#1E2933",
        hairline: "#243040",
        ink: "#E7EEF4",
        dim: "#7C8FA0",
        faint: "#4C5D6C",
        signal: {
          amber: "#E8A23D",
          teal: "#4FD1B8",
          coral: "#F26D6D",
        },
      },
      fontFamily: {
        mono: ["'IBM Plex Mono'", "ui-monospace", "SFMono-Regular", "monospace"],
        sans: ["'IBM Plex Sans'", "system-ui", "sans-serif"],
      },
      boxShadow: {
        panel: "0 0 0 1px #243040",
      },
    },
  },
  plugins: [],
};
