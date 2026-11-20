import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// 构建为 IIFE + 单一 CSS：由 src/billkit/webuild.py 把产物内联进模板，
// 最终生成可离线双击的 web/workbench.html（数据由 window.__WORKBENCH__ 注入）。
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
