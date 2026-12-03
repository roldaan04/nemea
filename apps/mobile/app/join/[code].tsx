import { useLocalSearchParams } from 'expo-router';

import { JoinGroupScreen } from '@/features/social/screens/JoinGroupScreen';
import { LinkGate } from '@/navigation/LinkGate';

/** Enlace de grupo (`nemea://join/{código}`): accesible desde fuera; sin sesión, espera. */
export default function JoinGroupRoute() {
  const { code } = useLocalSearchParams<{ code: string }>();
  return (
    <LinkGate path={`/join/${code}`}>
      <JoinGroupScreen />
    </LinkGate>
  );
}
