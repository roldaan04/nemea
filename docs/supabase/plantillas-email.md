# Plantillas de correo de Supabase Auth

Dónde: panel de Supabase → **Authentication → Emails → Templates**. Copia el asunto y el HTML de
cada plantilla. La vía principal es el **código de 6 dígitos** (`{{ .Token }}`) que se escribe en la
app. El enlace es un respaldo que abre la app (`nemea://auth/callback` en builds; `exp://…` en
Expo Go, solo si el correo se abre en el mismo móvil y el cliente de correo permite pulsarlo).

Requisitos del panel:

- Providers → Email: **Email OTP length = 6** y caducidad de 1 h.
- **SMTP propio** antes de probar con correos reales. Sin él, Supabase solo envía a los miembros
  del equipo y con un límite muy bajo por hora.
- Redirect URLs: `nemea://**` y, solo en el proyecto de desarrollo, `exp://**`.

> Los textos no revelan si el email ya tenía cuenta. La app tampoco.

---

## 1. Confirm signup

**Asunto:** `Tu código para activar tu cuenta de NEMEA: {{ .Token }}`

```html
<div style="background:#0B1519;padding:32px 16px;font-family:Inter,Arial,sans-serif;color:#F3FAFA">
  <div style="max-width:480px;margin:0 auto;background:#182628;border-radius:16px;padding:32px">
    <p style="margin:0 0 8px;font-size:13px;letter-spacing:1.4px;color:#8AA3A8">NEMEA</p>
    <h1 style="margin:0 0 16px;font-size:24px">Activa tu cuenta</h1>
    <p style="margin:0 0 24px;color:#8AA3A8;line-height:1.5">
      Escribe este código en la app para confirmar tu email:
    </p>
    <p style="margin:0 0 24px;font-size:36px;font-weight:700;letter-spacing:8px;color:#26C6BD">
      {{ .Token }}
    </p>
    <p style="margin:0 0 24px;color:#8AA3A8;line-height:1.5">
      Caduca en 1 hora. Si estás en el móvil con la app instalada, también puedes
      <a href="{{ .RedirectTo }}?token_hash={{ .TokenHash }}&type=signup" style="color:#26C6BD">
        abrir este enlace</a>.
    </p>
    <p style="margin:0;color:#8AA3A8;font-size:13px;line-height:1.5">
      Si no has creado una cuenta, ignora este correo.<br />
      Hazlo. Mídelo. <span style="color:#26C6BD">Supéralo.</span>
    </p>
  </div>
</div>
```

## 2. Reset password

**Asunto:** `Tu código para cambiar la contraseña de NEMEA: {{ .Token }}`

```html
<div style="background:#0B1519;padding:32px 16px;font-family:Inter,Arial,sans-serif;color:#F3FAFA">
  <div style="max-width:480px;margin:0 auto;background:#182628;border-radius:16px;padding:32px">
    <p style="margin:0 0 8px;font-size:13px;letter-spacing:1.4px;color:#8AA3A8">NEMEA</p>
    <h1 style="margin:0 0 16px;font-size:24px">Cambia tu contraseña</h1>
    <p style="margin:0 0 24px;color:#8AA3A8;line-height:1.5">
      Escribe este código en la app para elegir una contraseña nueva:
    </p>
    <p style="margin:0 0 24px;font-size:36px;font-weight:700;letter-spacing:8px;color:#26C6BD">
      {{ .Token }}
    </p>
    <p style="margin:0 0 24px;color:#8AA3A8;line-height:1.5">
      Caduca en 1 hora. Si estás en el móvil con la app instalada, también puedes
      <a href="{{ .RedirectTo }}?token_hash={{ .TokenHash }}&type=recovery" style="color:#26C6BD">
        abrir este enlace</a>.
    </p>
    <p style="margin:0;color:#8AA3A8;font-size:13px;line-height:1.5">
      Si no lo has pedido tú, ignora este correo: tu contraseña no cambia.
    </p>
  </div>
</div>
```

## Comprobación rápida

1. Registra un email del equipo (o cualquiera, con SMTP propio) desde la app.
2. Debe llegar el correo «Activa tu cuenta» con un código de 6 dígitos.
3. Escríbelo en la pantalla «Verifica tu email»: la app pasa a «Crea tu perfil».
4. En «¿Has olvidado tu contraseña?» debe llegar «Cambia tu contraseña» con su código.
