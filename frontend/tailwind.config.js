/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#1d2925',
        muted: '#718078',
        cream: '#f6f7f2',
        leaf: '#25815f',
        lime: '#d8f08a',
        line: '#e5e9e2',
      },
      boxShadow: {
        soft: '0 12px 40px rgba(27, 49, 39, .08)',
      },
    },
  },
  plugins: [],
};
