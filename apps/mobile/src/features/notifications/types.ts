import type { components } from '@/shared/api/schema';

/** Avisos del feed (Fase 7). `kind` es `string`: puede crecer; se muestra `title`/`body`. */
export type ActivityItem = components['schemas']['ActivityItem'];
export type ActivityPage = components['schemas']['ActivityPage'];

/** Qué avisos llegan por push (decisión #31). El feed los recibe siempre todos. */
export type NotificationPreferences = components['schemas']['NotificationPreferencesBody'];
export type NotificationPreferenceKey = keyof NotificationPreferences;
