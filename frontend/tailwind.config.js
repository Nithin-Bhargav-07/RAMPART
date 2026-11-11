/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          teal: {
            DEFAULT: '#0F766E',
            hover: '#0D645E',
            dark: '#0A4C47',
            light: '#148A96',
            soft: '#E8F2EF',
          },
          blue: {
            DEFAULT: '#4169E1',
            hover: '#3155C8',
            dark: '#2744A3',
            light: '#5B7FF5',
            soft: '#EFF3FE',
          },
          ivory: {
            DEFAULT: '#FCFAF7',
            muted: '#F5F2EC',
            dark: '#EDE7DC',
          },
          slate: {
            DEFAULT: '#101820',
            shell: '#0B1117',
            card: '#16222F',
            border: '#243344',
          },
        },
        status: {
          healthy: {
            DEFAULT: '#10B981',
            soft: '#ECFDF5',
            text: '#065F46',
            border: '#A7F3D0',
          },
          warning: {
            DEFAULT: '#F59E0B',
            soft: '#FFFBEB',
            text: '#92400E',
            border: '#FDE68A',
          },
          critical: {
            DEFAULT: '#EF4444',
            soft: '#FEF2F2',
            text: '#991B1B',
            border: '#FECACA',
          },
          insufficient: {
            DEFAULT: '#64748B',
            soft: '#F8FAFC',
            text: '#334155',
            border: '#CBD5E1',
          },
        },
      },
      fontFamily: {
        display: [
          '"Barlow Condensed"',
          '-apple-system',
          'BlinkMacSystemFont',
          'sans-serif',
        ],
        sans: [
          '"IBM Plex Sans"',
          'Inter',
          '-apple-system',
          'BlinkMacSystemFont',
          'Segoe UI',
          'Roboto',
          'Helvetica Neue',
          'Arial',
          'sans-serif',
        ],
        mono: [
          '"IBM Plex Mono"',
          'JetBrains Mono',
          'SFMono-Regular',
          'Menlo',
          'Monaco',
          'Consolas',
          'monospace',
        ],
      },
    },
  },
  plugins: [],
};
