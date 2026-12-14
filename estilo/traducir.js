// Botón «English» de la barra superior (partes/traducir.md): el proxy de Google Translate
// traduce bien cada página abierta directo, pero no la navegación interna del libro.
// Por eso, al pasar el cursor o hacer clic, el enlace apunta a la página que se está leyendo.
// Se inyecta en el HTML después de compilar (estilo/inyectar_traductor.py).
(function () {
  var SEL = 'a[href*="translate.goog"]';
  function destino() {
    var h = location.hostname;
    if (!/\.github\.io$/.test(h)) return null; // en local se deja el enlace fijo
    var proxy = h.replace(/-/g, "--").replace(/\./g, "-") + ".translate.goog";
    return "https://" + proxy + location.pathname + "?_x_tr_sl=es&_x_tr_tl=en&_x_tr_hl=en";
  }
  function ajustar(e) {
    var a = e.target && e.target.closest && e.target.closest(SEL);
    var url = a && destino();
    if (url) a.href = url;
  }
  ["pointerover", "focusin", "pointerdown", "click"].forEach(function (t) {
    document.addEventListener(t, ajustar, true);
  });
})();
