import { useRouter } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { failedWithoutData } from '@/shared/api/queryState';
import { AppText, Card, ErrorState, Screen, SectionHeader, Skeleton } from '@/shared/components';
import { space } from '@/shared/theme';

import { useNotificationPreferences, useUpdateNotificationPreferences } from '../api';
import { PreferenceRow } from '../components/PreferenceRow';
import { CATEGORY_OPTIONS, QUIET_HOURS_OPTION, type PreferenceOption } from '../preferences';
import type { NotificationPreferences } from '../types';

/**
 * «Avisos» (Perfil › Ayuda y ajustes): qué llega por push y horas de silencio (decisión #31).
 * Solo afecta al push; en Amigos › Actividad se ven todos los avisos siempre.
 */
export function NotificationSettingsScreen() {
  const router = useRouter();
  const goBack = () => (router.canGoBack() ? router.back() : router.replace('/profile'));
  const preferences = useNotificationPreferences();
  const update = useUpdateNotificationPreferences();

  let content;
  if (preferences.isPending) {
    content = (
      <View style={styles.sections} accessibilityLabel="Cargando tus avisos">
        <Skeleton width="100%" height={space[12]} radius="lg" />
        <Skeleton width="100%" height={space[12]} radius="lg" />
      </View>
    );
  } else if (failedWithoutData(preferences) || !preferences.data) {
    content = (
      <ErrorState
        message="No hemos podido cargar tus avisos."
        onRetry={() => void preferences.refetch()}
      />
    );
  } else {
    const current = preferences.data;
    const change = (key: keyof NotificationPreferences, value: boolean) =>
      update.mutate({ ...current, [key]: value });
    content = (
      <View style={styles.sections}>
        <AppText color="textMuted">
          Elige qué te llega como notificación. En Amigos › Actividad los verás todos igualmente.
        </AppText>
        {update.isError ? (
          <AppText variant="label" color="danger" accessibilityLiveRegion="polite">
            No hemos podido guardar el cambio. Inténtalo de nuevo.
          </AppText>
        ) : null}
        <OptionsCard
          title="Qué te avisamos"
          options={CATEGORY_OPTIONS}
          values={current}
          onChange={change}
        />
        <OptionsCard
          title="Cuándo"
          options={[QUIET_HOURS_OPTION]}
          values={current}
          onChange={change}
        />
      </View>
    );
  }

  return (
    <Screen title="Avisos" onBack={goBack}>
      {content}
    </Screen>
  );
}

function OptionsCard({
  title,
  options,
  values,
  onChange,
}: {
  title: string;
  options: readonly PreferenceOption[];
  values: NotificationPreferences;
  onChange: (key: keyof NotificationPreferences, value: boolean) => void;
}) {
  return (
    <View style={styles.section}>
      <SectionHeader title={title} />
      <Card>
        {options.map((option) => (
          <PreferenceRow
            key={option.key}
            option={option}
            value={values[option.key]}
            onChange={(value) => onChange(option.key, value)}
          />
        ))}
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  sections: { gap: space[5] },
  section: { gap: space[2] },
});
