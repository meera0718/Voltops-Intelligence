import type { Config } from "tailwindcss";
import tailwindcssAnimate from "tailwindcss-animate";

const config: Config = {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: {
          DEFAULT: "#174D36",
          50: "#EEF5F1",
          100: "#D5E6DC",
          200: "#ACCEBC",
          300: "#7EAE96",
          400: "#4F8B6F",
          500: "#2E6D50",
          600: "#174D36",
          700: "#123E2B",
          800: "#0D2F20",
          900: "#082015",
        },
        olive: {
          DEFAULT: "#78864A",
          50: "#F4F6EE",
          100: "#E5E9D6",
          200: "#CBD3AF",
          300: "#A7B27B",
          400: "#8F9C5F",
          500: "#78864A",
          600: "#5F6B3A",
          700: "#48512C",
          800: "#32381F",
          900: "#1E2212",
        },
        cream: {
          DEFAULT: "#F5EEDC",
          50: "#FCF9F3",
          100: "#F5EEDC",
          200: "#EFE4CB",
        },
        oat: {
          DEFAULT: "#E9DFC8",
          50: "#F5EFE1",
          100: "#E9DFC8",
          200: "#DDD0B2",
          300: "#C9B98E",
        },
        background: "var(--color-background)",
        foreground: "var(--color-text-primary)",
        card: {
          DEFAULT: "var(--color-surface)",
          foreground: "var(--color-text-primary)",
        },
        popover: {
          DEFAULT: "var(--color-surface-elevated)",
          foreground: "var(--color-text-primary)",
        },
        primary: {
          DEFAULT: "var(--color-primary)",
          foreground: "var(--color-on-primary)",
        },
        secondary: {
          DEFAULT: "var(--color-secondary)",
          foreground: "var(--color-on-secondary)",
        },
        muted: {
          DEFAULT: "var(--color-surface-muted)",
          foreground: "var(--color-text-muted)",
        },
        accent: {
          DEFAULT: "var(--color-accent)",
          foreground: "var(--color-on-accent)",
        },
        destructive: {
          DEFAULT: "var(--color-danger)",
          foreground: "#FCF9F3",
        },
        border: "var(--color-border)",
        input: "var(--color-border-strong)",
        ring: "var(--color-olive)",
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '"Inter"', "system-ui", "-apple-system", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
      borderRadius: {
        lg: "0.75rem",
        md: "0.5rem",
        sm: "0.375rem",
      },
    },
  },
  plugins: [tailwindcssAnimate],
};

export default config;
