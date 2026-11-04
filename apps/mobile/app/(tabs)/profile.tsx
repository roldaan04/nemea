import { UserRound } from 'lucide-react-native';

import { EmptyState, Screen } from '@/shared/components';

// Placeholder de la Fase 0: el perfil llega en la Fase 1.
export default function ProfileScreen() {
  return (
    <Screen title="Perfil">
      <EmptyState
        icon={UserRound}
        title="Tu perfil, muy pronto"
        message="Aquí verás tu nivel, tus logros y tus récords personales."
      />
    </Screen>
  );
}
