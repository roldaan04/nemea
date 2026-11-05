import { ageOn, isRealDate, isValidUsernameFormat, todayLocal, toIsoDate } from './policy';
import { birthDateSchema, signUpSchema, UNDERAGE_MESSAGE } from './validation';

const today = todayLocal();
const yearsAgo = (years: number, dayOffset = 0) => {
  const date = new Date(today.year - years, today.month - 1, today.day + dayOffset);
  return {
    day: String(date.getDate()),
    month: String(date.getMonth() + 1),
    year: String(date.getFullYear()),
  };
};

const firstIssue = (input: unknown) =>
  birthDateSchema.safeParse(input).error?.issues[0]?.message ?? null;

describe('policy (espejo de la API)', () => {
  it('calcula la edad con el criterio del 29 de febrero', () => {
    const born = { year: 2012, month: 2, day: 29 };
    expect(ageOn(born, { year: 2026, month: 2, day: 28 })).toBe(13);
    expect(ageOn(born, { year: 2026, month: 3, day: 1 })).toBe(14);
  });

  it('descarta fechas imposibles', () => {
    expect(isRealDate({ year: 2026, month: 2, day: 31 })).toBe(false);
    expect(isRealDate({ year: 2025, month: 2, day: 29 })).toBe(false);
    expect(isRealDate({ year: 2024, month: 2, day: 29 })).toBe(true);
  });

  it('formatea la fecha en ISO', () => {
    expect(toIsoDate({ year: 2000, month: 5, day: 7 })).toBe('2000-05-07');
  });

  it.each([
    ['ana_garcia', true],
    ['ab', false],
    ['.ana', false],
    ['ana.', false],
    ['ana..g', false],
    ['Ana', false],
  ])('formato de username %s → %s', (username, valid) => {
    expect(isValidUsernameFormat(username)).toBe(valid);
  });
});

describe('birthDateSchema', () => {
  it('acepta a quien cumple hoy la edad mínima', () => {
    expect(firstIssue(yearsAgo(14))).toBeNull();
  });

  it('bloquea a menores con un mensaje claro', () => {
    expect(firstIssue(yearsAgo(14, 1))).toBe(UNDERAGE_MESSAGE);
  });

  it.each([
    [{ day: '31', month: '2', year: '2000' }],
    [{ day: '', month: '1', year: '2000' }],
    [{ day: '1', month: '1', year: '99' }],
  ])('rechaza fechas incompletas o imposibles %o', (input) => {
    expect(firstIssue(input)).toBe('Escribe una fecha válida (DD/MM/AAAA).');
  });

  it('rechaza fechas futuras', () => {
    expect(firstIssue(yearsAgo(-1))).toBe('Revisa tu fecha de nacimiento.');
  });
});

describe('signUpSchema', () => {
  const valid = {
    email: '  Ana@Example.com ',
    password: 'Contraseña123',
    birthDate: { day: '1', month: '1', year: '2000' },
    termsAccepted: true,
    marketingOptIn: false,
  };

  it('acepta un registro válido', () => {
    expect(signUpSchema.safeParse(valid).success).toBe(true);
  });

  it.each([
    [{ password: 'corta1' }, 'Usa al menos 10 caracteres.'],
    [{ password: 'sinnumerosaqui' }, 'Incluye al menos un número.'],
    [{ password: '1234567890' }, 'Incluye al menos una letra.'],
    [{ termsAccepted: false }, 'Tienes que aceptar los Términos y la Política de privacidad.'],
    [{ email: 'no-es-email' }, 'Ese email no parece válido.'],
  ])('rechaza %o', (override, message) => {
    const result = signUpSchema.safeParse({ ...valid, ...override });
    expect(result.error?.issues[0]?.message).toBe(message);
  });
});
