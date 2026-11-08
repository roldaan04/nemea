/**
 * Tests del escáner de secretos del bundle (runner nativo de Node: `npm run test:scripts`).
 * Ejecutan el script real contra carpetas temporales, como lo hace CI.
 */
import assert from 'node:assert/strict';
import { Buffer } from 'node:buffer';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { afterEach, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'check-bundle-secrets.mjs');
const dirs = [];

function scan(bundle) {
  const dir = mkdtempSync(join(tmpdir(), 'bundle-'));
  dirs.push(dir);
  writeFileSync(join(dir, 'entry.js'), bundle);
  return spawnSync(process.execPath, [SCRIPT, dir], { encoding: 'utf8' });
}

const b64url = (value) => Buffer.from(JSON.stringify(value)).toString('base64url');
// Forma de una service_role heredada de Supabase (JWT HS256). Firma inventada.
const legacyServiceRole = `${b64url({ alg: 'HS256', typ: 'JWT' })}.${b64url({
  iss: 'supabase',
  ref: 'abcdefghijklmnop',
  role: 'service_role',
})}.c2lnbmF0dXJhLWludmVudGFkYS1wYXJhLWxvcy10ZXN0cw`;

afterEach(() => {
  for (const dir of dirs.splice(0)) rmSync(dir, { recursive: true, force: true });
});

test('un bundle limpio pasa', () => {
  const result = scan('var key="sb_publishable_abc";var prefix="sb_secret_";');
  assert.equal(result.status, 0, result.stderr);
});

test('detecta una clave secreta nueva de Supabase', () => {
  const result = scan('var k="sb_secret_ABCDEFGHIJKLMNOPQRSTUV";');
  assert.equal(result.status, 1);
  assert.match(result.stderr, /clave secreta de Supabase/);
});

test('detecta valores con forma de JWT (service_role heredada)', () => {
  // Regresión (auditoría M9): un JWT en un EXPO_PUBLIC_* pasaba el escáner.
  const result = scan(`var k="${legacyServiceRole}";`);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /JWT/);
});

test('detecta un JWT aunque vaya en una plantilla o entre comillas simples', () => {
  for (const quote of ["'", '`']) {
    const result = scan(`var k=${quote}${legacyServiceRole}${quote};`);
    assert.equal(result.status, 1, quote);
  }
});
