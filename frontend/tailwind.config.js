/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        midnight: {
          950: "#0B111E",
          900: "#101827",
          800: "#172338",
          700: "#1E2D47",
          600: "#283A5A",
        },
        brand: {
          blue: "#3B82F6",
          cyan: "#22D3EE",
          success: "#22C55E",
          warning: "#F59E0B",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
