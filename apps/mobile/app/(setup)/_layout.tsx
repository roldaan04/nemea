import { Stack } from 'expo-router';

export const unstable_settings = { initialRouteName: 'create-profile' };

export default function SetupLayout() {
  return <Stack screenOptions={{ headerShown: false }} />;
}
