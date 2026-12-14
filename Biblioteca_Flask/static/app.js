// Pide confirmación antes de enviar formularios de borrado.
document.querySelectorAll("form[data-confirmar]").forEach((f) => {
  f.addEventListener("submit", (e) => {
    if (!confirm(f.dataset.confirmar)) e.preventDefault();
  });
});
