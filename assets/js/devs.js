/* Ranking de desarrolladoras: puntuación 1-10, un voto por IP y desarrolladora (lo garantiza la API). Sin cookies. */
(function () {
  var grid = document.getElementById('dgrid');
  if (!grid) return;
  var d = document, cards = [].slice.call(grid.querySelectorAll('.dev'));
  var API = grid.dataset.api || '/api/devs', SHARE = grid.dataset.share || 'La mejor desarrolladora de videojuegos';
  var state = { stats: {}, mine: {} }, api = false, sort = 'rank', pending = {};
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, r) { return (r || d).querySelector(s); };

  function mean() {
    var n = 0, t = 0;
    for (var k in state.stats) { n += state.stats[k][0]; t += state.stats[k][1]; }
    return n ? t / n : 7;
  }
  function data(c) {
    var s = state.stats[c.dataset.slug] || [0, 0];
    return { n: s[0], sum: s[1], avg: s[0] ? s[1] / s[0] : null };
  }
  function tween(el, to) {
    var from = el._v == null ? to : el._v; el._v = to;
    if (to == null) { el.textContent = '–'; return; }
    if (reduce || from === to) { el.textContent = to.toFixed(1); return; }
    var t0 = performance.now();
    (function step(t) {
      var p = Math.min(1, (t - t0) / 600), v = from + (to - from) * (1 - Math.pow(1 - p, 3));
      el.textContent = v.toFixed(1); if (p < 1) requestAnimationFrame(step);
    })(t0);
  }
  function ranking() {
    var C = mean(), m = 5;
    var voted = cards.filter(function (c) { return data(c).n > 0; }).map(function (c) {
      var x = data(c); return { c: c, w: (x.sum + m * C) / (x.n + m), n: x.n, i: +c.dataset.i };
    });
    voted.sort(function (a, b) { return b.w - a.w || b.n - a.n || a.i - b.i; });
    return voted;
  }
  function order(list) {
    var first = {};
    if (!reduce) cards.forEach(function (c) { first[c.dataset.slug] = c.getBoundingClientRect(); });
    list.forEach(function (c) { grid.appendChild(c); });
    if (reduce) return;
    cards.forEach(function (c) {
      var a = first[c.dataset.slug], b = c.getBoundingClientRect();
      var dx = a.left - b.left, dy = a.top - b.top;
      if (!dx && !dy) return;
      c.style.transition = 'none'; c.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
      requestAnimationFrame(function () { requestAnimationFrame(function () {
        c.style.transition = 'transform .55s cubic-bezier(.2,.8,.2,1)'; c.style.transform = '';
        setTimeout(function () { c.style.transition = ''; }, 600);
      }); });
    });
  }
  function podium(rk) {
    var box = $('#podium');
    if (rk.length < 3) { box.hidden = true; return; }
    var seq = [1, 0, 2];   // 2.º, 1.º, 3.º
    box.innerHTML = seq.map(function (i) {
      var r = rk[i], x = data(r.c);
      return '<div class="pod p' + (i + 1) + '" style="--h:' + getComputedStyle(r.c).getPropertyValue('--h') + '"><span class="medal">' + (i + 1) + 'º</span>' +
        $('.emb', r.c).outerHTML + '<b>' + r.c.dataset.name + '</b><span class="pa">' + x.avg.toFixed(1) + '</span><small>' + x.n + (x.n === 1 ? ' voto' : ' votos') + '</small></div>';
    }).join('');
    box.hidden = false;
  }
  function render(flash) {
    var rk = ranking(), pos = {};
    rk.forEach(function (r, i) { pos[r.c.dataset.slug] = i + 1; });
    var mineN = 0;
    cards.forEach(function (c) {
      var x = data(c), s = c.dataset.slug, mine = state.mine[s];
      tween($('.avg', c), x.avg);
      $('.ring', c).style.setProperty('--p', x.avg ? x.avg * 10 : 0);
      $('.n', c).textContent = x.n; $('.nl', c).textContent = x.n === 1 ? 'voto' : 'votos';
      $('.bw i', c).style.width = (x.avg ? x.avg * 10 : 0) + '%';
      var p = pos[s], rkEl = $('.rk', c);
      rkEl.textContent = p ? '#' + p : ''; c.classList.remove('r1', 'r2', 'r3'); if (p && p < 4) c.classList.add('r' + p);
      var rate = $('.rate', c), ok = $('.ok', c), me = $('.mine', c);
      if (mine) {
        mineN++; rate.hidden = true; ok.hidden = true; me.hidden = false; me.innerHTML = 'Tu voto: <b>' + mine + '</b>/10';
      } else { me.hidden = true; rate.hidden = !api; if (!pending[s]) ok.hidden = true; }
    });
    var total = cards.length;
    $('#vcount').textContent = mineN; $('#vbar').style.width = (100 * mineN / total) + '%';
    var fin = $('#dfin'); fin.hidden = mineN < total;
    $('#dshare').href = 'https://wa.me/?text=' + encodeURIComponent('He puntuado ' + total + ' en «' + SHARE + '» en Kookye Cat Games. ¿Cuál es tu favorita? ' + location.href);
    podium(rk);
    var list;
    if (sort === 'az') list = cards.slice().sort(function (a, b) { return a.dataset.name.localeCompare(b.dataset.name, 'es'); });
    else {
      var base = rk.map(function (r) { return r.c; }).concat(cards.filter(function (c) { return !pos[c.dataset.slug]; }));
      list = sort === 'todo' ? base.filter(function (c) { return !state.mine[c.dataset.slug]; }).concat(base.filter(function (c) { return state.mine[c.dataset.slug]; })) : base;
    }
    order(list);
    if (flash) { flash.classList.remove('flash'); void flash.offsetWidth; flash.classList.add('flash'); }
  }
  function post(c) {
    var ok = $('.ok', c), s = pending[c.dataset.slug];
    ok.disabled = true;
    fetch(API + '/vote', { method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'omit',
      body: JSON.stringify({ dev: c.dataset.slug, score: s }) })
      .then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (j) { state = { stats: j.stats, mine: j.mine }; delete pending[c.dataset.slug]; ok.hidden = true; render(c); })
      .catch(function () { ok.disabled = false; ok.textContent = 'No se pudo votar. Reintentar'; });
  }
  cards.forEach(function (c) {
    $('.rate', c).addEventListener('click', function (ev) {
      var b = ev.target.closest('button[data-s]'); if (!b) return;
      var s = +b.dataset.s; pending[c.dataset.slug] = s;
      [].forEach.call(this.children, function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      var ok = $('.ok', c); ok.hidden = false; ok.disabled = false; ok.textContent = 'Confirmar voto: ' + s;
    });
    $('.ok', c).addEventListener('click', function () { post(c); });
  });
  [].forEach.call(d.querySelectorAll('.dtools [data-sort]'), function (b) {
    b.addEventListener('click', function () {
      sort = b.dataset.sort;
      [].forEach.call(d.querySelectorAll('.dtools [data-sort]'), function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      render();
    });
  });
  var sb = $('#sharerank');
  if (sb) sb.addEventListener('click', function () {
    var data = { title: SHARE, text: 'Vota y mira el ranking de los lectores', url: location.origin + location.pathname };
    if (navigator.share) navigator.share(data).catch(function () {});
    else window.open('https://wa.me/?text=' + encodeURIComponent(data.text + ' ' + data.url), '_blank', 'noopener');
  });
  fetch(API, { credentials: 'omit', cache: 'no-store' }).then(function (r) { if (!r.ok) throw 0; return r.json(); })
    .then(function (j) { state = { stats: j.stats || {}, mine: j.mine || {} }; api = true; render(); })
    .catch(function () { $('#devnote').hidden = false; });
})();
