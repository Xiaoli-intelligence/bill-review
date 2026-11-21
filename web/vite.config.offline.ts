import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// 离线单文件构建：IIFE + 单一 CSS，由 src/billkit/webuild.py 内联进模板，
// 生成可离线双击的 web/workbench.html（数据由 window.__WORKBENCH__ 注入）。
// 注意：与在线 SPA 构建（vite.config.ts → dist-app）互补，二者共用同一套 src。
export default defineConfig({
  plugins: [react()],
  define: { 'process.env.NODE_ENV': JSON.stringify('production') },
  build: {
    target: 'es2019',
    outDir: 'dist',
    emptyOutDir: true,
    cssCodeSplit: false,
    minify: 'esbuild',
    lib: {
      entry: 'src/main.tsx',
      name: 'BillkitWorkbench',
      formats: ['iife'],
      fileName: () => 'workbench.js',
    },
    rollupOptions: {
      output: {
        assetFileNames: (a) => (a.name && a.name.endsWith('.css') ? 'workbench.css' : 'assets/[name][extname]'),
      },
    },
  },
});
