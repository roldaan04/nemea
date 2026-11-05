import { z } from 'zod';

import { APP_NAME } from '@/shared/brand';

import {
  ageOn,
  isRealDate,
  MAX_AGE_YEARS,
  MIN_AGE_YEARS,
  OTP_LENGTH,
  PASSWORD_MIN_LENGTH,
  todayLocal,
} from './policy';

/** Esquemas de los formularios de autenticación (validación de UX; la API valida de nuevo). */

const trimmed = (value: unknown) => (typeof value === 'string' ? value.trim() : value);

export const emailSchema = z.preprocess(
  trimmed,
  z.string().min(1, 'Escribe tu email.').pipe(z.email('Ese email no parece válido.')),
);

export const newPasswordSchema = z
  .string()
  .min(PASSWORD_MIN_LENGTH, `Usa al menos ${PASSWORD_MIN_LENGTH} caracteres.`)
  .regex(/\p{L}/u, 'Incluye al menos una letra.')
  .regex(/\d/, 'Incluye al menos un número.');

export const otpSchema = z
  .string()
  .regex(new RegExp(`^\\d{${OTP_LENGTH}}$`), `Escribe los ${OTP_LENGTH} dígitos del código.`);

export const UNDERAGE_MESSAGE = `Para usar ${APP_NAME} tienes que tener al menos ${MIN_AGE_YEARS} años.`;

export type BirthDateInput = { day: string; month: string; year: string };

export const birthDateSchema = z
  .object({ day: z.string(), month: z.string(), year: z.string() })
  .superRefine((value, ctx) => {
    const date = { day: Number(value.day), month: Number(value.month), year: Number(value.year) };
    if (!value.day || !value.month || value.year.length !== 4 || !isRealDate(date)) {
      ctx.addIssue({ code: 'custom', message: 'Escribe una fecha válida (DD/MM/AAAA).' });
      return;
    }
    const age = ageOn(date, todayLocal());
    if (age < 0 || age > MAX_AGE_YEARS) {
      ctx.addIssue({ code: 'custom', message: 'Revisa tu fecha de nacimiento.' });
    } else if (age < MIN_AGE_YEARS) {
      ctx.addIssue({ code: 'custom', message: UNDERAGE_MESSAGE });
    }
  });

export const termsSchema = z
  .boolean()
  .refine((accepted) => accepted, 'Tienes que aceptar los Términos y la Política de privacidad.');

export const signUpSchema = z.object({
  email: emailSchema,
  password: newPasswordSchema,
  birthDate: birthDateSchema,
  termsAccepted: termsSchema,
  marketingOptIn: z.boolean(),
});
export type SignUpValues = z.input<typeof signUpSchema>;

export const signInSchema = z.object({
  email: emailSchema,
  password: z.string().min(1, 'Escribe tu contraseña.'),
});
export type SignInValues = z.input<typeof signInSchema>;

export type ResetPasswordValues = { code: string; password: string; confirm: string };

/** Código + contraseña nueva. Sin código cuando ya se validó (sesión de recuperación abierta). */
export function resetPasswordSchema(requireCode: boolean) {
  return z
    .object({
      code: requireCode ? otpSchema : z.string(),
      password: newPasswordSchema,
      confirm: z.string(),
    })
    .refine((value) => value.password === value.confirm, {
      path: ['confirm'],
      message: 'Las contraseñas no coinciden.',
    });
}
