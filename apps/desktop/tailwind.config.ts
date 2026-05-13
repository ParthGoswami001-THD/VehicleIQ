import type { Config } from "tailwindcss";

// QNX Automotive Instrument Cluster Palette
const qnx = {
  bg:          "#080C12",  // cockpit black
  surface:     "#0F1925",  // panel dark navy
  card:        "#1A2535",  // card surface
  border:      "#2D4060",  // subtle outline
  amber:       "#FF6D00",  // primary — instrument cluster readout
  "amber-dim": "#BF5200",
  "amber-glow":"#FF8A30",
  cyan:        "#00BCD4",  // secondary — radar / status
  "cyan-dim":  "#007B8A",
  text:        "#E2EAF4",  // primary text
  "text-dim":  "#7E95B0",  // secondary labels
  muted:       "#3D5270",  // disabled / very dim
  critical:    "#FF3D3D",
  warning:     "#FF8C00",
  advisory:    "#FFD600",
  healthy:     "#00E676",
};

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: { qnx },
      fontFamily: {
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
        sans: ["'Inter'", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      borderRadius: { qnx: "4px" },
      boxShadow: {
        "qnx-amber": "0 0 12px rgba(255, 109, 0, 0.25)",
        "qnx-cyan":  "0 0 12px rgba(0, 188, 212, 0.20)",
        "qnx-card":  "0 1px 3px rgba(0,0,0,0.6), 0 0 0 1px rgba(45,64,96,0.5)",
      },
      backgroundImage: {
        "qnx-grid": `linear-gradient(rgba(45,64,96,0.15) 1px, transparent 1px),
                     linear-gradient(90deg, rgba(45,64,96,0.15) 1px, transparent 1px)`,
      },
      backgroundSize: { "qnx-grid": "24px 24px" },
      animation: {
        "pulse-amber": "pulse-amber 2s cubic-bezier(0.4,0,0.6,1) infinite",
      },
      keyframes: {
        "pulse-amber": {
          "0%,100%": { opacity: "1" },
          "50%":     { opacity: "0.4" },
        },
      },
    },
  },
  plugins: [],
};

export default config;
