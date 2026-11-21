import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// 在线 SPA 构建（默认 `vite build`）：以 web/index.html 为入口，产出 dist-app/
// 包含 index.html + 哈希静态资源（assets/*），由后端 server 托管并以 SPA fallback 提供。
// 开发：`vite` 起 dev server（:5173），/api 代理到本地后端（:8787）。
export default defineConfig({
  plugins: [react()],
  base: '/',
  define: { 'process.env.NODE_ENV': JSON.stringify('production') },
  server: {
    port: 5173,
    proxy: { '/api': { target: 'http://127.0.0.1:8787', changeOrigin: true } },
  },
  build: {
    target: 'es2019',
    outDir: 'dist-app',
    emptyOutDir: true,
    sourcemap: false,
  },
});
