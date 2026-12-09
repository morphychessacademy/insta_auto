/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        morphy: {
          navy: '#1A365D',
          dark: '#112A4A',
          blue: '#2C5282',
          gold: '#F5A623',
          yellow: '#FFE58A',
          slate: '#E2E8F0',
          surface: '#F6F8FA',
        },
      },
      fontFamily: {
        heading: ['"Plus Jakarta Sans"', 'Inter', 'sans-serif'],
        body: ['Inter', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
