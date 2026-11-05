import { APP_NAME } from '@/shared/brand';
import { CURRENT_TERMS_VERSION, MIN_AGE_YEARS } from '@/features/auth/policy';

/**
 * Textos legales PROVISIONALES (Fase 1). Pendientes de redacción y revisión legal antes de
 * publicar (decisiones-pendientes #15 y #16). Al cambiarlos, sube `CURRENT_TERMS_VERSION` en
 * la app y en la API para pedir de nuevo la aceptación.
 */
export type LegalDocument = {
  title: string;
  version: string;
  sections: { heading: string; body: string }[];
};

export const TERMS: LegalDocument = {
  title: 'Términos de uso',
  version: CURRENT_TERMS_VERSION,
  sections: [
    {
      heading: 'Texto provisional',
      body: `Estos términos son un borrador para la fase de desarrollo de ${APP_NAME} y se sustituirán por la versión revisada legalmente antes del lanzamiento.`,
    },
    {
      heading: 'Quién puede usar la app',
      body: `Para crear una cuenta tienes que tener al menos ${MIN_AGE_YEARS} años. Te pedimos tu fecha de nacimiento solo para comprobarlo.`,
    },
    {
      heading: 'Juego limpio',
      body: 'Los resultados se validan y se comparan en rankings. Pagar nunca te da ventaja en la clasificación. Las trampas, la suplantación o los vídeos manipulados pueden suponer la pérdida de puntos o de la cuenta.',
    },
    {
      heading: 'Tu cuenta',
      body: 'Eres responsable de mantener tu contraseña segura. Puedes eliminar tu cuenta en cualquier momento desde tu perfil.',
    },
  ],
};

export const PRIVACY: LegalDocument = {
  title: 'Política de privacidad',
  version: CURRENT_TERMS_VERSION,
  sections: [
    {
      heading: 'Texto provisional',
      body: 'Esta política es un borrador y se sustituirá por la versión revisada legalmente antes del lanzamiento.',
    },
    {
      heading: 'Qué datos guardamos',
      body: 'Tu email (para identificarte), tu nombre de usuario y nombre visible (públicos en la app), tu fecha de nacimiento (privada: solo para comprobar la edad mínima) y tus preferencias de comunicaciones.',
    },
    {
      heading: 'Comunicaciones comerciales',
      body: 'Solo te escribiremos con novedades y ofertas si lo aceptas. Puedes cambiarlo cuando quieras desde tu perfil.',
    },
    {
      heading: 'Tus derechos',
      body: 'Puedes consultar y corregir tus datos desde tu perfil y eliminar tu cuenta y tus datos en cualquier momento.',
    },
  ],
};
