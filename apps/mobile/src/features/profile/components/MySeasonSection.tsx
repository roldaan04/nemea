import { useRouter } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { ScoreBreakdown } from '@/features/ranking/components/ScoreBreakdown';
import { SeasonHistoryList } from '@/features/ranking/components/SeasonHistoryList';
import { ordinal, pointsLabel, streakLabel } from '@/features/ranking/format';
import { usePlayerProfile } from '@/features/social/api';
import { failedWithoutData } from '@/shared/api/queryState';
import { Button, ErrorState, SectionHeader, Skeleton, StatBadge } from '@/shared/components';
import { space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

/**
 * «Tus puntos del mes» en Perfil (ADR 0011): total, puesto, racha de semanas de Liga, de dónde
 * sale cada punto (reto, marca validada, puesto en el reto) y tus temporadas cerradas. Acceso
 * directo a «Mis retos».
 */
export function MySeasonSection({ username }: { username: string }) {
  const router = useRouter();
  const profile = usePlayerProfile({ username });

  let body;
  if (failedWithoutData(profile)) {
    body = (
      <ErrorState
        message="No hemos podido cargar tus puntos."
        onRetry={() => void profile.refetch()}
      />
    );
  } else if (!profile.data) {
    body = (
      <View accessibilityLabel="Cargando tus puntos" style={styles.section}>
        <Skeleton width="100%" height={space[12] + space[4]} radius="lg" />
      </View>
    );
  } else {
    const data = profile.data;
    body = (
      <>
        <View style={styles.badges}>
          <StatBadge
            icon="trophy"
            tint="ranking"
            value={pointsLabel(data.season_points)}
            accessibilityLabel={`${pluralize(data.season_points, 'punto', 'puntos')} este mes`}
          />
          {data.season_rank ? (
            <StatBadge
              icon="ranking"
              tint="ranking"
              value={`${ordinal(data.season_rank)} del mes`}
              accessibilityLabel={`Puesto ${formatNumber(data.season_rank)} del mes`}
            />
          ) : null}
          <StatBadge
            icon="streak"
            tint="ranking"
            value={streakLabel(data.streak.current_weeks)}
            label="de Liga seguidas"
            accessibilityLabel={`Racha: ${streakLabel(data.streak.current_weeks)} de Liga seguidas. Mejor racha: ${streakLabel(data.streak.best_weeks)}`}
          />
        </View>
        <ScoreBreakdown
          items={data.season_scores}
          currentWeek={data.league_week_start}
          emptyText="Este mes aún no has puntuado. Tus retos de Liga validados aparecerán aquí."
          onOpenChallenge={(id) => router.push({ pathname: '/challenges/[id]', params: { id } })}
        />
        <SectionHeader title="Tus temporadas" />
        <SeasonHistoryList
          items={data.season_history}
          emptyText="Cuando cierre tu primera temporada, verás aquí tu puesto final."
        />
      </>
    );
  }

  return (
    <View style={styles.section}>
      <SectionHeader title="Tus puntos del mes" />
      {body}
      <Button
        label="Ver mis retos"
        variant="ghost"
        size="md"
        icon="challenges"
        onPress={() => router.navigate('/challenges?tab=mine')}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[3] },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: space[2] },
});
