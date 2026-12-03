// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Set SITE_URL in Vercel (Project → Settings → Environment Variables) once the domain is known.
export default defineConfig({
  site: process.env.SITE_URL || 'https://viinx-fan.vercel.app',
  integrations: [sitemap()],
  build: { format: 'directory' },
});
