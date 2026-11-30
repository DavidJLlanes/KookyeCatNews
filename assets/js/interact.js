/* Reacciones, encuesta y compartir. Sin cookies ni terceros. Si la API no responde, el bloque queda oculto. */
(function () {
  var box = document.getElementById('interact'), live = document.getElementById('live');
  if (!box || !live) return;
  var slug = box.dataset.slug, base = '/api/n/' + encodeURIComponent(slug);
  var store = {
    get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
    del: function (k) { try { localStorage.removeItem(k); } catch (e) {} }
  };
  var buttons = box.querySelectorAll('[data-kind]');
  var poll = box.querySelector('.poll');

  function paint(d) {
    buttons.forEach(function (b) {
      var k = b.dataset.kind, on = store.get('kc:' + slug + ':' + k) === '1';
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.querySelector('b').textContent = d.reactions[k] || 0;
    });
    if (poll && d.poll && d.poll.length) {
      var mine = store.get('kc:' + slug + ':vote'), total = d.poll.reduce(function (a, b) { return a + b; }, 0);
      var res = poll.dataset.outcome !== undefined && poll.dataset.outcome !== '';   // rumor ya resuelto: se ven los resultados y se cierra el voto
      var show = mine !== null || res;
      poll.classList.toggle('voted', show);
      poll.querySelectorAll('[data-opt]').forEach(function (b, i) {
        var pct = total ? Math.round(100 * d.poll[i] / total) : 0;
        b.querySelector('.bar').style.width = (show ? pct : 0) + '%';
        b.classList.toggle('lead', show && total > 0 && d.poll[i] === Math.max.apply(null, d.poll));
        b.querySelector('.pct').textContent = show ? pct + '%' : '';
        b.setAttribute('aria-pressed', String(mine) === String(i) ? 'true' : 'false');
        b.disabled = show;
        b.classList.toggle('right', res && String(poll.dataset.outcome) === String(i));
      });
      var t = poll.querySelector('.total');
      if (t) t.textContent = show ? total + (total === 1 ? ' voto' : ' votos') : '';
    }
    live.hidden = false;
  }
  function call(path, body) {
    return fetch(base + path, {
      method: body ? 'POST' : 'GET', headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined, credentials: 'omit'
    }).then(function (r) { if (!r.ok) throw 0; return r.json(); });
  }
  function burst(b) {
    var em = b.querySelector('.e').textContent;
    for (var i = 0; i < 5; i++) {
      var s = document.createElement('span'); s.className = 'burst'; s.textContent = em;
      s.style.setProperty('--dx', (Math.random() * 90 - 45) + 'px'); s.style.animationDelay = (i * 40) + 'ms';
      b.appendChild(s); setTimeout(function (n) { return function () { n.remove(); }; }(s), 1000);
    }
  }
  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      var k = b.dataset.kind, key = 'kc:' + slug + ':' + k, on = store.get(key) !== '1';
      if (on && !matchMedia('(prefers-reduced-motion: reduce)').matches) burst(b);
      call('/react', { kind: k, on: on }).then(function (d) { on ? store.set(key, '1') : store.del(key); paint(d); }).catch(function () {});
    });
  });
  if (poll) poll.querySelectorAll('[data-opt]').forEach(function (b, i) {
    b.addEventListener('click', function () {
      call('/vote', { option: i }).then(function (d) { store.set('kc:' + slug + ':vote', String(i)); paint(d); }).catch(function () {});
    });
  });
  var nat = box.querySelector('[data-native]');
  if (nat && navigator.share) {
    nat.hidden = false;
    nat.addEventListener('click', function () {
      navigator.share({ url: location.origin + location.pathname, title: document.title }).catch(function () {});
    });
  }
  var copy = box.querySelector('[data-copy]');
  if (copy) copy.addEventListener('click', function () {
    var url = location.origin + location.pathname;
    var done = function () { copy.textContent = '¡Copiado!'; setTimeout(function () { copy.textContent = 'Copiar enlace'; }, 1800); };
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(done).catch(function () {});
  });
  call('').then(paint).catch(function () {});
})();
