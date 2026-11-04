# NEMEA — kit de arranque para Claude Code

> Hazlo. Mídelo. Supéralo.

## Qué contiene
```
CLAUDE.md                          ← instrucciones permanentes del proyecto
.claude/
  settings.json                    ← permisos (comandos permitidos, .env bloqueado)
  skills/
    nemea-design/                  ← sistema de diseño Deep Teal
      SKILL.md
      assets/tokens.ts             ← tokens listos para copiar al tema
      assets/lambda.svg            ← Λ provisional
      references/componentes.md
      references/pantallas.md
    nemea-producto/SKILL.md        ← reglas de negocio e invariantes testeables
    architecture/SKILL.md          ← arquitectura y convenciones
docs/
  producto.md · marca.md · roadmap.md · decisiones-pendientes.md
  referencias/moodboard-pantallas.png · logos-vista-general.png
.env.example · .gitignore
```

## Requisitos en tu máquina
- Node.js LTS (20+) y npm
- Python 3.12 + [uv](https://docs.astral.sh/uv/)
- Docker Desktop (PostgreSQL local)
- Git + cuenta de GitHub
- App **Expo Go** en el móvil (o Android Studio / Xcode)
- Claude Code instalado

## Arranque
```bash
# 1. Descomprime y entra
unzip nemea-kit.zip && cd nemea
git init && git add . && git commit -m "chore: kit inicial NEMEA"

# 2. Abre Claude Code en la carpeta
claude
```

## Primer prompt para pegar en Claude Code
```
Lee CLAUDE.md, docs/roadmap.md y las skills nemea-design, nemea-producto y architecture.
Mira las imágenes de docs/referencias.

Vamos con la Fase 0. Antes de tocar nada:
1. Resúmeme en 10 líneas qué has entendido del producto y de la marca.
2. Propón el plan de la Fase 0: comandos de scaffolding (create-expo-app con plantilla TS y
   Expo Router; FastAPI con uv), árbol de carpetas resultante, dependencias exactas,
   componentes base y tests.
3. Dime qué decisiones pendientes te afectan en esta fase.

Espera mi OK antes de ejecutar.
```

## Prompts útiles para siguientes fases
- «Fase 0, paso 2: construye la pantalla de Inicio con datos mock siguiendo `references/pantallas.md` y el moodboard. Pasa la checklist de nemea-design al terminar.»
- «Fase 3: implementa las reglas R1–R9 de nemea-producto con modelos, migración Alembic, endpoints y tests en `tests/rules/`. Primero el plan.»
- «Revisa este PR contra la tabla Permitido/Prohibido de nemea-producto.»

## Pendiente de tu lado
- Exportar los SVG definitivos del logo (Claude Design) a `apps/mobile/assets/brand/` cuando exista la app.
- Cerrar la viabilidad legal del nombre antes de crear cuentas de tienda o assets públicos.
- Crear el proyecto Supabase de desarrollo cuando lleguéis a la Fase 1.
