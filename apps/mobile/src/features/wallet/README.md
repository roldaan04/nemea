# Feature `wallet` · Monedero y progresión

**Responsabilidad:** mostrar saldos, nivel, logros, récords y celebraciones que calcula el backend
(Fase 6, ADR 0007). El móvil nunca calcula ni concede saldo (CLAUDE.md, 3).

| Archivo                                               | Papel                                                                                                                                                                                                  |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `api.ts`                                              | `useWallet`, `useMovements` (paginado), `useAchievements`, `useRecords`, `useCelebrations`, `useMarkCelebrationSeen`, `invalidateWallet`.                                                              |
| `format.ts`                                           | Textos de movimientos (motivo, cantidad con signo y unidad) y de celebraciones (lee el `payload` campo a campo; uno incompleto o un tipo nuevo dan un mensaje genérico).                               |
| `screens/WalletScreen.tsx`                            | Ruta `/wallet`: saldos, nivel, bonus de Liga de la semana y movimientos.                                                                                                                               |
| `components/BalancePill.tsx`                          | Monedas y diamantes en la cabecera de Inicio (pulsable → monedero).                                                                                                                                    |
| `components/LevelProgress.tsx`                        | Nivel y barra de XP (color `xp`).                                                                                                                                                                      |
| `components/ProgressionSection.tsx`                   | Bloque del Perfil: nivel, «Ver monedero», logros y récords; cada parte con sus estados.                                                                                                                |
| `components/AchievementsGrid.tsx` / `RecordsList.tsx` | Logros (bloqueados con candado, no solo color) y récords.                                                                                                                                              |
| `components/CelebrationHost.tsx`                      | Modal global (montado en `AppRoot`) con las celebraciones pendientes, de una en una. Única animación especial + háptica `success`; con «reducir movimiento», solo fundido. Al cerrarla se marca vista. |

**Reglas:** un color, un significado (`coins` monedas y bonus, `diamonds`, `xp`, `ranking` para
la Liga). Entrar en un reto o cualquier cambio de participación invalida el monedero
(`applyParticipation`). Las celebraciones se reconsultan al volver a la app (TanStack + AppState).
