/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        uday: {
          bg: "#020617",
          panel: "#0b1220",
          cyan: "#22d3ee",
          blue: "#3b82f6"
        }
      },
      boxShadow: {
        glow: "0 0 30px rgba(34, 211, 238, 0.35)"
      }
    }
  },
  plugins: []
};
