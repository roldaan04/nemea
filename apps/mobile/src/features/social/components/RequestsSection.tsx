import { Check, X } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { Button, SectionHeader } from '@/shared/components';
import { space } from '@/shared/theme';

import { useAcceptFriendRequest, useDropFriendRequest } from '../api';
import type { FriendRequests } from '../types';

import { UserRow } from './UserRow';

/**
 * Solicitudes recibidas (aceptar/rechazar, y ver el perfil de quien la envía) y enviadas
 * (cancelar). No pinta nada si no hay.
 */
export function RequestsSection({
  requests,
  onOpen,
}: {
  requests: FriendRequests;
  /** Abre el perfil de quien te ha pedido amistad (la API lo permite mientras esté pendiente). */
  onOpen: (userId: string) => void;
}) {
  const accept = useAcceptFriendRequest();
  const drop = useDropFriendRequest();
  if (requests.incoming.length === 0 && requests.outgoing.length === 0) return null;

  return (
    <View style={styles.section}>
      {requests.incoming.length > 0 ? (
        <>
          <SectionHeader title="Te quieren de rival" />
          {requests.incoming.map(({ user }) => (
            <UserRow
              key={user.user_id}
              user={user}
              onPress={() => onOpen(user.user_id)}
              actions={
                <View style={styles.actions}>
                  <Button
                    label="Rechazar"
                    icon={X}
                    variant="ghost"
                    onPress={() => drop.mutate(user.user_id)}
                    disabled={drop.isPending}
                  />
                  <Button
                    label="Aceptar"
                    icon={Check}
                    variant="secondary"
                    onPress={() => accept.mutate(user.user_id)}
                    loading={accept.isPending && accept.variables === user.user_id}
                  />
                </View>
              }
            />
          ))}
        </>
      ) : null}
      {requests.outgoing.length > 0 ? (
        <>
          <SectionHeader title="Esperando respuesta" />
          {requests.outgoing.map(({ user }) => (
            <UserRow
              key={user.user_id}
              user={user}
              actions={
                <Button
                  label="Cancelar"
                  variant="ghost"
                  onPress={() => drop.mutate(user.user_id)}
                  disabled={drop.isPending}
                />
              }
            />
          ))}
        </>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  section: { gap: space[2] },
  actions: { flexDirection: 'row', alignItems: 'center' },
});
