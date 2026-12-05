import { useEffect, useState } from 'react';

import { dismissFirstRun, isFirstRunDismissed } from './firstRun';

/**
 * ¿Mostrar la guía de primera entrada? Solo si quien juega aún no ha empezado nada (`hasPlayed`
 * falso: sin XP ni huecos de Liga usados) y no la ha cerrado en este dispositivo. Sin migración:
 * el estado de juego lo da la API y el «cerrado», el dispositivo.
 */
export function useFirstRunGuide(hasPlayed: boolean | null) {
  const [dismissed, setDismissed] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    void isFirstRunDismissed().then((value) => {
      if (active) setDismissed(value);
    });
    return () => {
      active = false;
    };
  }, []);

  const dismiss = () => {
    setDismissed(true);
    void dismissFirstRun();
  };

  return { visible: dismissed === false && hasPlayed === false, dismiss };
}
