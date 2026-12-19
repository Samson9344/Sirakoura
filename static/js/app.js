// Enregistrement du service worker (installation PWA). Aucun script en ligne : CSP stricte.
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
  });
}

// Lien « Retour » : revient à la page précédente quand elle vient du site
// (filtres et défilement conservés), sinon suit le lien vers la page parente.
document.addEventListener("click", (event) => {
  const link = event.target.closest("a[data-back]");
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
  let fromSite = false;
  try {
    fromSite = document.referrer !== "" && new URL(document.referrer).origin === location.origin
      && new URL(document.referrer).pathname !== location.pathname;
  } catch (e) { fromSite = false; }
  if (fromSite && history.length > 1) {
    event.preventDefault();
    history.back();
  }
});
