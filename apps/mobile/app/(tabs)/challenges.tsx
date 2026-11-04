import { Target } from 'lucide-react-native';

import { EmptyState, Screen } from '@/shared/components';

// Placeholder de la Fase 0: el catálogo llega en la Fase 2.
export default function ChallengesScreen() {
  return (
    <Screen title="Retos">
      <EmptyState
        icon={Target}
        title="Los retos están en camino"
        message="Muy pronto podrás elegir tu reto, medirte y subir en el ranking."
      />
    </Screen>
  );
}
