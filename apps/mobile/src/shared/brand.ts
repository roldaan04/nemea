/**
 * Identidad de marca centralizada (regla 8 de CLAUDE.md).
 *
 * La viabilidad legal del nombre está pendiente (decisiones-pendientes #14): renombrar la app
 * debe costar un cambio aquí, no cien. Sin imports de React Native porque `app.config.ts`
 * también lo importa en Node.
 *
 * Los identificadores de tienda (bundle id / package) son PROVISIONALES hasta cerrar el dominio
 * de marca; cambiarlos después de publicar en tiendas crea una app nueva.
 */
export const APP_NAME = 'NEMEA';

/** Slug de Expo (URL del proyecto en Expo Services). */
export const APP_SLUG = 'nemea';

/** Scheme para deep links: `nemea://...`. */
export const APP_SCHEME = 'nemea';

/** Bundle identifier de iOS y package de Android (provisionales). */
export const IOS_BUNDLE_ID = 'com.tuadministrativo.nemea';
export const ANDROID_PACKAGE = 'com.tuadministrativo.nemea';

/**
 * Slogan dividido en partes: la última ("Supéralo.") se pinta en `primary` (nemea-design §8).
 */
export const APP_SLOGAN_PARTS = ['Hazlo.', 'Mídelo.', 'Supéralo.'] as const;
export const APP_SLOGAN = APP_SLOGAN_PARTS.join(' ');
