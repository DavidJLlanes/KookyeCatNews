/* Comentarios: Remark42 alojado en nuestro propio servidor (comentarios.<dominio>), sin publicidad ni scripts de terceros.
   El widget se carga siempre; el script se pide al acercarse a la sección para no frenar la lectura. */
(function () {
  var n = document.getElementById("remark42");
  if (!n) return;
  var host = n.getAttribute("data-host");
  function theme() { return document.documentElement.dataset.theme === "light" ? "light" : "dark"; }
  window.remark_config = {
    host: host, site_id: n.getAttribute("data-site"), url: n.getAttribute("data-url"),
    components: ["embed"], theme: theme(), locale: "es", max_shown_comments: 15,
    show_email_subscription: false, show_telegram_subscription: false, show_rss_subscription: false
  };
  var loaded = false;
  function load() {
    if (loaded) return; loaded = true;
    var s = document.createElement("script"), mod = "noModule" in s;
    if (mod) s.type = "module"; else s.async = true;
    s.defer = true; s.src = host + "/web/embed" + (mod ? ".mjs" : ".js");
    s.onerror = function () { n.textContent = "No se han podido cargar los comentarios ahora mismo."; };
    (document.head || document.body).appendChild(s);
  }
  if (/remark42/.test(location.hash) || !("IntersectionObserver" in window)) load();
  else {
    var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); load(); } }, { rootMargin: "700px" });
    io.observe(n);
  }
  try {
    new MutationObserver(function () { if (window.REMARK42 && window.REMARK42.changeTheme) window.REMARK42.changeTheme(theme()); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  } catch (e) {}
})();
