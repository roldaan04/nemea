import { House } from 'lucide-react-native';

import { EmptyState, Screen } from '@/shared/components';

// Provisional hasta el bloque 4 (Inicio maquetada con datos mock).
export default function HomeScreen() {
  return (
    <Screen title="Inicio">
      <EmptyState icon={House} title="Tu inicio está en camino" message="En construcción." />
    </Screen>
  );
}
