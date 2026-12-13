// PROTOTYPE : le bouton « Suivre » bascule son état (sans enregistrement).
document.querySelectorAll("[data-follow]").forEach(function (b) {
  b.addEventListener("click", function () {
    var on = b.getAttribute("aria-pressed") !== "true";
    b.setAttribute("aria-pressed", String(on));
    b.textContent = on ? "École suivie ✓" : "Suivre cette école";
    b.classList.toggle("btn--primary", !on);
    b.classList.toggle("btn--secondary", on);
  });
});
