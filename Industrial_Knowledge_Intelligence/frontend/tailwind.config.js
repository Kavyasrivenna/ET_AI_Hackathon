/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          bg: "#0A0F1D",         // Sleek dark space background
          card: "#131C31",       // Slightly elevated dark panel
          border: "#1E2D4A",     // Soft grid border lines
          accent: "#38BDF8",     // Electric blue highlights
          hover: "#1D2B4A"
        },
        brand: {
          primary: "#0EA5E9",    // Cyber blue
          success: "#10B981",    // Neon emerald
          warning: "#F59E0B",    // Hazard amber
          danger: "#EF4444"      // Safety warning red
        }
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      boxShadow: {
        neon: "0 0 15px rgba(14, 165, 233, 0.15)",
        card: "0 4px 20px 0 rgba(0, 0, 0, 0.3)"
      }
    },
  },
  plugins: [],
}
