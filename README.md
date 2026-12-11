# PautApp

Recordatorio diario del Sintrom que enseña, cada día, el recorte de la hoja de pauta original del hospital.

- `src/app.html`: la app (la misma página que se publica como artefacto web).
- `scripts/build-www.mjs`: prepara `www/` para la app instalada (pdf.js y la letra en local).
- `android/`: proyecto Android de Capacitor. Avisos con `@capacitor/local-notifications`.
- Cada cambio en `main` genera el APK en GitHub Actions y lo publica en la versión "ultima".

Esta app es solo un recordatorio. Ante cualquier duda, sigue la pauta de tu médico.

## Textos legales

- [Aviso legal y condiciones de uso](legal/aviso-legal.md)
- [Política de privacidad](legal/privacidad.md) (enlace para Google Play)

Los datos del titular se rellenan en `TITULAR` dentro de `src/app.html` y en estos dos archivos.

## Farmacia patrocinadora

Para la versión de una farmacia, copia `farmacia.ejemplo.json` como `farmacia.json` y rellena sus datos (el logo puede ser una imagen en `data:`). Sin `farmacia.json` la app solo muestra los botones de la farmacia más cercana y la de guardia.

Para una demostración a la Generalitat Valenciana, copia `gva.ejemplo.json` como `gva.json` (el logotipo oficial de la Conselleria ya está en `marca-gva.png`): la cabecera muestra «PautApp GVA» y la franja «Generalitat Valenciana · Conselleria de Sanitat». Sin `gva.json` la app sale normal. El logotipo institucional solo se puede usar en una versión pública con permiso de la Conselleria.

## Idiomas

La app está en castellano, valencià/català (un solo texto), inglés y francés (desde la 0.31; el gallego y el euskera se quitaron y quien los tenía pasa a castellano). Las traducciones al inglés y al francés las escribió una IA: conviene que las revise un nativo. El texto de `src/app.html` en castellano es la clave; las traducciones están en `i18n/ui.py` (interfaz) y `i18n/legal_*.html` (aviso legal y privacidad). Tras cambiarlas: `python3 i18n/build.py src/app.html`.

## Familia

Al empezar, la app pregunta para quién es: para uno mismo, para un familiar al que se la estás preparando, o para recibir los avisos de un familiar. Si la persona lo acepta, su móvil puede avisar al de un hijo o una hija cuando no confirma una toma. Necesita el servidor de `server/` (ver `server/README.md`); sin él, esa parte sale como «todavía no está activada».

## Bloqueo de la app (0.23)

En Avisos → «Proteger la app» la persona pone un PIN de 4 números; la app lo pide al abrirse y al volver después de un minuto fuera. Si el móvil tiene huella, cara o bloqueo de pantalla, también se puede abrir con ellos (plugin `@capgo/capacitor-native-biometric`; en Android incluye el PIN o patrón del propio móvil). Solo se guarda un hash SHA-256 del PIN. Si se olvida el PIN y no hay huella, la única salida es «Borrar todos mis datos».

Para una futura versión de iPhone (`npx cap add ios`), añade a `ios/App/App/Info.plist`:
`<key>NSFaceIDUsageDescription</key><string>Para abrir PautApp con Face ID.</string>`
