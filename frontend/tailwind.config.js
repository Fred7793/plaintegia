/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        p1: { bg: '#fee2e2', border: '#f87171', text: '#991b1b', badge: '#ef4444' },
        p2: { bg: '#ffedd5', border: '#fb923c', text: '#92400e', badge: '#f97316' },
        p3: { bg: '#dcfce7', border: '#4ade80', text: '#14532d', badge: '#22c55e' },
        p4: { bg: '#f1f5f9', border: '#94a3b8', text: '#475569', badge: '#64748b' },
      },
    },
  },
  plugins: [],
}
