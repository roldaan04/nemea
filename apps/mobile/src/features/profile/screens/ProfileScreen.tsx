import { useRouter } from 'expo-router';
import { Alert, StyleSheet, View } from 'react-native';

import { signOut } from '@/features/auth/authService';
import { ProgressionSection } from '@/features/wallet/components/ProgressionSection';
import { failedWithoutData } from '@/shared/api/queryState';
import { APP_NAME } from '@/shared/brand';
import { AppText, Avatar, Button, ErrorState, Screen, Skeleton } from '@/shared/components';
import { sizes, space, typography } from '@/shared/theme';

import { useDeleteAccount, useMe } from '../api';
import { MySeasonSection } from '../components/MySeasonSection';

/**
 * Perfil propio: identidad, edición, puntos del mes y de dónde salen (ADR 0011), progresión
 * (nivel, logros, récords y monedero), textos legales, cerrar sesión y eliminar cuenta.
 */
export function ProfileScreen() {
  const router = useRouter();
  const me = useMe();
  const deleteAccount = useDeleteAccount();

  const confirmDelete = () => {
    Alert.alert(
      'Eliminar cuenta',
      'Se borrarán tu perfil y tu acceso. Esta acción no se puede deshacer.',
      [
        { text: 'Cancelar', style: 'cancel' },
        {
          text: 'Continuar',
          style: 'destructive',
          onPress: () =>
            Alert.alert('¿Seguro?', 'Última confirmación: tu cuenta se eliminará para siempre.', [
              { text: 'No, mantenerla', style: 'cancel' },
              {
                text: 'Eliminar mi cuenta',
                style: 'destructive',
                onPress: () =>
                  deleteAccount.mutate(undefined, {
                    onSuccess: () => void signOut().catch(() => undefined),
                    onError: (error) => Alert.alert('No se pudo eliminar', error.message),
                  }),
              },
            ]),
        },
      ],
    );
  };

  if (me.isPending) {
    return (
      <Screen title="Perfil">
        <View accessible accessibilityRole="progressbar" accessibilityLabel="Cargando tu perfil">
          <Skeleton width={sizes.avatarLg} height={sizes.avatarLg} radius="full" />
          <Skeleton width="60%" height={typography.h2.lineHeight} style={styles.skeletonLine} />
        </View>
      </Screen>
    );
  }

  if (failedWithoutData(me) || !me.data) {
    return (
      <Screen title="Perfil">
        <ErrorState message={me.error?.message} onRetry={() => void me.refetch()} />
      </Screen>
    );
  }

  const profile = me.data;
  return (
    <Screen title="Perfil">
      <View style={styles.identity}>
        <Avatar name={profile.display_name} size="lg" />
        <View style={styles.names}>
          <AppText variant="h2" numberOfLines={1}>
            {profile.display_name}
          </AppText>
          <AppText color="textMuted">@{profile.username}</AppText>
          {profile.email ? (
            <AppText variant="caption" color="textMuted">
              {profile.email}
            </AppText>
          ) : null}
        </View>
      </View>

      <Button
        label="Editar perfil"
        variant="secondary"
        icon="edit"
        onPress={() => router.push('/profile/edit')}
        fullWidth
      />

      <MySeasonSection username={profile.username} />

      <ProgressionSection />

      <View style={styles.section}>
        <AppText variant="h3" accessibilityRole="header">
          Ayuda y ajustes
        </AppText>
        <Button
          label={`Cómo funciona ${APP_NAME}`}
          variant="ghost"
          size="md"
          icon="guide"
          onPress={() => router.push('/guide')}
          accessibilityHint="Liga, puntos, monedas, diamantes, XP y logros explicados"
        />
        <Button
          label="Avisos"
          variant="ghost"
          size="md"
          icon="notifications"
          onPress={() => router.push('/notification-settings')}
          accessibilityHint="Elige qué notificaciones recibes y tus horas de silencio"
        />
      </View>

      <View style={styles.section}>
        <AppText variant="h3" accessibilityRole="header">
          Legal
        </AppText>
        <Button
          label="Términos de uso"
          variant="ghost"
          size="md"
          icon="document"
          onPress={() => router.push('/legal/terms')}
        />
        <Button
          label="Política de privacidad"
          variant="ghost"
          size="md"
          icon="safety"
          onPress={() => router.push('/legal/privacy')}
        />
      </View>

      <View style={styles.section}>
        <Button
          label="Cerrar sesión"
          variant="secondary"
          icon="logOut"
          onPress={() => void signOut().catch(() => undefined)}
          fullWidth
        />
        <Button
          label="Eliminar cuenta"
          variant="destructive"
          size="md"
          loading={deleteAccount.isPending}
          onPress={confirmDelete}
          accessibilityHint="Borra tu perfil y tu acceso. No se puede deshacer."
        />
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  identity: { flexDirection: 'row', alignItems: 'center', gap: space[4] },
  names: { flex: 1, gap: space[1] },
  section: { gap: space[2] },
  skeletonLine: { marginTop: space[3] },
});
