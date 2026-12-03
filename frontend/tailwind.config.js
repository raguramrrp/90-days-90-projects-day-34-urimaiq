/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        urimaiq: {
          bg: "#F5F8FC",
          surface: "#FFFFFF",
          navy: "#12345B",
          blue: "#1768A5",
          sky: "#DCEEFF",
          teal: "#159C8A",
          tealLight: "#E8F7F3",
          text: "#17324F",
          muted: "#63758A",
          border: "#DFE8F2",
          success: "#15966B",
          warning: "#D58A26",
          error: "#CE4D4D",
        },
      },
      fontFamily: {
        sans: ["Inter", "Noto Sans Tamil", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
