import { TextField } from '@/shared/components';
import { useDebouncedValue } from '@/shared/hooks/useDebouncedValue';
import { isValidUsernameFormat } from '@/features/auth/policy';

import { useUsernameAvailability } from '../api';

const AVAILABILITY_DEBOUNCE_MS = 400;
const FORMAT_HINT = '3–20 caracteres: letras minúsculas, números, «_» o «.».';

export type UsernameFieldProps = {
  value: string;
  onChange: (value: string) => void;
  /** Username actual (al editar): no se comprueba su disponibilidad. */
  current?: string;
  error?: string;
  editable?: boolean;
  hint?: string;
};

/**
 * Username con comprobación de disponibilidad en vivo (con espera de 400 ms entre consultas).
 * Solo informa: la API reserva el nombre al guardar y resuelve las carreras.
 */
export function UsernameField({
  value,
  onChange,
  current,
  error,
  editable = true,
  hint,
}: UsernameFieldProps) {
  const normalized = value.trim().toLowerCase();
  const debounced = useDebouncedValue(normalized, AVAILABILITY_DEBOUNCE_MS);
  const shouldCheck =
    editable && debounced.length > 0 && debounced !== current && isValidUsernameFormat(debounced);
  const availability = useUsernameAvailability(debounced, shouldCheck);

  let status: string | undefined = hint ?? FORMAT_HINT;
  let statusError: string | undefined;
  if (editable && normalized.length > 0 && !isValidUsernameFormat(normalized)) {
    statusError = FORMAT_HINT;
  } else if (shouldCheck && debounced === normalized) {
    if (availability.isFetching) status = 'Comprobando…';
    else if (availability.data?.available) status = '¡Disponible!';
    else if (availability.data?.reason === 'taken') statusError = 'Ese nombre ya está cogido.';
    else if (availability.data?.reason === 'reserved') statusError = 'Ese nombre está reservado.';
  }

  return (
    <TextField
      label="Nombre de usuario"
      value={value}
      onChangeText={(text) => onChange(text.toLowerCase())}
      autoCapitalize="none"
      autoComplete="username"
      textContentType="username"
      maxLength={20}
      editable={editable}
      error={error ?? statusError}
      hint={status}
    />
  );
}
