import { Ban } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { failedWithoutData } from '@/shared/api/queryState';
import { Button, EmptyState, ErrorState, Screen, Skeleton } from '@/shared/components';
import { space } from '@/shared/theme';

import { useBlocks, useUnblockUser } from '../api';
import { UserRow } from '../components/UserRow';
import { useGoBack } from '../navigation';

/** Usuarios bloqueados. Desbloquear no restaura la amistad. */
export function BlockedUsersScreen() {
  const goBack = useGoBack();
  const blocks = useBlocks();
  const unblock = useUnblockUser();

  let content;
  if (blocks.isPending) {
    content = <Skeleton width="100%" height={space[12]} radius="lg" />;
  } else if (failedWithoutData(blocks) || !blocks.data) {
    content = (
      <ErrorState
        message="No hemos podido cargar la lista."
        onRetry={() => void blocks.refetch()}
      />
    );
  } else if (blocks.data.length === 0) {
    content = (
      <EmptyState
        icon={Ban}
        title="No has bloqueado a nadie"
        message="Si bloqueas a alguien, no podrá enviarte solicitudes ni avisos."
      />
    );
  } else {
    content = (
      <View style={styles.list}>
        {blocks.data.map(({ user }) => (
          <UserRow
            key={user.user_id}
            user={user}
            actions={
              <Button
                label="Desbloquear"
                variant="ghost"
                onPress={() => unblock.mutate(user.user_id)}
                loading={unblock.isPending && unblock.variables === user.user_id}
              />
            }
          />
        ))}
      </View>
    );
  }

  return (
    <Screen title="Bloqueados" onBack={goBack}>
      {content}
    </Screen>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[2] },
});
