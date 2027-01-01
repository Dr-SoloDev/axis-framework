/* B2-SW: register the service worker at the app root (/sw.js, scope "/").
 * Separate file (not inline) because the app CSP is script-src 'self'
 * with no 'unsafe-inline' exemption (solocorp_app/security.py).
 * Registration failure is silent: the server-rendered app works over the
 * network exactly as before; the worker only adds the offline fallback. */
if ('serviceWorker' in navigator) {
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/sw.js').catch(function () {
      /* Older browser or non-secure origin: app still runs network-only. */
    });
  });
}
