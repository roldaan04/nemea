# Feature `home` · Inicio

**Responsabilidad:** pantalla de Inicio (`pantallas.md` §1). En la Fase 2: saludo con el nombre
visible, retos destacados y retos recomendados, todo con datos de la API.

| Archivo          | Papel                                                                                  |
| ---------------- | -------------------------------------------------------------------------------------- |
| `HomeScreen.tsx` | Contenedor: `useChallengeHighlights` + `useMe` y la navegación.                        |
| `HomeView.tsx`   | Vista presentacional con los estados carga · error · catálogo vacío · contenido.       |
| `types.ts`       | `HomeData` (nombre, destacados, recomendados) y `HomeState`.                           |
| `components/`    | Cabecera (avatar + saludo), carrusel de destacados, recomendados y esqueleto de carga. |

**Reglas que respeta**

- El móvil no decide nada de negocio: qué retos se destacan y recomiendan lo decide la API
  (`GET /challenges/highlights`), sin repetir retos entre ambas listas.
- **Nada de datos inventados:** nivel, saldos (`BalancePill`) y huecos de Liga (`LeagueSection`)
  no se muestran hasta que la API los tenga (Fases 3 y 5). Los componentes se conservan, con sus
  tests, en `features/league` y `features/wallet`.
- Un solo CTA primario visible: la flecha turquesa del reto destacado.

**Dependencias:** `features/challenges` (datos, hero y tarjeta), `features/profile` (`useMe`),
`shared`.

**Pendiente / deuda**

- Abrir un reto lleva al catálogo hasta que exista el detalle (Bloque 3 de la Fase 2).
- Estado «primera vez» («Haz tu primer reto») y Liga: vuelven con las participaciones (Fase 3).
