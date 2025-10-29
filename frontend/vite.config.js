import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [
    react()
  ],
  build: {
    // Performance optimizations
    target: 'es2015',
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true,
        drop_debugger: true
      }
    },
    rollupOptions: {
      output: {
        manualChunks: {
          // Vendor chunks for better caching
          vendor: ['react', 'react-dom'],
          leaflet: ['leaflet', 'react-leaflet', 'leaflet.markercluster'],
          utils: ['axios']
        }
      }
    },
    // Chunk size warnings
    chunkSizeWarningLimit: 1000,
    // Source maps for production debugging
    sourcemap: process.env.NODE_ENV === 'development'
  },
  server: {
    // Development server optimizations
    hmr: {
      overlay: false
    }
  },
  optimizeDeps: {
    // Pre-bundle dependencies for faster dev server startup
    include: [
      'react',
      'react-dom',
      'leaflet',
      'react-leaflet',
      'axios'
    ]
  },
  // Asset optimization
  assetsInclude: ['**/*.woff', '**/*.woff2'],
  
  // Performance hints
  define: {
    __DEV__: process.env.NODE_ENV === 'development'
  }
})