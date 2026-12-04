import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        canvas: 'var(--staffora-canvas)',
        surface: 'var(--staffora-surface)',
        'surface-border': 'var(--staffora-border)',
        foreground: 'var(--staffora-foreground)',
        'muted-foreground': 'var(--staffora-muted-foreground)',
        status: {
          success: 'var(--staffora-success)',
          'success-surface': 'var(--staffora-success-surface)',
          'success-border': 'var(--staffora-success-border)',
          warning: 'var(--staffora-warning)',
          'warning-surface': 'var(--staffora-warning-surface)',
          'warning-border': 'var(--staffora-warning-border)',
          critical: 'var(--staffora-critical)',
          'critical-surface': 'var(--staffora-critical-surface)',
          'critical-border': 'var(--staffora-critical-border)',
          neutral: 'var(--staffora-neutral)',
          'neutral-surface': 'var(--staffora-neutral-surface)',
        },
        navy: {
          DEFAULT: 'var(--staffora-navy)',
          50: '#EEF2F7',
          100: '#D5E0EC',
          700: '#16365C',
          900: 'var(--staffora-navy)',
        },
        primary: {
          200: '#C7D2FE',
          300: '#A5B4FC',
          400: '#818CF8',
          800: '#312E81',
          900: '#312E81',
          500: '#6366F1',
          DEFAULT: 'rgb(var(--staffora-primary) / <alpha-value>)',
          50: '#EEF2FF',
          100: '#E0E7FF',
          600: 'rgb(var(--staffora-primary) / <alpha-value>)',
          700: 'rgb(var(--staffora-primary-hover) / <alpha-value>)',
        },
      },
      fontFamily: {
        sans: ['var(--staffora-font-sans)'],
      },
      fontSize: {
        'page-title': ['clamp(1.75rem, 2.5vw, 2rem)', { lineHeight: '1.2' }],
      },
    },
  },
  plugins: [],
} satisfies Config;
