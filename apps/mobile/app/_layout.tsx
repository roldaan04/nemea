import { ThemeProvider } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';

import { AppRoot } from '@/navigation/AppRoot';
import { ConfigErrorScreen } from '@/navigation/ConfigErrorScreen';
import { envResult } from '@/shared/config/env';
import { navigationTheme } from '@/shared/theme/navigationTheme';
import { useBrandFonts } from '@/shared/theme/useBrandFonts';

// Mantiene el splash nativo (isotipo sobre `bg`) hasta que las fuentes estén listas.
SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const fontsReady = useBrandFonts();

  useEffect(() => {
    if (fontsReady) {
      SplashScreen.hide();
    }
  }, [fontsReady]);

  if (!fontsReady) {
    return null;
  }

  return (
    <ThemeProvider value={navigationTheme}>
      <StatusBar style="light" />
      {envResult.ok ? <AppRoot /> : <ConfigErrorScreen errors={envResult.errors} />}
    </ThemeProvider>
  );
}
