import { Users } from 'lucide-react-native';

import { EmptyState, Screen } from '@/shared/components';

// Placeholder de la Fase 0: amigos y grupos llegan en la Fase 7.
export default function FriendsScreen() {
  return (
    <Screen title="Amigos">
      <EmptyState
        icon={Users}
        title="Aquí estará tu gente"
        message="Pronto podrás invitar a tus amigos, crear grupos y ver quién va por delante."
      />
    </Screen>
  );
}
