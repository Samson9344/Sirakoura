// @ts-check
import { defineConfig } from 'astro/config';
import { readdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

// Chemins relatifs après la construction : le site s'ouvre aussi bien en ligne
// (à la racine ou dans un sous-dossier) qu'en double-cliquant sur dist/index.html.
const cheminsRelatifs = () => ({
  name: 'chemins-relatifs',
  hooks: {
    'astro:build:done': async ({ dir }) => {
      const root = fileURLToPath(dir);
      for (const f of await readdir(root, { recursive: true })) {
        const p = join(root, f);
        if (f.endsWith('.html')) {
          const depth = f.split(/[\\/]/).length - 1;
          const pre = depth ? '../'.repeat(depth) : './';
          let s = await readFile(p, 'utf8');
          s = s.replace(/(href|src|content)="\/(?!\/)/g, `$1="${pre}`);
          await writeFile(p, s);
        } else if (f.endsWith('.css')) {
          let s = await readFile(p, 'utf8');
          s = s.replace(/url\(\/_astro\//g, 'url(./');
          await writeFile(p, s);
        }
      }
    },
  },
});

// Adresse du site : à définir. Renseigner `site` une fois le domaine choisi.
export default defineConfig({
  // site: 'https://ADRESSE-DU-SITE',
  build: { inlineStylesheets: 'never' },
  integrations: [cheminsRelatifs()],
});
