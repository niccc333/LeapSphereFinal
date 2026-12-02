import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import { viteStaticCopy } from 'vite-plugin-static-copy';

const __dirname = dirname(fileURLToPath(import.meta.url));

// Multi-page static site: every folder with an index.html is an entry point,
// so `npm run build` outputs all pages (not just /index.html).
export default defineConfig({
  plugins: [
    // Classic <script src> / non-bundled files are left as-is by Vite,
    // so copy them through to dist to keep the build working.
    viteStaticCopy({
      targets: [
        { src: 'js', dest: '.' },
        { src: 'GSAP/dist', dest: '.' },
        { src: 'vendor', dest: '.' },
        { src: 'assets/logo.png', dest: '.' },
        // Referenced from inside inline SVG (<image href>), which Vite doesn't rewrite.
        { src: 'assets/leapsphere-icon.svg', dest: '.' },
        { src: 'robots.txt', dest: '.' },
        { src: 'sitemap.xml', dest: '.' },
      ],
    }),
  ],
  server: {
    port: 5173,
    strictPort: true,
    open: false,
  },
  preview: {
    port: 4173,
    strictPort: true,
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    rollupOptions: {
      input: {
        main: resolve(__dirname, 'index.html'),
        'how-we-work': resolve(__dirname, 'how-we-work/index.html'),
        pricing: resolve(__dirname, 'pricing/index.html'),
        about: resolve(__dirname, 'about/index.html'),
        partners: resolve(__dirname, 'partners/index.html'),
        assessment: resolve(__dirname, 'assessment/index.html'),
        kit: resolve(__dirname, 'kit/index.html'),
        book: resolve(__dirname, 'book/index.html'),
        animations: resolve(__dirname, 'animations/index.html'),
        privacy: resolve(__dirname, 'privacy/index.html'),
        terms: resolve(__dirname, 'terms/index.html'),
        'brand-questionnaire': resolve(__dirname, 'brand-questionnaire/index.html'),
      },
    },
  },
});
