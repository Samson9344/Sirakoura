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

// Bandeau « Télécharger l'application » (PWA). Masqué si l'app tourne déjà installée
// ou si l'utilisateur l'a fermé. Sur Chrome, Edge et Android, ouvre la fenêtre d'installation
// du navigateur ; ailleurs (iPhone, Firefox…), affiche la marche à suivre.
(() => {
  const banner = document.querySelector("[data-install-banner]");
  if (!banner) return;
  const DISMISS_KEY = "sirakoura-install-ferme";
  const installed = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  let dismissed = false;
  try { dismissed = localStorage.getItem(DISMISS_KEY) === "1"; } catch (e) { dismissed = false; }
  if (installed || dismissed) { banner.hidden = true; return; }

  let deferredPrompt = null;
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    deferredPrompt = event;
  });
  window.addEventListener("appinstalled", () => { banner.hidden = true; });

  const help = banner.querySelector("[data-install-help]");
  const ua = navigator.userAgent;
  const isIOS = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);

  banner.querySelector("[data-install-action]").addEventListener("click", async () => {
    if (deferredPrompt) {
      deferredPrompt.prompt();
      const choice = await deferredPrompt.userChoice.catch(() => null);
      deferredPrompt = null;
      if (choice && choice.outcome === "accepted") banner.hidden = true;
      return;
    }
    help.textContent = isIOS
      ? "Sur iPhone : dans Safari, touchez le bouton Partager, puis « Sur l'écran d'accueil »."
      : "Ouvrez le menu de votre navigateur, puis choisissez « Installer l'application » ou « Ajouter à l'écran d'accueil ».";
    help.hidden = false;
  });

  banner.querySelector("[data-install-close]").addEventListener("click", () => {
    banner.hidden = true;
    try { localStorage.setItem(DISMISS_KEY, "1"); } catch (e) { /* navigation privée */ }
  });
})();
