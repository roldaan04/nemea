import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { AppText, Button, CodeField, EmptyState, Screen } from '@/shared/components';
import { useCountdown } from '@/shared/hooks/useCountdown';
import { space } from '@/shared/theme';
import { Mail } from 'lucide-react-native';

import { resendSignupCode, verifySignupCode } from '../authService';
import { authFailureMessage } from '../messages';
import { OTP_LENGTH, RESEND_COOLDOWN_SECONDS } from '../policy';

/**
 * Verificación del email con el código de 6 dígitos. Al acertar, Supabase abre la sesión y la
 * navegación lleva sola a «Crea tu perfil».
 */
export function VerifyEmailScreen() {
  const router = useRouter();
  const { email } = useLocalSearchParams<{ email?: string }>();
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);
  // Se llega justo después de enviar un código (registro o login sin confirmar).
  const countdown = useCountdown(RESEND_COOLDOWN_SECONDS, true);

  if (!email) {
    return (
      <Screen>
        <EmptyState
          icon={Mail}
          title="Falta tu email"
          message="Vuelve al registro o inicia sesión para recibir un código nuevo."
          action={{ label: 'Ir a iniciar sesión', onPress: () => router.replace('/sign-in') }}
        />
      </Screen>
    );
  }

  const verify = async (value: string) => {
    if (value.length !== OTP_LENGTH || verifying) return;
    setError(null);
    setVerifying(true);
    try {
      await verifySignupCode(email, value);
    } catch (failure) {
      setError(authFailureMessage(failure));
      setVerifying(false);
    }
  };

  const resendCode = async () => {
    setError(null);
    try {
      await resendSignupCode(email);
      countdown.start();
      setNotice('Te hemos enviado un código nuevo.');
    } catch (failure) {
      setError(authFailureMessage(failure));
    }
  };

  return (
    <Screen title="Verifica tu email" keyboardAware>
      <AppText color="textMuted">
        Si {email} es correcto, te hemos enviado un código de {OTP_LENGTH} dígitos. Revisa también
        la carpeta de spam.
      </AppText>
      <CodeField
        value={code}
        onChange={setCode}
        length={OTP_LENGTH}
        error={error ?? undefined}
        onComplete={verify}
      />
      {notice ? (
        <AppText variant="label" color="textMuted" accessibilityLiveRegion="polite">
          {notice}
        </AppText>
      ) : null}
      <Button
        label="Verificar"
        onPress={() => verify(code)}
        loading={verifying}
        disabled={code.length !== OTP_LENGTH}
        fullWidth
      />
      <View style={styles.actions}>
        <Button
          label={
            countdown.remaining > 0
              ? `Reenviar código en ${countdown.remaining} s`
              : 'Reenviar código'
          }
          variant="ghost"
          size="md"
          disabled={countdown.remaining > 0}
          onPress={resendCode}
        />
        <Button label="Cambiar email" variant="ghost" size="md" onPress={() => router.back()} />
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  actions: { flexDirection: 'row', justifyContent: 'space-between', gap: space[2] },
});
