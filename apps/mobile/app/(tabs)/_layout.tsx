import { Tabs } from 'expo-router/js-tabs';

import { useUnreadActivity } from '@/features/notifications/api';
import { AppIcon, TabBar } from '@/shared/components';

/** Orden y contenido de la navegación principal (pantallas.md). */
const TABS = [
  { name: 'index', title: 'Inicio', icon: 'home' },
  { name: 'challenges', title: 'Retos', icon: 'challenges' },
  { name: 'ranking', title: 'Ranking', icon: 'ranking' },
  { name: 'friends', title: 'Amigos', icon: 'friends' },
  { name: 'profile', title: 'Perfil', icon: 'profile' },
] as const;

export default function TabsLayout() {
  // Avisos sin leer en la pestaña Amigos (Fase 7).
  const unread = useUnreadActivity().data ?? 0;
  return (
    <Tabs screenOptions={{ headerShown: false }} tabBar={(props) => <TabBar {...props} />}>
      {TABS.map(({ name, title, icon }) => (
        <Tabs.Screen
          key={name}
          name={name}
          options={{
            title,
            // Pestaña activa rellena y en turquesa; inactivas en trazo (ADR 0010).
            tabBarIcon: ({ focused }) => (
              <AppIcon
                name={icon}
                size="lg"
                color={focused ? 'primary' : 'textMuted'}
                variant={focused ? 'status' : 'functional'}
              />
            ),
            tabBarBadge: name === 'friends' && unread > 0 ? unread : undefined,
          }}
        />
      ))}
    </Tabs>
  );
}
