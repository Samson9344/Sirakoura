// Enregistrement du service worker (installation PWA). Aucun script en ligne : CSP stricte.
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
  });
}
