import { useLocalSearchParams, useRouter } from 'expo-router';
import { UsersRound } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import {
  AppText,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Screen,
  Skeleton,
} from '@/shared/components';
import { colors, iconSize, space } from '@/shared/theme';
import { formatNumber } from '@/shared/util/format';

import { useGroupPreview, useJoinGroup } from '../api';
import { errorMessage } from '../messages';
import { useGoBack } from '../navigation';

/** Enlace o código de grupo: vista previa y «Unirme» (`nemea://join/{código}`). */
export function JoinGroupScreen() {
  const { code } = useLocalSearchParams<{ code: string }>();
  const router = useRouter();
  const goBack = useGoBack('/friends?tab=groups');
  const preview = useGroupPreview(code);
  const join = useJoinGroup();

  const openGroup = (id: string) => router.replace({ pathname: '/groups/[id]', params: { id } });

  if (preview.isPending) {
    return (
      <Screen onBack={goBack}>
        <View accessibilityLabel="Cargando invitación" style={styles.body}>
          <Skeleton width="100%" height={space[12] * 3} radius="lg" />
        </View>
      </Screen>
    );
  }
  if (isApiError(preview.error, 'invite_not_found')) {
    return (
      <Screen onBack={goBack}>
        <EmptyState
          icon={UsersRound}
          title="Código no válido"
          message="Puede que lo hayan cambiado. Pide el código nuevo a quien te invitó."
          action={{ label: 'Ver mis grupos', onPress: () => router.replace('/friends?tab=groups') }}
        />
      </Screen>
    );
  }
  if (failedWithoutData(preview) || !preview.data) {
    return (
      <Screen onBack={goBack}>
        <ErrorState
          message="No hemos podido cargar la invitación."
          onRetry={() => void preview.refetch()}
        />
      </Screen>
    );
  }

  const group = preview.data;
  const full = group.member_count >= group.max_members;
  return (
    <Screen title="Te han invitado" onBack={goBack}>
      <Card>
        <View style={styles.card}>
          <UsersRound size={iconSize.xl} color={colors.primary} />
          <AppText variant="h2" style={styles.centered}>
            {group.name}
          </AppText>
          <AppText color="textMuted" style={styles.centered}>
            Creado por @{group.owner.username} · {formatNumber(group.member_count)} de{' '}
            {formatNumber(group.max_members)} miembros
          </AppText>
        </View>
      </Card>
      <AppText color="textMuted">
        Entrarás en su ranking con tus puntos de Liga. Tus vídeos nunca se comparten.
      </AppText>
      {join.isError ? <AppText color="danger">{errorMessage(join.error)}</AppText> : null}
      {group.is_member ? (
        <Button label="Ver grupo" onPress={() => openGroup(group.group_id)} fullWidth />
      ) : (
        <Button
          label={full ? 'Grupo completo' : 'Unirme al grupo'}
          onPress={() => join.mutate(code, { onSuccess: (detail) => openGroup(detail.id) })}
          loading={join.isPending}
          disabled={full}
          fullWidth
        />
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  body: { gap: space[4] },
  card: { alignItems: 'center', gap: space[2] },
  centered: { textAlign: 'center' },
});
