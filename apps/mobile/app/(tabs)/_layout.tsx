import { Tabs } from 'expo-router/js-tabs';
import { ChartColumn, House, Target, UserRound, Users } from 'lucide-react-native';

import { useUnreadActivity } from '@/features/notifications/api';
import { TabBar } from '@/shared/components';

/** Orden y contenido de la navegación principal (pantallas.md). */
const TABS = [
  { name: 'index', title: 'Inicio', icon: House },
  { name: 'challenges', title: 'Retos', icon: Target },
  { name: 'ranking', title: 'Ranking', icon: ChartColumn },
  { name: 'friends', title: 'Amigos', icon: Users },
  { name: 'profile', title: 'Perfil', icon: UserRound },
] as const;

export default function TabsLayout() {
  // Avisos sin leer en la pestaña Amigos (Fase 7).
  const unread = useUnreadActivity().data ?? 0;
  return (
    <Tabs screenOptions={{ headerShown: false }} tabBar={(props) => <TabBar {...props} />}>
      {TABS.map(({ name, title, icon: Icon }) => (
        <Tabs.Screen
          key={name}
          name={name}
          options={{
            title,
            tabBarIcon: ({ color, size }) => <Icon color={color} size={size} />,
            tabBarBadge: name === 'friends' && unread > 0 ? unread : undefined,
          }}
        />
      ))}
    </Tabs>
  );
}
