/* Mejoras de interfaz. Todo es opcional: sin JS la web sigue funcionando. Sin cookies ni terceros. */
(function () {
  var d = document, de = d.documentElement;
  function $(s, r) { return (r || d).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || d).querySelectorAll(s)); }
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function norm(t) { return String(t || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  /* tema claro / oscuro */
  var tb = $('#theme');
  if (tb) tb.addEventListener('click', function () {
    var next = de.dataset.theme === 'light' ? 'dark' : 'light';
    de.dataset.theme = next; store('kc:theme', next);
    var m = $('meta[name=theme-color]'); if (m) m.content = next === 'light' ? '#f3f5fa' : '#000000';
  });
  var th = store('kc:theme'), m0 = $('meta[name=theme-color]');
  if (th === 'light' && m0) m0.content = '#f3f5fa';

  /* calendario mensual: muestra un mes cada vez (sin JS se ven todos apilados) */
  var cw = d.getElementById('calwrap');
  if (cw) {
    var ms = [].slice.call(cw.querySelectorAll('.cal-month')), ix = Math.max(0, ms.findIndex(function (m) { return m.classList.contains('on'); }));
    var nm = d.getElementById('calname'), bs = cw.querySelectorAll('.cal-nav button');
    var show = function () {
      ms.forEach(function (m, k) { m.classList.toggle('on', k === ix); });
      var n = ms[ix].dataset.n; nm.innerHTML = ''; nm.appendChild(d.createTextNode(ms[ix].getAttribute('aria-label'))); var sm = d.createElement('small'); sm.textContent = n + (n === '1' ? ' lanzamiento' : ' lanzamientos'); nm.appendChild(sm);
      bs[0].disabled = ix === 0; bs[1].disabled = ix === ms.length - 1;
    };
    cw.classList.add('js'); show();
    [].forEach.call(bs, function (b) { b.addEventListener('click', function () { ix = Math.min(ms.length - 1, Math.max(0, ix + (+b.dataset.d))); show(); }); });
  }

  /* compartir efemérides: botón nativo (solo si el navegador lo soporta) y copiar enlace */
  var nat = d.querySelectorAll('.sh-native');
  if (navigator.share) [].forEach.call(nat, function (b) { b.hidden = false; });
  d.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('.sh-native, .sh-copy'); if (!b) return;
    if (b.classList.contains('sh-native')) { navigator.share({ text: b.dataset.text, url: b.dataset.url }).catch(function () {}); return; }
    var full = (b.dataset.text ? b.dataset.text + '\n\n' : '') + b.dataset.url;
    var done = function () { var t = b.textContent; b.textContent = '¡Copiado!'; setTimeout(function () { b.textContent = t; }, 1500); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(full).then(done, function () {});
    else { var i = d.createElement('input'); i.value = full; d.body.appendChild(i); i.select(); try { d.execCommand('copy'); done(); } catch (x) {} i.remove(); }
  });


  /* lectura: tiempo restante, índice lateral (≥3 apartados) y compartir la selección */
  (function () {
    var art = $('article'), body = art && $('.body', art); if (!body) return;
    var rd = $('.read', art), mins = rd ? parseInt(rd.textContent, 10) : 0;
    if (rd && mins) { var left = d.createElement('span'); left.className = 'left'; rd.appendChild(left);
      var upd = function () { var r = art.getBoundingClientRect(), p = Math.max(0, Math.min(1, -r.top / Math.max(1, r.height - innerHeight)));
        var l = Math.max(0, Math.ceil(mins * (1 - p))); left.textContent = p > 0.02 ? ' · quedan ' + l + ' min' : ''; };
      addEventListener('scroll', upd, { passive: true }); upd(); }
    var hs = [].slice.call(body.querySelectorAll('h2'));
    if (hs.length >= 3) {
      var nav = d.createElement('nav'); nav.className = 'toc'; nav.setAttribute('aria-label', 'En esta noticia');
      nav.innerHTML = '<b>En esta noticia</b>';
      hs.forEach(function (h, k) { if (!h.id) h.id = 'ap-' + (k + 1); var a = d.createElement('a'); a.href = '#' + h.id; a.textContent = h.textContent; nav.appendChild(a); });
      d.body.appendChild(nav);
      if ('IntersectionObserver' in window) {
        var io = new IntersectionObserver(function (es) { es.forEach(function (en) { if (en.isIntersecting) [].forEach.call(nav.children, function (a) { a.classList.toggle('on', a.hash === '#' + en.target.id); }); }); }, { rootMargin: '-20% 0px -70% 0px' });
        hs.forEach(function (h) { io.observe(h); });
      }
    }
    var btn = null;
    function hide() { if (btn) { btn.remove(); btn = null; } }
    d.addEventListener('mouseup', function () { setTimeout(function () {
      var sel = getSelection(), t = sel ? sel.toString().trim() : '';
      hide(); if (t.length < 20 || t.length > 240 || !sel.anchorNode || !body.contains(sel.anchorNode)) return;
      var r = sel.getRangeAt(0).getBoundingClientRect();
      btn = d.createElement('button'); btn.type = 'button'; btn.className = 'selshare'; btn.textContent = 'Compartir cita';
      btn.style.left = (r.left + r.width / 2 + pageXOffset) + 'px'; btn.style.top = (r.top + pageYOffset) + 'px';
      btn.addEventListener('mousedown', function (e) { e.preventDefault(); });
      btn.addEventListener('click', function () {
        var u = location.href.split('#')[0], txt = '“' + t + '”';
        if (navigator.share) navigator.share({ text: txt, url: u }).catch(function () {});
        else window.open('https://twitter.com/intent/tweet?text=' + encodeURIComponent(txt) + '&url=' + encodeURIComponent(u), '_blank', 'noopener');
        hide();
      });
      d.body.appendChild(btn);
    }, 10); });
    d.addEventListener('scroll', hide, { passive: true });
  })();


  /* clics en enlaces de compra: contador anónimo por página y tienda (sin cookies ni identificadores) */
  d.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[rel~="sponsored"]'); if (!a || !navigator.sendBeacon) return;
    var s = a.classList.contains('ig') ? 'ig' : a.classList.contains('am') ? 'am' : 'otro';
    try { navigator.sendBeacon('/api/c', new Blob([JSON.stringify({ p: location.pathname, s: s })], { type: 'application/json' })); } catch (x) {}
  });


  /* «Lo quiero» en las fichas: un voto por persona, sin cookies */
  (function () {
    var b = d.querySelector('.want'); if (!b) return;
    var u = '/api/w/' + encodeURIComponent(b.dataset.slug), n = b.querySelector('b');
    function paint(r) { n.textContent = r.n; b.setAttribute('aria-pressed', r.mine ? 'true' : 'false'); b.hidden = false; }
    function call(body) {
      return fetch(u, { method: body ? 'POST' : 'GET', headers: body ? { 'Content-Type': 'application/json' } : {}, body: body ? JSON.stringify(body) : undefined, credentials: 'omit' })
        .then(function (r) { if (!r.ok) throw 0; return r.json(); });
    }
    b.addEventListener('click', function () { call({ on: b.getAttribute('aria-pressed') !== 'true' }).then(paint).catch(function () {}); });
    call().then(paint).catch(function () {});
  })();


  /* newsletter: alta vía /api/s (MailerLite) sin salir de la página */
  (function () {
    var f = d.querySelector('.nlf[data-api]'); if (!f) return;
    var m = f.querySelector('.nlm'), b = f.querySelector('button');
    f.addEventListener('submit', function (ev) {
      ev.preventDefault(); m.className = 'nlm'; m.textContent = 'Enviando…'; b.disabled = true;
      fetch('/api/s', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: f.querySelector('input[type=email]').value }), credentials: 'omit' })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (x) { if (x.ok) { location.href = '/gracias-newsletter/'; return; } throw new Error(x.j.error || ''); })
        .catch(function (e) { m.className = 'nlm err'; m.textContent = (e && e.message) || 'Error temporal. Inténtalo más tarde.'; b.disabled = false; });
    });
  })();

  /* menú hamburguesa: se cierra con Esc, al pulsar fuera o al elegir un enlace */
  var menu = $('#menu');
  if (menu) {
    d.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && menu.open) { menu.open = false; $('summary', menu).focus(); } });
    d.addEventListener('click', function (ev) { if (menu.open && !menu.contains(ev.target)) menu.open = false; });
  }

  /* «hace X» en las tarjetas (el HTML estático trae la fecha completa) */
  $$('.card time[datetime]').forEach(function (t) {
    var s = (Date.now() - new Date(t.getAttribute('datetime')).getTime()) / 1000;
    if (s < 0 || s > 172800) return;
    t.textContent = s < 3600 ? 'hace ' + Math.max(1, Math.round(s / 60)) + ' min'
      : s < 86400 ? 'hace ' + Math.round(s / 3600) + ' h' : 'hace 1 día';
  });

  /* filtro por plataforma en la portada (sin JS, las pestañas son enlaces a cada sección) */
  var tabs = $('.tabs');
  if (tabs && $('.grid')) {
    var cards = $$('.grid .card'), none = $('.nofilter'), nl = $('#nofilter-link');
    function apply(f, push) {
      var shown = 0;
      cards.forEach(function (c) {
        var ok = !f || (' ' + c.dataset.secs + ' ').indexOf(' ' + f + ' ') > -1;
        c.hidden = !ok; c.classList.remove('feat');
        if (ok) { shown++; if (shown === 1) c.classList.add('feat'); }
      });
      $$('a[data-f]', tabs).forEach(function (a) { a.setAttribute('aria-current', a.dataset.f === f ? 'true' : 'false'); });
      if (none) { none.hidden = shown > 0; if (nl) { nl.href = f ? '/' + f + '/' : '/'; nl.textContent = f ? 'Ver todas las de esta plataforma' : 'Ver todas'; } }
      if (push) { try { history.replaceState(null, '', f ? '#' + f : location.pathname); } catch (e) {} }
    }
    tabs.addEventListener('click', function (ev) {
      var a = ev.target.closest('a[data-f]');
      if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
      ev.preventDefault(); apply(a.dataset.f, true);
    });
    var h = location.hash.slice(1);
    if (h && $('a[data-f="' + h + '"]', tabs)) apply(h, false);
  }

  /* barra de progreso de lectura y botón de subir */
  var bar = $('#progress'), top = d.createElement('button'), tick = false;
  top.id = 'totop'; top.type = 'button'; top.setAttribute('aria-label', 'Volver arriba'); top.textContent = '↑';
  d.body.appendChild(top);
  top.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });
  function onScroll() {
    tick = false;
    var y = window.pageYOffset, art = $('article');
    top.classList.toggle('on', y > 900);
    if (bar && art) {
      var r = art.getBoundingClientRect(), total = r.height - window.innerHeight * 0.6;
      bar.style.transform = 'scaleX(' + Math.max(0, Math.min(1, total > 0 ? -r.top / total : 1)) + ')';
    }
  }
  addEventListener('scroll', function () { if (!tick) { tick = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  /* aviso de noticias nuevas (la portada es estática: se consulta latest.json cada pocos minutos) */
  var home = $('main[data-latest]');
  if (home && !/^\/(pagina|buscar)/.test(location.pathname)) {
    var known = +home.dataset.latest || 0, shown = false;
    function check() {
      if (shown || d.hidden) return;
      fetch('/latest.json', { cache: 'no-store', credentials: 'omit' }).then(function (r) { return r.json(); }).then(function (j) {
        if (j && j.t > known && !shown) {
          shown = true;
          var b = d.createElement('button'); b.id = 'fresh'; b.type = 'button';
          b.textContent = 'Hay noticias nuevas ↑ Actualizar';
          b.addEventListener('click', function () { location.reload(); });
          d.body.appendChild(b);
        }
      }).catch(function () {});
    }
    setInterval(check, 180000);
    d.addEventListener('visibilitychange', function () { if (!d.hidden) check(); });
  }

  /* buscador */
  var q = $('#q'), res = $('#sres'), info = $('#sinfo');
  if (q && res) {
    var data = null, loading = null;
    function load() {
      if (data) return Promise.resolve(data);
      if (!loading) loading = fetch('/search.json', { credentials: 'omit' }).then(function (r) { return r.json(); }).then(function (j) {
        j.forEach(function (x) { x._t = norm(x.t); x._g = norm(x.g + ' ' + x.p); x._d = norm(x.d); }); data = j; return j;
      });
      return loading;
    }
    function hl(text, terms) {
      var out = esc(text), n = norm(text);
      if (n.length !== text.length) return out;
      terms.forEach(function (t) {
        var i = n.indexOf(t); if (i < 0) return;
        var seg = text.substr(i, t.length);
        out = out.replace(esc(seg), '<mark>' + esc(seg) + '</mark>');
      });
      return out;
    }
    function run() {
      var terms = norm(q.value).split(/\s+/).filter(function (t) { return t.length > 1; });
      if (!terms.length) { res.innerHTML = ''; info.textContent = 'Escribe para buscar entre todas las noticias.'; return; }
      load().then(function (list) {
        var out = [];
        list.forEach(function (x) {
          var sc = 0, ok = true;
          terms.forEach(function (t) {
            var s = (x._t.indexOf(t) > -1 ? 5 : 0) + (x._g.indexOf(t) > -1 ? 4 : 0) + (x._d.indexOf(t) > -1 ? 1 : 0);
            if (!s) ok = false; sc += s;
          });
          if (ok) out.push([sc, x]);
        });
        out.sort(function (a, b) { return b[0] - a[0] || b[1].ts - a[1].ts; });
        info.textContent = out.length ? out.length + (out.length === 1 ? ' resultado' : ' resultados') : 'Sin resultados. Prueba con otro juego o plataforma.';
        res.innerHTML = out.slice(0, 40).map(function (r) {
          return '<li><a href="' + esc(r[1].u) + '"><b>' + hl(r[1].t, terms) + '</b><span>' + esc(r[1].d) + '</span></a></li>';
        }).join('');
      }).catch(function () { info.textContent = 'No se ha podido cargar el buscador. Inténtalo de nuevo.'; });
    }
    var tm;
    q.addEventListener('input', function () { clearTimeout(tm); tm = setTimeout(run, 120); });
    var m = /[?&]q=([^&]*)/.exec(location.search);
    if (m) { try { q.value = decodeURIComponent(m[1].replace(/\+/g, ' ')); } catch (e) {} run(); }
    q.closest('form').addEventListener('submit', function (ev) { ev.preventDefault(); run(); });
  }
})();
