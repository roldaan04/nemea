# Módulos de dominio

Un paquete por dominio (`users`, `challenges`, `league`, `attempts`, `scoring`, `wallets`,
`seasons`, `social`…), creados solo cuando la fase los necesita.

```
modules/<dominio>/
  router.py      HTTP: validación de entrada (Pydantic), códigos de respuesta. Sin lógica.
  service.py     Reglas de negocio y transacciones. No conoce HTTP.
  models.py      Modelos SQLAlchemy (heredan de app.core.database.Base).
  schemas.py     Contratos Pydantic de entrada/salida.
  errors.py      Errores de dominio (subclases de AppError).
  README.md      Responsabilidad, entidades, reglas (Rn) que aplica, dependencias.
```

- Un módulo no importa internals de otro: usa su `service` público.
- Operaciones económicas/competitivas: transacción + `SELECT … FOR UPDATE` o constraint +
  idempotency key + asiento en ledger (CLAUDE.md, regla 4).
- `health/` es infraestructura, no dominio: solo tiene router.
