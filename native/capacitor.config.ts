import type { CapacitorConfig } from '@capacitor/cli';

// Kyoto Sangyo native base, built fresh from the MIKATA flight checklist
// (2026-12-28) — NOT copied from another university's native dir.
// Values aligned with the device-proven Sophia config by the native audit
// (audit_native_vs_sophia.py); appId/appName/background are Kyoto
// Sangyo's own.
const config: CapacitorConfig = {
  appId: 'com.kyotosangyo.mikata',
  appName: '京都産業生のミカタ',
  webDir: 'www',
  // WebView background = the splash illustration's navy (#0F2D58), so the
  // launch chain (launch image -> window -> WebView -> web splash) is one
  // colour with no black or off-colour flash between stages;
  // without this the default background flashes between the launch
  // illustration and first web paint.
  backgroundColor: '#0F2D58',
  plugins: {
    // Splash hold: keep the native launch illustration up until the web
    // splash releases it (SplashScreen.hide in the web layer).
    // launchShowDuration must NOT be set to 0 — 0 disables the plugin hold
    // entirely (Kwansei master43 accident). Omit the key (default 500),
    // Sophia round47 form.
    SplashScreen: {
      launchAutoHide: false,
      backgroundColor: '#0F2D58',
      showSpinner: false,
    },
    // Native sign-in: the plugin only fetches the provider credential
    // natively; the app finishes sign-in with the Firebase JS SDK
    // (signInWithCredential) so web and native share one auth state.
    FirebaseAuthentication: {
      skipNativeAuth: true,
      providers: ['google.com', 'apple.com'],
    },
    // CapacitorHttp global patch INTENTIONALLY NOT ENABLED: enabling it
    // turns on a global fetch/XHR patch that broke Firebase Auth
    // signInWithCredential (Komazawa build 11). Direct plugin-API calls
    // need no config entry. Do not re-add this block.
  },
};

export default config;
