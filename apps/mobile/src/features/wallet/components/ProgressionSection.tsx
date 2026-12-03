import { useRouter } from 'expo-router';
import { Wallet as WalletIcon } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { failedWithoutData } from '@/shared/api/queryState';
import { AppText, Button, ErrorState, Skeleton } from '@/shared/components';
import { sizes, space } from '@/shared/theme';

import { useAchievements, useRecords, useWallet } from '../api';
import { AchievementsGrid } from './AchievementsGrid';
import { LevelProgress } from './LevelProgress';
import { RecordsList } from './RecordsList';

/**
 * Bloque de progresión del Perfil: nivel/XP, acceso al monedero, logros y récords. Cada parte
 * carga y falla por su cuenta: el perfil no se bloquea si una falla.
 */
export function ProgressionSection() {
  const router = useRouter();
  const wallet = useWallet();
  const achievements = useAchievements();
  const records = useRecords();

  return (
    <View style={styles.wrap}>
      {wallet.isPending ? (
        <Skeleton width="100%" height={sizes.cardThumb} radius="lg" />
      ) : failedWithoutData(wallet) || !wallet.data ? (
        <ErrorState
          message="No hemos podido cargar tu nivel."
          onRetry={() => void wallet.refetch()}
        />
      ) : (
        <LevelProgress wallet={wallet.data} />
      )}
      <Button
        label="Ver monedero"
        variant="secondary"
        icon={WalletIcon}
        onPress={() => router.push('/wallet')}
        fullWidth
      />

      <AppText variant="h3" accessibilityRole="header">
        Logros
      </AppText>
      {achievements.isPending ? (
        <Skeleton width="100%" height={sizes.cardThumb} radius="lg" />
      ) : failedWithoutData(achievements) || !achievements.data ? (
        <ErrorState
          message="No hemos podido cargar tus logros."
          onRetry={() => void achievements.refetch()}
        />
      ) : (
        <AchievementsGrid achievements={achievements.data} />
      )}

      <AppText variant="h3" accessibilityRole="header">
        Récords
      </AppText>
      {records.isPending ? (
        <Skeleton width="100%" height={sizes.cardThumb} radius="lg" />
      ) : failedWithoutData(records) || !records.data ? (
        <ErrorState
          message="No hemos podido cargar tus récords."
          onRetry={() => void records.refetch()}
        />
      ) : (
        <RecordsList records={records.data} />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: space[3] },
});
