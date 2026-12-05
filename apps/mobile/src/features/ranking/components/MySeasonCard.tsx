import { Pressable, StyleSheet, View } from 'react-native';

import { AppText, Button, Card } from '@/shared/components';
import { borderWidth, colors, radius, space } from '@/shared/theme';
import { formatNumber, pluralize } from '@/shared/util/format';

import { ordinal, pointsLabel } from '../format';
import type { RankingEntry } from '../types';

export type LeagueSlots = { used: number; total: number };

export type MySeasonCardProps = {
  me: RankingEntry | null;
  /** Quien va justo por delante (lo calcula la API). */
  ahead: RankingEntry | null;
  totalPlayers: number;
  /** Huecos de Liga de la semana (R2, de la API); nulo mientras cargan. */
  slots: LeagueSlots | null;
  onPlayLeague: () => void;
  onOpenPlayer: (username: string) => void;
};

/**
 * «Tu temporada» bajo el podio (ADR 0011): tu puesto y puntos, cuánto te falta para el de
 * delante y tus retos de Liga de la semana, con acceso directo a jugar uno.
 */
export function MySeasonCard({
  me,
  ahead,
  totalPlayers,
  slots,
  onPlayLeague,
  onOpenPlayer,
}: MySeasonCardProps) {
  const left = slots ? Math.max(slots.total - slots.used, 0) : 0;
  return (
    <Card style={styles.card}>
      <AppText variant="label" color="textMuted">
        Tu temporada
      </AppText>
      {me ? (
        <View
          style={styles.standing}
          accessible
          accessibilityLabel={`Vas ${formatNumber(me.rank)}.º de ${pluralize(totalPlayers, 'jugador', 'jugadores')}, con ${pluralize(me.points, 'punto', 'puntos')}`}
        >
          <View style={styles.rank}>
            <AppText variant="h1" tabular>
              {ordinal(me.rank)}
            </AppText>
            <AppText color="textMuted" tabular>
              de {formatNumber(totalPlayers)}
            </AppText>
          </View>
          <AppText variant="h2" color="ranking" tabular>
            {pointsLabel(me.points)}
          </AppText>
        </View>
      ) : (
        <AppText color="textMuted">
          Aún no puntúas este mes. Tu primer reto de Liga validado te mete en la tabla.
        </AppText>
      )}
      {me && ahead ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`Te faltan ${pluralize(ahead.points - me.points, 'punto', 'puntos')} para alcanzar a ${ahead.display_name}, ${formatNumber(ahead.rank)}.º`}
          accessibilityHint="Abre su perfil"
          onPress={() => onOpenPlayer(ahead.username)}
          hitSlop={space[2]}
          testID="gap-to-ahead"
        >
          <AppText color="text">
            Te faltan{' '}
            <AppText variant="bodyStrong" color="ranking" tabular>
              {pointsLabel(ahead.points - me.points)}
            </AppText>{' '}
            para alcanzar a{' '}
            <AppText variant="bodyStrong" color="primary">
              {ahead.display_name}
            </AppText>{' '}
            ({ordinal(ahead.rank)}).
          </AppText>
        </Pressable>
      ) : null}
      {me && !ahead ? <AppText color="text">Vas primero. Que no te alcancen.</AppText> : null}
      {slots ? (
        <View style={styles.slots}>
          <View
            style={styles.slotsRow}
            accessible
            accessibilityLabel={`Retos de Liga esta semana: ${formatNumber(slots.used)} de ${formatNumber(slots.total)} usados`}
          >
            <AppText variant="label" color="textMuted">
              Retos de Liga esta semana
            </AppText>
            <View style={styles.dots}>
              {Array.from({ length: slots.total }, (_, index) => (
                <View
                  key={index}
                  style={[styles.dot, index < slots.used ? styles.dotUsed : styles.dotFree]}
                />
              ))}
            </View>
            <AppText variant="label" tabular>
              {formatNumber(slots.used)}/{formatNumber(slots.total)}
            </AppText>
          </View>
          {left > 0 ? (
            <Button
              label="Jugar reto de Liga"
              icon="challenges"
              variant="secondary"
              size="md"
              onPress={onPlayLeague}
              accessibilityHint={`Te ${left === 1 ? 'queda' : 'quedan'} ${pluralize(left, 'reto', 'retos')} de Liga esta semana`}
            />
          ) : (
            <AppText variant="label" color="textMuted">
              Has jugado todos tus retos de Liga. El lunes tienes más.
            </AppText>
          )}
        </View>
      ) : null}
    </Card>
  );
}

const styles = StyleSheet.create({
  card: { gap: space[3] },
  standing: { flexDirection: 'row', alignItems: 'baseline', justifyContent: 'space-between' },
  rank: { flexDirection: 'row', alignItems: 'baseline', gap: space[2] },
  slots: { gap: space[3] },
  slotsRow: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  dots: { flex: 1, flexDirection: 'row', gap: space[1] },
  dot: { flex: 1, height: space[2], borderRadius: radius.full },
  dotUsed: { backgroundColor: colors.primary },
  dotFree: { borderWidth: borderWidth.hairline, borderColor: colors.border },
});
