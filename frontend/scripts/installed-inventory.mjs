import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath, URL } from 'node:url';
import process from 'node:process';

// Inspect real package directories in pnpm's local virtual store. Symlinks
// resolve already-counted dependencies, and unavailable optional packages
// have no installed package directory.
const store = fileURLToPath(new URL('../node_modules/.pnpm/', import.meta.url));
const packages = new Map();

function inspect(directory) {
  if (!existsSync(directory)) return;
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const path = join(directory, entry.name);
    if (entry.name.startsWith('@')) {
      inspect(path);
      continue;
    }
    const manifest = join(path, 'package.json');
    if (!existsSync(manifest)) continue;
    const { name, version } = JSON.parse(readFileSync(manifest, 'utf8'));
    if (!name || !version) throw new Error('Invalid installed package manifest');
    packages.set(`${name}@${version}`, { name, version });
  }
}

for (const entry of readdirSync(store, { withFileTypes: true })) {
  if (entry.isDirectory() && entry.name !== 'node_modules') {
    inspect(join(store, entry.name, 'node_modules'));
  }
}
if (packages.size === 0) throw new Error('No installed frontend packages');
process.stdout.write(JSON.stringify([...packages.values()].sort((a, b) =>
  a.name.localeCompare(b.name) || a.version.localeCompare(b.version)), null, 2) + '\n');
