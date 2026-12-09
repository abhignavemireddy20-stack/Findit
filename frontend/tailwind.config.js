/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          indigo: "#4338CA",
          blue: "#2563EB",
          teal: "#14B8A6",
          bg: "#F8FAFC",
          ink: "#0F172A",
        },
      },
      fontFamily: {
        sans: ["'Plus Jakarta Sans'", "'Inter'", "system-ui", "sans-serif"],
      },
      boxShadow: {
        soft: "0 10px 30px -10px rgba(15, 23, 42, 0.08)",
        glow: "0 12px 32px -8px rgba(67, 56, 202, 0.28)",
      },
    },
  },
  plugins: [],
};
