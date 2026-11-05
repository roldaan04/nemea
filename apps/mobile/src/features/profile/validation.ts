import { z } from 'zod';

import { birthDateSchema, termsSchema } from '@/features/auth/validation';

export const DISPLAY_NAME_MAX_LENGTH = 30;

const usernameSchema = z.string().trim().min(1, 'Elige un nombre de usuario.');
const displayNameSchema = z
  .string()
  .trim()
  .min(1, 'Escribe cómo quieres que te vean.')
  .max(DISPLAY_NAME_MAX_LENGTH, `Como mucho ${DISPLAY_NAME_MAX_LENGTH} caracteres.`);

/**
 * «Crea tu perfil». Fecha y términos solo se exigen si no llegan del registro (por ejemplo,
 * si la app se cerró entre la verificación del email y este paso).
 */
export function createProfileSchema(needsRegistrationData: boolean) {
  return z.object({
    username: usernameSchema,
    displayName: displayNameSchema,
    birthDate: needsRegistrationData
      ? birthDateSchema
      : z.object({ day: z.string(), month: z.string(), year: z.string() }),
    termsAccepted: needsRegistrationData ? termsSchema : z.boolean(),
    marketingOptIn: z.boolean(),
  });
}
export type CreateProfileValues = z.input<ReturnType<typeof createProfileSchema>>;

export const editProfileSchema = z.object({
  username: usernameSchema,
  displayName: displayNameSchema,
  marketingOptIn: z.boolean(),
});
export type EditProfileValues = z.input<typeof editProfileSchema>;
