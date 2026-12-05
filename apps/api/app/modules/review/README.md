# Módulo `review` · Validación de intentos por vídeo

**Responsabilidad:** que el personal autorizado revise los intentos registrados con vídeo y los
valide o rechace. Solo los intentos validados cuentan para el mejor resultado (R9), y desde la
Fase 5 también para puntos, XP y diamantes. Diseño: ADR 0005; seguridad del panel: ADR 0012.

| Archivo | Papel |
|---|---|
| `models.py` | `StaffMember` (`validator` o `admin`) y `AdminAuditEntry` (tabla `admin_audit_log`, inmutable). |
| `service.py` | `require_staff`, `staff_profile`, `pending_queue` (FIFO, filtros, sin intentos propios, enlace firmado de 10 min), `review_history`, `validate_attempt` y `reject_attempt`. |
| `audit.py` | `record()`: asiento de auditoría en la misma transacción que la acción. |
| `router.py` | `GET /admin/me`, `GET /admin/attempts?mode=&challenge_id=`, `GET /admin/reviews`, `POST /admin/attempts/{id}/validate` y `POST /admin/attempts/{id}/reject`. |
| `schemas.py`, `errors.py` | Contratos y errores (`staff_only`, `mfa_required`, `cannot_review_own_attempt`, `attempt_already_reviewed`…). |

Interfaz principal: el panel web `apps/admin`. La herramienta de terminal `app.scripts.review` se
mantiene (dar y quitar roles solo se hace desde aquí, con acceso al servidor).

```bash
uv run python -m app.scripts.review grant <user_id> validator
uv run python -m app.scripts.review pending
uv run python -m app.scripts.review validate <attempt_id> --reviewer <user_id> [--value N]
uv run python -m app.scripts.review reject <attempt_id> --reviewer <user_id> --reason "..."
```

## Seguridad de `/admin/*` (ADR 0012)
Capas, en este orden: token válido → límite de peticiones (240/min por usuario; 60/min en
decisiones) → rol de staff (403 `staff_only`) → segundo factor (`aal2`, 403 `mfa_required`). El rol
se comprueba antes que el 2FA para que alguien ajeno solo vea `staff_only`. Todas las respuestas
llevan `Cache-Control: no-store`.

**Auditoría:** `admin_audit_log` registra `attempt_validated`, `attempt_rejected`, `queue_viewed`
(qué intentos con vídeo firmado se mostraron), `staff_granted` y `staff_revoked`. Solo guarda ids y
cifras, nunca texto personal. Un trigger impide modificar o borrar filas; lo único permitido es
anonimizar (`actor_id`/`target_user_id` a NULL) cuando se borra una cuenta.

## Reglas
- **Permisos:** solo el personal revisa (403 `staff_only`), y nunca sus propios intentos (403
  `cannot_review_own_attempt`; además, la cola ya no los muestra).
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
