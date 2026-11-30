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
      poll.classList.toggle('voted', mine !== null);
      poll.querySelectorAll('[data-opt]').forEach(function (b, i) {
        var pct = total ? Math.round(100 * d.poll[i] / total) : 0;
        b.querySelector('.bar').style.width = (mine !== null ? pct : 0) + '%';
        b.querySelector('.pct').textContent = mine !== null ? pct + '%' : '';
        b.setAttribute('aria-pressed', String(mine) === String(i) ? 'true' : 'false');
        b.disabled = mine !== null;
      });
      var t = poll.querySelector('.total');
      if (t) t.textContent = mine !== null ? total + (total === 1 ? ' voto' : ' votos') : '';
    }
    live.hidden = false;
  }
  function call(path, body) {
    return fetch(base + path, {
      method: body ? 'POST' : 'GET', headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined, credentials: 'omit'
    }).then(function (r) { if (!r.ok) throw 0; return r.json(); });
  }
  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      var k = b.dataset.kind, key = 'kc:' + slug + ':' + k, on = store.get(key) !== '1';
      call('/react', { kind: k, on: on }).then(function (d) { on ? store.set(key, '1') : store.del(key); paint(d); }).catch(function () {});
    });
  });
  if (poll) poll.querySelectorAll('[data-opt]').forEach(function (b, i) {
    b.addEventListener('click', function () {
      call('/vote', { option: i }).then(function (d) { store.set('kc:' + slug + ':vote', String(i)); paint(d); }).catch(function () {});
    });
  });
  var copy = box.querySelector('[data-copy]');
  if (copy) copy.addEventListener('click', function () {
    var url = location.origin + location.pathname;
    var done = function () { copy.textContent = '¡Copiado!'; setTimeout(function () { copy.textContent = 'Copiar enlace'; }, 1800); };
    if (navigator.share && /Mobi|Android/i.test(navigator.userAgent)) navigator.share({ url: url, title: document.title }).catch(function () {});
    else if (navigator.clipboard) navigator.clipboard.writeText(url).then(done).catch(function () {});
  });
  call('').then(paint).catch(function () {});
})();
