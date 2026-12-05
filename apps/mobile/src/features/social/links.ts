import { APP_NAME, APP_SCHEME } from '@/shared/brand';

/*
 * Enlaces y textos para compartir (Fase 7, ADR 0008). La API devuelve rutas de la app sin esquema
 * (`/invite/ABCD2345`); aquí se convierten en `nemea://…` con el esquema de `brand.ts`.
 *
 * WhatsApp y otras apps no hacen pulsables los esquemas propios, así que el texto lleva también
 * el código para escribirlo a mano. Los enlaces universales llegarán con el dominio (#14).
 */

/** `/invite/ABC` → `nemea://invite/ABC`. */
export function appLink(path: string): string {
  return `${APP_SCHEME}://${path.replace(/^\/+/, '')}`;
}

/** Código legible: «ABCD-2345». La API acepta guiones, espacios y minúsculas. */
export function formatCode(code: string): string {
  return code.length === 8 ? `${code.slice(0, 4)}-${code.slice(4)}` : code;
}

export function friendInviteMessage(code: string, path: string): string {
  return (
    `Te reto en ${APP_NAME}: añádeme como amigo y a ver quién puntúa más. ` +
    `Abre ${appLink(path)} o usa mi código ${formatCode(code)} en Amigos.`
  );
}

export function groupInviteMessage(groupName: string, code: string, path: string): string {
  return (
    `Únete a «${groupName}» en ${APP_NAME} y compite en nuestro ranking. ` +
    `Abre ${appLink(path)} o usa el código ${formatCode(code)} en Amigos › Grupos.`
  );
}

/**
 * Ruta interna segura a partir de un enlace recibido (push o feed): solo rutas propias conocidas.
 * Devuelve `null` si no se reconoce, para no navegar a sitios inesperados.
 */
const ALLOWED_PREFIXES = [
  '/friends',
  '/users/',
  '/groups/',
  '/ranking',
  '/challenges', // ficha (`/challenges/ID`) y catálogo por pestaña (`/challenges?tab=league`)
  '/participations/', // intento validado o no validado (decisión #31)
  '/profile', // logro desbloqueado
  '/join/',
  '/invite/',
];

export function safeAppPath(link: unknown): string | null {
  if (typeof link !== 'string' || !link.startsWith('/') || link.startsWith('//')) return null;
  return ALLOWED_PREFIXES.some((prefix) => link === prefix || link.startsWith(prefix))
    ? link
    : null;
}
