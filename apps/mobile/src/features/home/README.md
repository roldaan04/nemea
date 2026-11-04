# Feature `home` · Inicio

**Responsabilidad:** pantalla de Inicio (`pantallas.md` §1): saludo, nivel y saldos, retos destacados,
huecos de Liga de la semana y retos recomendados.

| Archivo          | Papel                                                                                 |
| ---------------- | ------------------------------------------------------------------------------------- |
| `HomeScreen.tsx` | Contenedor: conecta `useHomeData` y la navegación.                                    |
| `HomeView.tsx`   | Vista presentacional con los estados carga · error · primera vez · contenido.         |
| `useHomeData.ts` | Carga de datos con forma `{ state, retry }` (la misma que tendrá con TanStack Query). |
| `types.ts`       | `HomeSummary` (forma prevista del contrato de API) y `HomeState`.                     |
| `mocks.ts`       | Datos de demostración de la Fase 0 (se eliminan al conectar la API).                  |
| `components/`    | Cabecera, carrusel de destacados, sección de Liga, recomendados y esqueleto.          |

**Reglas que respeta**

- El móvil no decide nada de negocio: nº de huecos de Liga (R2), saldos, nivel e instante de
  reinicio semanal (R4) llegan en `HomeSummary`. El contador «x/y» sale de `league.slots`.
- Un solo CTA primario visible: en «primera vez» el hero oculta su flecha y manda «Haz tu primer reto».

**Dependencias:** `features/challenges` (hero y tarjeta), `features/league` (hueco), `features/wallet`
(saldo), `shared`.

**Pendiente / deuda**

- Estado _sin conexión_: requiere `@react-native-community/netinfo` (cuando haya datos reales).
- Abrir un reto lleva al catálogo hasta que exista el detalle (Fase 2).
- El día de reinicio se formatea en la zona del dispositivo (decisiones-pendientes #1).
- Chip Liga/Libre en listados: semántica pendiente (decisiones-pendientes #22).
