/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'naver': '#03CF5D',
        'kakao': '#FFCD00',
        'meta': '#1877F2',
        'google': '#4285F4',
      }
    },
  },
  plugins: [],
}