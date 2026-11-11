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
        rampart: {
          main: 'var(--rampart-main-bg)',
          sidebar: 'var(--rampart-sidebar-bg)',
          nav: 'var(--rampart-nav-bg)',
          card: 'var(--rampart-card-bg)',
          elevated: 'var(--rampart-elevated-bg)',
          border: 'var(--rampart-border)',
          accent: 'var(--rampart-accent)',
          accentHover: 'var(--rampart-accent-hover)',
          accentActive: 'var(--rampart-accent-active)',
          textPrimary: 'var(--rampart-text-primary)',
          textSecondary: 'var(--rampart-text-secondary)',
          textMuted: 'var(--rampart-text-muted)',
        },
        brand: {
          accent: {
            DEFAULT: '#477BC4',
            hover: '#356BAF',
            light: '#83A9E8',
            lightHover: '#9AB9ED',
            soft: '#EAF1FA',
            darkActive: '#26364B',
          },
          // Alias teal to the primary accent to eliminate all green/teal identity
          teal: {
            DEFAULT: '#477BC4',
            hover: '#356BAF',
            dark: '#26364B',
            light: '#83A9E8',
            soft: '#EAF1FA',
          },
          blue: {
            DEFAULT: '#477BC4',
            hover: '#356BAF',
            dark: '#26364B',
            light: '#83A9E8',
            soft: '#EAF1FA',
          },
          ivory: {
            DEFAULT: '#F4F5F7',
            muted: '#F9FAFB',
            dark: '#E1E5EB',
          },
          slate: {
            DEFAULT: '#111318',
            shell: '#111318',
            sidebar: '#191D25',
            sidebarLight: '#171B22',
            card: '#202630',
            elevated: '#252D38',
            border: '#303946',
          },
        },
        status: {
          healthy: {
            DEFAULT: '#55A985',
            soft: '#EBF6F1',
            text: '#245942',
            border: '#B6DEC9',
          },
          warning: {
            DEFAULT: '#D6A34D',
            soft: '#FCF7ED',
            text: '#7D5715',
            border: '#F2D79E',
          },
          critical: {
            DEFAULT: '#E36B72',
            soft: '#FDF1F2',
            text: '#8B2127',
            border: '#F4B6BA',
          },
          insufficient: {
            DEFAULT: '#8992A0',
            soft: '#F4F5F7',
            text: '#626C7A',
            border: '#E1E5EB',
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
