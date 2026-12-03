import { useRouter } from 'expo-router';
import { Crown, LogIn, Plus, UsersRound } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { failedWithoutData } from '@/shared/api/queryState';
import {
  AppText,
  Button,
  EmptyState,
  ErrorState,
  SectionHeader,
  Skeleton,
  TextField,
} from '@/shared/components';
import { borderWidth, colors, iconSize, interaction, radius, space } from '@/shared/theme';
import { pluralize } from '@/shared/util/format';

import { useGroups } from '../api';
import type { GroupSummary } from '../types';

/** Segmento «Grupos»: tus grupos, crear y unirte con código (pantallas.md §7). */
export function GroupsSection() {
  const router = useRouter();
  const groups = useGroups();
  const [code, setCode] = useState('');
  const clean = code.replace(/[\s-]/g, '').toUpperCase();

  const canCreate = groups.data ? groups.data.owned_count < groups.data.max_owned : false;

  return (
    <View style={styles.section}>
      <View style={styles.join}>
        <TextField
          label="Unirte con un código"
          placeholder="ABCD-2345"
          value={code}
          onChangeText={setCode}
          autoCapitalize="characters"
          autoCorrect={false}
          maxLength={12}
        />
        <Button
          label="Ver grupo"
          icon={LogIn}
          variant="secondary"
          disabled={clean.length !== 8}
          onPress={() => router.push({ pathname: '/join/[code]', params: { code: clean } })}
          fullWidth
        />
      </View>
      <GroupList
        state={groups}
        onOpen={(id) => router.push({ pathname: '/groups/[id]', params: { id } })}
      />
      {groups.data ? (
        <View style={styles.create}>
          <Button
            label="Crear grupo"
            icon={Plus}
            onPress={() => router.push('/groups/new')}
            disabled={!canCreate}
            fullWidth
          />
          <AppText variant="caption" color="textMuted" style={styles.centered}>
            {canCreate
              ? `Puedes crear ${pluralize(groups.data.max_owned - groups.data.owned_count, 'grupo más', 'grupos más')}.`
              : `Ya has creado ${groups.data.max_owned} grupos, el máximo por ahora.`}
          </AppText>
        </View>
      ) : null}
    </View>
  );
}

function GroupList({
  state,
  onOpen,
}: {
  state: ReturnType<typeof useGroups>;
  onOpen: (id: string) => void;
}) {
  if (state.isPending) {
    return (
      <View accessibilityLabel="Cargando grupos" style={styles.list}>
        <Skeleton width="100%" height={space[12] + space[4]} radius="lg" />
      </View>
    );
  }
  if (failedWithoutData(state) || !state.data) {
    return (
      <ErrorState
        message="No hemos podido cargar tus grupos."
        onRetry={() => void state.refetch()}
      />
    );
  }
  if (state.data.items.length === 0) {
    return (
      <EmptyState
        icon={UsersRound}
        title="Tu grupo, tu liga"
        message="Crea un grupo con tu equipo o tu clase y compite en vuestro propio ranking."
      />
    );
  }
  return (
    <View style={styles.list}>
      <SectionHeader title="Tus grupos" />
      {state.data.items.map((group) => (
        <GroupCard key={group.id} group={group} onPress={() => onOpen(group.id)} />
      ))}
    </View>
  );
}

function GroupCard({ group, onPress }: { group: GroupSummary; onPress: () => void }) {
  const members = pluralize(group.member_count, 'miembro', 'miembros');
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${group.name}, ${members}${group.is_owner ? ', lo creaste tú' : ''}`}
      onPress={onPress}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
    >
      <UsersRound size={iconSize.lg} color={colors.primary} />
      <View style={styles.cardText}>
        <AppText variant="bodyStrong" numberOfLines={1}>
          {group.name}
        </AppText>
        <AppText variant="caption" color="textMuted">
          {members}
        </AppText>
      </View>
      {group.is_owner ? <Crown size={iconSize.md} color={colors.ranking} /> : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[5] },
  join: { gap: space[2] },
  list: { gap: space[2] },
  create: { gap: space[2] },
  centered: { textAlign: 'center' },
  card: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[3],
    padding: space[4],
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: borderWidth.hairline,
    borderColor: colors.border,
  },
  pressed: { opacity: interaction.pressedOpacity },
  cardText: { flex: 1 },
});
