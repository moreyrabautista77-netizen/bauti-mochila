/* StockStore – tema Shopify: carrito lateral, galerías, variantes */
(function () {
  'use strict';
  var SS = window.SS || {};
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var nf = new Intl.NumberFormat('es-AR', { maximumFractionDigits: 0 });
  function money(cents) { return '$' + nf.format(Math.round((Number(cents) || 0) / 100)); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function toast(msg) {
    var t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role', 'status'); t.textContent = msg;
    document.body.appendChild(t); setTimeout(function () { t.remove(); }, 2600);
  }
  function api(url, body) {
    return fetch(url, body ? { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(body) } : { headers: { Accept: 'application/json' } })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw j; return j; }); });
  }

  /* ---------- carrito ---------- */
  var drawer = $('#cart-drawer'), lastFocus = null;
  function setCount(n) { $$('[data-cart-count]').forEach(function (e) { e.textContent = n; e.hidden = !n; }); }
  function orderText(cart) {
    var t = 'Hola ' + (SS.shop || '') + '! Quiero hacer este pedido:\n' + cart.items.map(function (i) {
      var v = i.variant_title && i.variant_title !== 'Default Title' ? ' [' + i.variant_title + ']' : '';
      return '• ' + i.quantity + ' x ' + i.product_title + v + ' (' + money(i.final_line_price) + ')';
    }).join('\n') + '\nTotal: ' + money(cart.total_price);
    if (cart.total_discount > 0) t += ' (ahorro ' + money(cart.total_discount) + ')';
    return t + '\n¿Me confirmás disponibilidad y la entrega?';
  }
  function renderCart(cart) {
    setCount(cart.item_count);
    if (!drawer) return;
    var body = $('[data-cart-body]', drawer), foot = $('[data-cart-foot]', drawer);
    if (!cart.item_count) {
      body.innerHTML = '<div class="empty"><b>Tu carrito está vacío</b><span>Mirá los productos y sumá lo que te guste.</span><button class="btn btn-accent btn-sm" type="button" data-close-cart>Seguir comprando</button></div>';
      foot.hidden = true; return;
    }
    body.innerHTML = cart.items.map(function (i, k) {
      var img = i.image ? '<img class="pimg" src="' + esc(i.image.replace(/(\.\w+)(\?|$)/, '_160x160$1$2')) + '" alt="" loading="lazy">' : '<div class="ph"></div>';
      var v = i.variant_title && i.variant_title !== 'Default Title' ? '<div class="line-var">' + esc(i.variant_title) + '</div>' : '';
      var disc = i.original_line_price > i.final_line_price ? '<div class="line-disc">Ahorrás ' + money(i.original_line_price - i.final_line_price) + '</div>' : '';
      return '<div class="line">' + img + '<div><div class="line-name"><a href="' + esc(i.url) + '" style="text-decoration:none">' + esc(i.product_title) + '</a></div>' + v +
        '<div class="qty" style="margin-top:6px"><button type="button" data-line="' + (k + 1) + '" data-q="' + (i.quantity - 1) + '" aria-label="Restar"><svg class="ic" viewBox="0 0 24 24"><path d="M5 12h14"/></svg></button><output class="num">' + i.quantity + '</output><button type="button" data-line="' + (k + 1) + '" data-q="' + (i.quantity + 1) + '" aria-label="Sumar"><svg class="ic" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></button></div></div>' +
        '<div class="line-price num">' + money(i.final_line_price) + disc + '<div><button class="rm" type="button" data-line="' + (k + 1) + '" data-q="0">Quitar</button></div></div></div>';
    }).join('');
    $('[data-cart-total]', drawer).textContent = money(cart.total_price);
    $('[data-cart-disc]', drawer).innerHTML = cart.total_discount > 0 ? '<div class="disc-row"><span>Descuentos</span><span class="num">−' + money(cart.total_discount) + '</span></div>' : '';
    var prog = $('[data-cart-progress]', drawer), goal = Number(SS.envioGratis) || 0;
    if (goal > 0) {
      var left = goal - cart.total_price, pct = Math.min(100, cart.total_price / goal * 100);
      prog.innerHTML = '<div class="note">' + (left > 0 ? 'Te faltan <b>' + money(left) + '</b> para el envío gratis' : '¡Tenés envío gratis!') + '</div><div class="progress"><i style="width:' + pct + '%"></i></div>';
    } else prog.innerHTML = '';
    var wa = $('[data-cart-wa]', drawer);
    if (SS.wa) { wa.hidden = false; wa.href = 'https://wa.me/' + SS.wa + '?text=' + encodeURIComponent(orderText(cart)); }
    foot.hidden = false;
  }
  function openCart() {
    if (!drawer) { location.href = SS.routes.cart; return; }
    lastFocus = document.activeElement; drawer.hidden = false; document.body.style.overflow = 'hidden';
    var x = $('.x', drawer); if (x) x.focus();
  }
  function closeCart() { if (!drawer) return; drawer.hidden = true; document.body.style.overflow = ''; if (lastFocus) lastFocus.focus(); }
  function refresh() { return api(SS.routes.cart + '.js').then(renderCart); }
  function add(id, qty, btn) {
    if (btn) btn.classList.add('spin');
    return api(SS.routes.add + '.js', { items: [{ id: Number(id), quantity: qty || 1 }] })
      .then(refresh).then(openCart)
      .catch(function (e) { toast((e && (e.description || e.message)) || 'No se pudo agregar'); })
      .then(function () { if (btn) btn.classList.remove('spin'); });
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-add],[data-open-cart],[data-close-cart],[data-line]');
    if (!t) { if (e.target === drawer) closeCart(); return; }
    if (t.hasAttribute('data-add')) { e.preventDefault(); add(t.getAttribute('data-add'), 1, t); }
    else if (t.hasAttribute('data-open-cart')) { e.preventDefault(); refresh(); openCart(); }
    else if (t.hasAttribute('data-close-cart')) { e.preventDefault(); closeCart(); }
    else if (t.hasAttribute('data-line')) {
      var body = $('[data-cart-body]', drawer); if (body) body.classList.add('spin');
      api(SS.routes.change + '.js', { line: Number(t.getAttribute('data-line')), quantity: Math.max(0, Number(t.getAttribute('data-q'))) })
        .then(renderCart).catch(function (err) { toast((err && err.description) || 'No hay más stock'); refresh(); })
        .then(function () { if (body) body.classList.remove('spin'); });
    }
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && drawer && !drawer.hidden) closeCart(); });

  /* ---------- galerías ---------- */
  function initGal(g) {
    var track = $('.gal-track', g); if (!track) return;
    var slides = track.children, dots = $$('.gal-dots i', g), thumbs = $$('[data-thumb]', g.parentNode);
    function cur() { return Math.round(track.scrollLeft / Math.max(1, track.clientWidth)); }
    function sync() { var i = cur(); dots.forEach(function (d, k) { d.classList.toggle('on', k === i); }); thumbs.forEach(function (b, k) { b.classList.toggle('on', k === i); }); }
    function go(i) { i = Math.max(0, Math.min(slides.length - 1, i)); track.scrollTo({ left: i * track.clientWidth, behavior: 'smooth' }); }
    track.addEventListener('scroll', function () { window.requestAnimationFrame(sync); }, { passive: true });
    $$('.gal-nav', g).forEach(function (b) { b.addEventListener('click', function (e) { e.preventDefault(); go(cur() + (b.classList.contains('next') ? 1 : -1)); }); });
    thumbs.forEach(function (b, k) { b.addEventListener('click', function () { go(k); }); });
    g._go = go;
  }
  $$('.gal').forEach(initGal);

  /* ---------- producto: variantes ---------- */
  $$('[data-product-form]').forEach(function (form) {
    var data = JSON.parse($('[data-product-json]', form.parentNode).textContent);
    var idInput = $('input[name="id"]', form), btn = $('[data-submit]', form), root = form.closest('.pdp') || document;
    var qty = $('[data-qty]', form), qOut = $('output', qty);
    function selected() { return $$('fieldset[data-option]', form).map(function (f) { var c = $('input:checked', f); return c ? c.value : null; }); }
    function update() {
      var opts = selected(), v = null;
      if (opts.indexOf(null) < 0) v = data.variants.find(function (x) { return x.options.every(function (o, i) { return o === opts[i]; }); });
      $$('fieldset[data-option]', form).forEach(function (f, i) { var c = $('input:checked', f); var h = $('.opt-h b', f); if (h) h.textContent = c ? c.value : ''; });
      var err = $('[data-opt-err]', form); if (err) err.hidden = true;
      if (!v) { btn.disabled = true; btn.textContent = 'Elegí una opción'; return; }
      idInput.value = v.id;
      $$('[data-price]', root).forEach(function (e) { e.textContent = money(v.price); });
      $$('[data-compare]', root).forEach(function (e) { e.hidden = !(v.compare_at_price > v.price); e.textContent = money(v.compare_at_price); });
      btn.disabled = !v.available; btn.textContent = v.available ? 'Agregar al carrito' : 'Agotado';
      if (v.featured_image && root._gal) { var idx = data.images.indexOf(v.featured_image.src); if (idx < 0) idx = data.media.findIndex(function (m) { return m.id === (v.featured_media && v.featured_media.id); }); if (idx >= 0) root._gal(idx); }
      if (history.replaceState) history.replaceState(null, '', location.pathname + '?variant=' + v.id);
    }
    $$('fieldset[data-option] input', form).forEach(function (i) { i.addEventListener('change', update); });
    var gal = $('.gal', root); if (gal && gal._go) root._gal = gal._go;
    if (qty) qty.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var n = Math.max(1, Number(qOut.value || qOut.textContent) + (b.hasAttribute('data-inc') ? 1 : -1));
      qOut.textContent = n; qOut.value = n; $('input[name="quantity"]', form).value = n;
      $$('.tiers tr[data-cant]', root).forEach(function (tr, k, all) { tr.classList.remove('on'); });
      var rows = $$('.tiers tr[data-cant]', root).filter(function (tr) { return n >= Number(tr.getAttribute('data-cant')); });
      if (rows.length) rows[rows.length - 1].classList.add('on');
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!idInput.value) { var err = $('[data-opt-err]', form); if (err) err.hidden = false; return; }
      add(idInput.value, Number($('input[name="quantity"]', form).value) || 1, btn);
    });
    update();
  });

  /* ---------- ordenar colección ---------- */
  $$('[data-sort]').forEach(function (s) { s.addEventListener('change', function () { var u = new URL(location.href); u.searchParams.set('sort_by', s.value); location.href = u.toString(); }); });

  refresh().catch(function () { });
})();
