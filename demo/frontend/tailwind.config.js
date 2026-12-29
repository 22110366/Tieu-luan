/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        hcmute: {
          blue: '#0973BA',
          dark: '#004E89',
          red: '#EC2027',
          teal: '#0F766E',
          hilite: '#E6F2FA',
        },
      },
      fontFamily: {
        sans: ['"Segoe UI"', 'Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
