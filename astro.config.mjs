import { defineConfig } from 'astro/config';
import svelte from '@astrojs/svelte';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  devToolbar: { enabled: false }, // It lies over the time bar.
  integrations: [svelte()],
  vite: { plugins: [tailwindcss()] },
});
