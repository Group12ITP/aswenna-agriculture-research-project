import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const backendPort = process.env.BACKEND_PORT || env.BACKEND_PORT || process.env.PORT || env.PORT || '4000';
  const backendTarget = process.env.BACKEND_URL || env.BACKEND_URL || `http://localhost:${backendPort}`;

  return {
    base: mode === 'integrated' ? '/aswanna/' : '/',
    define: mode === 'integrated' ? { 'import.meta.env.VITE_BILL_SCAN': JSON.stringify('on') } : {},
    plugins: [react()],
    server: {
      port: 3000,
      proxy: {
        '/api': {
          target: backendTarget,
          changeOrigin: true,
          secure: false,
        },
      },
    },
    test: {
      globals: true,
      environment: 'jsdom',
      setupFiles: './src/test/setup.js',
      css: false,
    },
  };
});
