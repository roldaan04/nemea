import { useLocalSearchParams, useRouter } from 'expo-router';
import { UserPlus } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { AppText, Button, Card, Screen } from '@/shared/components';
import { colors, iconSize, space } from '@/shared/theme';

import { useRedeemFriendInvite } from '../api';
import { formatCode } from '../links';
import { errorMessage } from '../messages';
import { useGoBack } from '../navigation';

/** Invitación personal de amistad (`nemea://invite/{código}`): se acepta con un toque. */
export function RedeemInviteScreen() {
  const { code } = useLocalSearchParams<{ code: string }>();
  const router = useRouter();
  const goBack = useGoBack();
  const redeem = useRedeemFriendInvite();
  const friend = redeem.data?.user;

  return (
    <Screen title="Invitación" onBack={goBack}>
      <Card>
        <View style={styles.card}>
          <UserPlus size={iconSize.xl} color={colors.primary} />
          {friend ? (
            <>
              <AppText variant="h2" style={styles.centered}>
                Ya sois amigos
              </AppText>
              <AppText color="textMuted" style={styles.centered}>
                @{friend.username} ya está en tu ranking de amigos. Que gane el mejor.
              </AppText>
            </>
          ) : (
            <>
              <AppText variant="h2" style={styles.centered}>
                Te han retado
              </AppText>
              <AppText color="textMuted" style={styles.centered}>
                Acepta la invitación {formatCode(code)} y compite en vuestro ranking de amigos.
              </AppText>
            </>
          )}
        </View>
      </Card>
      {redeem.isError ? <AppText color="danger">{errorMessage(redeem.error)}</AppText> : null}
      {friend ? (
        <Button
          label="Ver su perfil"
          onPress={() =>
            router.replace({ pathname: '/users/[id]', params: { id: friend.user_id } })
          }
          fullWidth
        />
      ) : (
        <Button
          label="Aceptar invitación"
          onPress={() => redeem.mutate(code)}
          loading={redeem.isPending}
          fullWidth
        />
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  card: { alignItems: 'center', gap: space[2] },
  centered: { textAlign: 'center' },
});
