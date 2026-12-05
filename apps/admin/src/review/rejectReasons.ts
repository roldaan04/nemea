/** Motivos de rechazo frecuentes (los ve el usuario: claros, respetuosos y accionables). */
export const REJECT_REASONS = [
  'No se ve el ejercicio completo en el vídeo.',
  'La técnica no cumple las reglas del reto.',
  'El resultado del vídeo no coincide con el declarado.',
  'El vídeo está cortado o editado.',
  'Se supera el tiempo límite del reto.',
] as const;

export const REASON_MIN = 3;
export const REASON_MAX = 300;
