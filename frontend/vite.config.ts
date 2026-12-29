import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // 휴대폰에서 같은 와이파이로 접속할 수 있게 한다
    host: true,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
