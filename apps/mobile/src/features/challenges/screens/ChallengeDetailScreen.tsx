import { useLocalSearchParams, useRouter } from 'expo-router';
import { SearchX } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { StartChallengeFooter } from '@/features/participations/components/StartChallengeFooter';
import { isApiError } from '@/shared/api/errors';
import { failedWithoutData } from '@/shared/api/queryState';
import { isUuid } from '@/shared/util/uuid';
import { EmptyState, ErrorState, Skeleton } from '@/shared/components';
import { colors, screenPadding, sizes, space, typography } from '@/shared/theme';

import { CHALLENGE_NOT_FOUND, useChallenge } from '../api';
import { ChallengeDetailView } from './ChallengeDetailView';

/** Contenedor del detalle (`/challenges/[id]`): carga el reto y resuelve sus estados. */
export function ChallengeDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  // Un enlace con un id mal formado no existe: no se pide a la API (respondería 422 y el
  // reintento nunca funcionaría; auditoría M6).
  const validId = isUuid(id);
  const challenge = useChallenge(id, { enabled: validId });
  const goBack = () => (router.canGoBack() ? router.back() : router.replace('/challenges'));

  if (validId && challenge.isPending) return <DetailSkeleton />;

  if (!validId || failedWithoutData(challenge) || !challenge.data) {
    return (
      <SafeAreaView edges={['top']} style={styles.state}>
        {!validId || isApiError(challenge.error, CHALLENGE_NOT_FOUND) ? (
          <EmptyState
            icon={SearchX}
            title="Este reto no existe o ya no está disponible"
            message="Puede que lo hayan retirado del catálogo. Elige otro y sigue midiéndote."
            action={{ label: 'Ver retos', onPress: () => router.replace('/challenges') }}
          />
        ) : (
          <ErrorState
            message="No hemos podido cargar el reto. Comprueba tu conexión y vuelve a intentarlo."
            onRetry={() => void challenge.refetch()}
          />
        )}
      </SafeAreaView>
    );
  }

  return (
    <ChallengeDetailView
      challenge={challenge.data}
      onBack={goBack}
      footer={<StartChallengeFooter challenge={challenge.data} />}
    />
  );
}

function DetailSkeleton() {
  return (
    <View
      style={styles.state}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel="Cargando el reto"
    >
      <Skeleton width="100%" height={sizes.detailHeroHeight} radius="sm" />
      <View style={styles.lines}>
        <Skeleton width="25%" height={sizes.chipHeight} radius="full" />
        <Skeleton width="70%" height={typography.h1.lineHeight} />
        <Skeleton width="100%" height={typography.body.lineHeight * 2} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  state: { flex: 1, backgroundColor: colors.bg },
  lines: { gap: space[3], padding: screenPadding },
});
