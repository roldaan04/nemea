import { useLocalSearchParams } from 'expo-router';

import { RedeemInviteScreen } from '@/features/social/screens/RedeemInviteScreen';
import { LinkGate } from '@/navigation/LinkGate';

/** Invitación de amistad (`nemea://invite/{código}`): accesible desde fuera; sin sesión, espera. */
export default function RedeemInviteRoute() {
  const { code } = useLocalSearchParams<{ code: string }>();
  return (
    <LinkGate path={`/invite/${code}`}>
      <RedeemInviteScreen />
    </LinkGate>
  );
}
