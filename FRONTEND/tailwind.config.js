/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f0f5ff',
          100: '#e0eaff',
          200: '#c2d5ff',
          300: '#94b4ff',
          400: '#5e8eff',
          500: '#2563eb',
          600: '#1d4ed8',
          700: '#1a3fb0',
          800: '#1a3590',
          900: '#162d78',
        },
        legal: {
          dark: '#1d1d1f',
          mid: '#2d2d30',
          accent: '#0071e3',
          highlight: '#ff3b30',
        },
        surface: {
          primary: '#ffffff',
          secondary: '#f5f5f7',
          tertiary: '#fbfbfd',
        },
        accent: {
          blue: '#0071e3',
          green: '#34c759',
          red: '#ff3b30',
          orange: '#ff9500',
          purple: '#af52de',
        },
      },
      fontFamily: {
        sans: [
          'SF Pro Display', '-apple-system', 'BlinkMacSystemFont',
          'Inter', 'Segoe UI', 'Helvetica Neue', 'Arial', 'sans-serif',
        ],
      },
      borderRadius: {
        'apple': '12px',
        'apple-lg': '18px',
        'apple-xl': '22px',
      },
      boxShadow: {
        'apple-sm': '0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.06)',
        'apple': '0 2px 8px rgba(0,0,0,0.04), 0 4px 24px rgba(0,0,0,0.04)',
        'apple-md': '0 4px 12px rgba(0,0,0,0.06), 0 8px 32px rgba(0,0,0,0.04)',
        'apple-lg': '0 8px 24px rgba(0,0,0,0.08), 0 16px 56px rgba(0,0,0,0.06)',
        'apple-hover': '0 4px 16px rgba(0,0,0,0.08), 0 12px 40px rgba(0,0,0,0.06)',
      },
      animation: {
        'fade-in': 'fadeIn 0.5s ease-out',
        'slide-up': 'slideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1)',
        'slide-down': 'slideDown 0.4s cubic-bezier(0.16, 1, 0.3, 1)',
        'scale-in': 'scaleIn 0.4s cubic-bezier(0.16, 1, 0.3, 1)',
        'float': 'float 6s ease-in-out infinite',
        'pulse-slow': 'pulse 3s ease-in-out infinite',
        'shimmer': 'shimmer 2s linear infinite',
        'orbit': 'orbit 8s linear infinite',
        'scan-line': 'scanLine 2.5s ease-in-out infinite',
      },
      keyframes: {
        fadeIn: { '0%': { opacity: '0' }, '100%': { opacity: '1' } },
        slideUp: { '0%': { opacity: '0', transform: 'translateY(20px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
        slideDown: { '0%': { opacity: '0', transform: 'translateY(-10px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
        scaleIn: { '0%': { opacity: '0', transform: 'scale(0.95)' }, '100%': { opacity: '1', transform: 'scale(1)' } },
        float: { '0%, 100%': { transform: 'translateY(0)' }, '50%': { transform: 'translateY(-10px)' } },
        shimmer: { '0%': { backgroundPosition: '-200% 0' }, '100%': { backgroundPosition: '200% 0' } },
        orbit: { '0%': { transform: 'rotate(0deg)' }, '100%': { transform: 'rotate(360deg)' } },
        scanLine: { '0%': { top: '0%', opacity: '0' }, '10%': { opacity: '1' }, '90%': { opacity: '1' }, '100%': { top: '100%', opacity: '0' } },
      },
    },
  },
  plugins: [require('@tailwindcss/typography')],
};
