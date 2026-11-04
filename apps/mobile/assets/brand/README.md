# Assets de marca (subconjunto de la app)

Copias en kebab-case de los archivos del pack maestro `docs/brand/logos/` (v1.0) que la app usa
de verdad. Si se reexporta el pack, vuelve a copiar estos archivos; `logoPaths.test.ts` avisa si los
SVG dejan de coincidir con los componentes.

| Archivo                             | Origen en `docs/brand/logos/`                          | Uso                                        |
| ----------------------------------- | ------------------------------------------------------ | ------------------------------------------ |
| `icon/app-icon-1024.png`            | `06_icono-app/ios/AppIcon-1024.png`                    | `icon` (iOS; sin alfa ni esquinas)         |
| `icon/adaptive-foreground-1024.png` | `06_icono-app/android/adaptive-foreground-1024.png`    | Adaptive icon Android (fondo = token `bg`) |
| `icon/adaptive-monochrome-1024.png` | `06_icono-app/android/adaptive-monochrome-1024.png`    | Icono temático Android 13+                 |
| `icon/favicon-48.png`               | `06_icono-app/web/favicon-48.png`                      | Favicon web                                |
| `splash/splash-icon-1024.png`       | `07_splash/splash-icon-1024.png`                       | Splash nativo (isotipo sobre `bg`)         |
| `svg/isotipo-sobre-oscuro.svg`      | `01_isotipo/svg/nemea-isotipo_sobre-oscuro.svg`        | Fuente del componente `Isotipo`            |
| `svg/lambda-sobre-oscuro.svg`       | `01_isotipo/svg/nemea-isotipo-simple_sobre-oscuro.svg` | Fuente del componente `Lambda`             |
| `svg/wordmark-sobre-oscuro.svg`     | `04_wordmark/svg/nemea-wordmark_sobre-oscuro.svg`      | Fuente del componente `Wordmark`           |

Los SVG no se importan en tiempo de ejecución: sus trazados están en
`src/shared/components/logo/logoPaths.ts` y los colores salen de los tokens.
