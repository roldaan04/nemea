# Módulo `review` · Validación de intentos por vídeo

**Responsabilidad:** que el personal autorizado revise los intentos registrados con vídeo y los
valide o rechace. Solo los intentos validados cuentan para el mejor resultado (R9), y desde la
Fase 5 también para puntos, XP y diamantes. Diseño: ADR 0005.

| Archivo | Papel |
|---|---|
| `models.py` | `StaffMember` (`validator` o `admin`), con FK a `profiles` en cascada. |
| `service.py` | `require_staff`, `pending_queue` (FIFO, con enlace firmado de 10 min), `validate_attempt` y `reject_attempt`. |
| `router.py` | `GET /admin/attempts`, `POST /admin/attempts/{id}/validate` y `POST /admin/attempts/{id}/reject`. |
| `schemas.py`, `errors.py` | Contratos y errores (`staff_only`, `cannot_review_own_attempt`, `attempt_already_reviewed`…). |

Herramienta de terminal hasta que exista el panel de administración: `app.scripts.review`.

```bash
uv run python -m app.scripts.review grant <user_id> validator
uv run python -m app.scripts.review pending
uv run python -m app.scripts.review validate <attempt_id> --reviewer <user_id> [--value N]
uv run python -m app.scripts.review reject <attempt_id> --reviewer <user_id> --reason "..."
```

## Reglas
- **Permisos:** solo el personal revisa (403 `staff_only`), y nunca sus propios intentos (403
  `cannot_review_own_attempt`).
- **Decisión definitiva:** `pending` → `validated` | `rejected`. Repetir la misma decisión es
  idempotente; cambiarla da 409.
- **Validar:** con el valor declarado o con uno corregido (`value`). Ese valor (`validated_value`)
  es el que cuenta. El mejor resultado de la participación se recalcula en la misma transacción.
- **Rechazar:** exige un motivo de 3 a 300 caracteres, que ve el usuario.
- **Plazo:** una Liga se puede validar después de que termine su semana (provisional,
  decisiones-pendientes #12).
- **Orden de bloqueo:** se toma primero el cerrojo del **autor** del intento (`lock_user`), igual
  que en cualquier escritura sobre sus datos.
- **Privacidad:** la cola muestra solo el username del autor. El vídeo se ve con un enlace firmado
  de 10 minutos y el bucket es privado.
