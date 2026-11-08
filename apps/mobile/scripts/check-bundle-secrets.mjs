/**
 * Falla si el bundle exportado contiene secretos que nunca deben llegar al móvil.
 *
 * Uso: npx expo export --platform android --no-bytecode --output-dir dist-check
 *      node scripts/check-bundle-secrets.mjs dist-check
 *
 * Se analiza el JavaScript SIN compilar a Hermes: en el bytecode las cadenas van pegadas y el
 * prefijo `'sb_secret_'` (que aparece legítimamente en env.ts y en @supabase/functions-js)
 * se confundiría con una clave. En JS, una clave real es un literal entre comillas con el
 * prefijo seguido de al menos 16 caracteres. También se rechaza cualquier literal con forma de
 * JWT. Tests: `npm run test:scripts`.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';

const FORBIDDEN = [
  { name: 'clave secreta de Supabase', pattern: /["'`]sb_secret_[A-Za-z0-9_-]{16,}/ },
  { name: 'variable SUPABASE_SECRET_KEY', pattern: /SUPABASE_SECRET_KEY/ },
  { name: 'service role key heredada', pattern: /SUPABASE_SERVICE_ROLE_KEY/ },
  // Cualquier JWT literal (cabecera y payload JSON en base64url empiezan por `eyJ`): las claves
  // heredadas de Supabase (anon y service_role) son JWT, y la app solo usa la publicable nueva.
  // Sin esto, una service_role en un EXPO_PUBLIC_* pasaba el escáner (auditoría M9).
  {
    name: 'valor con forma de JWT (¿clave heredada de Supabase?)',
    pattern: /["'`]eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{16,}/,
  },
];

function* files(dir) {
  for (const entry of readdirSync(dir)) {
    const path = join(dir, entry);
    if (statSync(path).isDirectory()) yield* files(path);
    else yield path;
  }
}

const root = process.argv[2];
if (!root) {
  console.error('Uso: node scripts/check-bundle-secrets.mjs <carpeta-del-export>');
  process.exit(2);
}

const findings = [];
let scanned = 0;
for (const path of files(root)) {
  if (path.endsWith('.hbc')) {
    console.error(`Bytecode Hermes en ${path}: exporta con --no-bytecode para poder analizarlo.`);
    process.exit(2);
  }
  if (!/\.(js|map|json|html)$/.test(path)) continue;
  scanned += 1;
  const content = readFileSync(path, 'latin1');
  for (const { name, pattern } of FORBIDDEN) {
    if (pattern.test(content)) findings.push(`${name} en ${path}`);
  }
}

if (scanned === 0) {
  console.error(`No se encontró ningún bundle en ${root}`);
  process.exit(2);
}
if (findings.length > 0) {
  console.error(`✖ Secretos en el bundle:\n  ${findings.join('\n  ')}`);
  process.exit(1);
}
console.log(`✔ Sin secretos en ${scanned} archivos del bundle.`);
