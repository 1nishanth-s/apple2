/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        sand: {
          bg: '#F4EBDD',
          card: '#FFFDF8',
          sidebar: '#E6D5B8',
          border: '#DECDB3',
          glyph: '#C4A574',
        },
        terracotta: {
          DEFAULT: '#B34230',
          hover: '#963425',
          soft: 'rgba(179, 66, 48, 0.10)',
        },
        ink: {
          DEFAULT: '#2B2923',
          muted: '#635D50',
          subtle: '#8A8374',
        },
        oasis: {
          DEFAULT: '#3F6A4B',
          soft: 'rgba(63, 106, 75, 0.12)',
        },
        canvas: {
          bg: '#F4EBDD',
          panel: '#FFFDF8',
          panelAlt: '#F8F1E5',
          border: '#DECDB3',
          borderAlt: '#D1BA97',
        },
        accent: {
          DEFAULT: '#B34230',
          soft: '#B34230',
          dim: '#963425',
        },
        status: {
          ok: '#3F6A4B',
          warn: '#9D6122',
          err: '#B34230',
          info: '#45697A',
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        display: ['"Outfit"', '"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        card: '0 3px 12px -2px rgba(43, 41, 35, 0.08), 0 1px 3px rgba(43, 41, 35, 0.05)',
        selected: '0 10px 26px -6px rgba(179, 66, 48, 0.26), 0 0 0 1px rgba(179, 66, 48, 0.35)',
      },
    },
  },
  plugins: [],
};
