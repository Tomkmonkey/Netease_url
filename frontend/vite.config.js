import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

const backend = process.env.VITE_API_PROXY || 'http://127.0.0.1:5000';

const apiRoutes = [
  '/health',
  '/song',
  '/Song_V1',
  '/search',
  '/Search',
  '/playlist',
  '/Playlist',
  '/album',
  '/Album',
  '/download',
  '/Download',
  '/resolve',
  '/login',
  '/api',
];

const proxy = Object.fromEntries(apiRoutes.map((route) => [route, { target: backend, changeOrigin: true }]));

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy,
  },
  preview: {
    host: '0.0.0.0',
    port: 4173,
    proxy,
  },
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    emptyOutDir: true,
    sourcemap: false,
  },
});
