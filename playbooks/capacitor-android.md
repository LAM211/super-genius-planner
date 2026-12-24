# Playbook — Capacitor Android

## Focus Areas
- Capacitor 6 configuration (appId, appName, webDir) matches actual build output.
- `npx cap sync android` completes before packaging.
- `android/app/src/main/assets/public/index.html` exists and is non-empty.
- Web assets packaged match source webDir byte-for-byte.
- Gradle release build runs with JDK 17.
- Signing uses Master Keystore; never commit keystore or passwords.
- versionCode strictly increases; never downgrades.
- WebView mount element IDs match JS selectors.

## Deterministic Checks
- `npm run build` or static copy produces web entry.
- Capacitor webDir equals the actual web build directory.
- `android/app/src/main/assets/public` contains index.html.
- Mount IDs referenced by JS exist in HTML.
- APK signing steps gated on successful build and sign outcome.
