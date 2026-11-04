import { ChartColumn } from 'lucide-react-native';

import { EmptyState, Screen } from '@/shared/components';

// Placeholder de la Fase 0: rankings y temporadas llegan en la Fase 5.
export default function RankingScreen() {
  return (
    <Screen title="Ranking">
      <EmptyState
        icon={ChartColumn}
        title="La temporada acaba de empezar"
        message="Tus 3 retos de Liga cuentan desde ya."
      />
    </Screen>
  );
}
