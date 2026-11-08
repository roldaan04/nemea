# Feature `wallet` · Monedero

**Responsabilidad:** UI de saldos. En la Fase 0, solo `BalancePill` (monedas y diamantes en la
cabecera de Inicio).

**Reglas:** los saldos son proyecciones del ledger del backend (R10–R17, Fase 6); el móvil nunca
calcula ni concede saldo. Un color, un significado: `coins` solo para monedas, `diamonds` para
diamantes.

**Llega en la Fase 6:** pantalla de monedero (movimientos legibles, bonificación semanal de Liga);
`BalancePill` pasará a ser pulsable hacia ella.

**Estado (Fase 2):** Inicio no muestra `BalancePill`: los saldos no se inventan y llegarán de la
API en la Fase 6 (decisiones-pendientes #27).
