import type { IconTint } from '@/shared/components';
import type { IconName } from '@/shared/icons/registry';

import type { NotificationPreferenceKey } from './types';

/*
 * Textos de la pantalla «Avisos» (decisión #31). Las horas reflejan
 * `apps/api/app/modules/notifications/policy.py`; si cambian allí, cambian aquí.
 */
export const QUIET_HOURS_LABEL = 'de 22:00 a 9:00';

export type PreferenceOption = {
  key: NotificationPreferenceKey;
  title: string;
  description: string;
  icon: IconName;
  tint: IconTint;
};

/** Categorías, en el orden en que se muestran. */
export const CATEGORY_OPTIONS: readonly PreferenceOption[] = [
  {
    key: 'validations',
    title: 'Validaciones',
    description: 'Cuando revisan tu intento: si vale, con tu puesto, y si no, por qué.',
    icon: 'check',
    tint: 'primary',
  },
  {
    key: 'ranking',
    title: 'Ranking',
    description: 'Si te superan en tu grupo o alguien bate tu récord.',
    icon: 'crown',
    tint: 'ranking',
  },
  {
    key: 'reminders',
    title: 'Recordatorio de Liga',
    description: 'El sábado por la tarde, si aún te quedan retos de Liga esa semana.',
    icon: 'calendar',
    tint: 'primary',
  },
  {
    key: 'achievements',
    title: 'Logros',
    description: 'Cuando desbloqueas uno nuevo.',
    icon: 'achievement',
    tint: 'xp',
  },
  {
    key: 'social',
    title: 'Amigos y grupos',
    description: 'Solicitudes de amistad, amistades aceptadas e invitaciones a grupos.',
    icon: 'group',
    tint: 'primary',
  },
];

export const QUIET_HOURS_OPTION: PreferenceOption = {
  key: 'quiet_hours',
  title: 'Horas de silencio',
  description: `Nada suena ${QUIET_HOURS_LABEL}: lo que llegue de noche te avisa a las 9:00.`,
  icon: 'quietHours',
  tint: 'primary',
};
