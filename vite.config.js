import { defineConfig } from 'vite';

export default defineConfig({
  base: './',
  resolve: {
    alias: {
      // Ensure addons (GLTFLoader, OrbitControls, RoomEnvironment) share the exact same WebGPU/core instance
      three: 'three',
    },
  },
  build: {
    target: 'esnext',
    sourcemap: false,
  },
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
  },
});
