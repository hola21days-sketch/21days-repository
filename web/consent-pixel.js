/* 21DAYS · Aviso de cookies + pixel de Meta (ID 1493946955396714).
   El pixel solo se carga si la persona pulsa «Aceptar». Si rechaza, no se carga nada.
   La elección se guarda en este navegador (localStorage «21d_cookies»: "si" | "no").
   Para volver a preguntar: cualquier enlace con data-cookies="cambiar", o window.t21.cambiar(). */
(function () {
  var PIXEL = '1493946955396714';
  var KEY = '21d_cookies';
  var lang = (document.documentElement.lang || 'es').slice(0, 2);
  var T = {
    es: { t: 'Cookies', p: 'Usamos cookies de Meta para saber qué anuncios funcionan y mostrar los nuestros a quien le pueden interesar. Solo si aceptas.', si: 'Aceptar', no: 'Rechazar', mas: 'Más información' },
    ca: { t: 'Cookies', p: 'Fem servir cookies de Meta per saber quins anuncis funcionen i mostrar els nostres a qui li poden interessar. Només si acceptes.', si: 'Acceptar', no: 'Rebutjar', mas: 'Més informació' },
    en: { t: 'Cookies', p: 'We use Meta cookies to see which ads work and to show ours to people who may be interested. Only if you accept.', si: 'Accept', no: 'Reject', mas: 'More information' }
  }[lang] || null;
  if (!T) T = { t: 'Cookies', p: 'Usamos cookies de Meta para saber qué anuncios funcionan y mostrar los nuestros a quien le pueden interesar. Solo si aceptas.', si: 'Aceptar', no: 'Rechazar', mas: 'Más información' };
  var cookiesUrl = lang === 'ca' ? '/ca/cookies/' : lang === 'en' ? '/en/cookies/' : '/cookies/';

  function get() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function set(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }

  var loaded = false, lastPath = location.pathname;
  function loadPixel() {
    if (loaded) return; loaded = true;
    !function (f, b, e, v, n, t, s) { if (f.fbq) return; n = f.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments) }; if (!f._fbq) f._fbq = n; n.push = n; n.loaded = !0; n.version = '2.0'; n.queue = []; t = b.createElement(e); t.async = !0; t.src = v; s = b.getElementsByTagName(e)[0]; s.parentNode.insertBefore(t, s) }(window, document, 'script', 'https://connect.facebook.net/en_US/fbevents.js');
    window.fbq('init', PIXEL);
    window.fbq('track', 'PageView');
    lastPath = location.pathname;
  }
  function on() { return loaded && typeof window.fbq === 'function'; }

  // La web cambia de página sin recargar: contamos cada cambio como una visita nueva.
  function navigated() { if (on() && location.pathname !== lastPath) { lastPath = location.pathname; window.fbq('track', 'PageView'); } }
  var ps = history.pushState;
  history.pushState = function () { var r = ps.apply(this, arguments); setTimeout(navigated, 0); return r; };
  addEventListener('popstate', function () { setTimeout(navigated, 0); });

  // Banner
  var box = null;
  function hide() { if (box) { box.remove(); box = null; } }
  function show() {
    if (box) return;
    box = document.createElement('div');
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', T.t);
    box.style.cssText = 'position:fixed;left:16px;right:16px;bottom:calc(16px + env(safe-area-inset-bottom));z-index:2147483000;max-width:440px;margin-left:auto;background:#151515;color:#fff;border-radius:18px;padding:18px 18px 16px;font:14px/1.45 Inter,system-ui,-apple-system,sans-serif;box-shadow:0 12px 40px rgba(0,0,0,.28)';
    box.innerHTML = '<p style="margin:0 0 4px;font-weight:700">' + T.t + '</p><p style="margin:0 0 14px;color:#d6d6d6">' + T.p + ' <a href="' + cookiesUrl + '" style="color:#CCFF00;text-decoration:underline">' + T.mas + '</a></p>' +
      '<div style="display:flex;gap:10px"><button type="button" data-c="no" style="flex:1;padding:11px 12px;border-radius:999px;border:1px solid #fff;background:transparent;color:#fff;font:600 14px Inter,system-ui,sans-serif;cursor:pointer">' + T.no + '</button>' +
      '<button type="button" data-c="si" style="flex:1;padding:11px 12px;border-radius:999px;border:1px solid #CCFF00;background:#CCFF00;color:#151515;font:600 14px Inter,system-ui,sans-serif;cursor:pointer">' + T.si + '</button></div>';
    box.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-c]'); if (!b) return;
      var v = b.getAttribute('data-c'); set(v); hide();
      if (v === 'si') loadPixel(); else if (loaded) location.reload();
    });
    (document.body || document.documentElement).appendChild(box);
  }

  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('[data-cookies="cambiar"]');
    if (a) { e.preventDefault(); show(); }
  });

  window.t21 = {
    cambiar: show,
    // Se llama al enviar el formulario de /encajamos/.
    lead: function (d) {
      if (!on()) return;
      var ok = d && d.cualificado === 'SÍ';
      var id = 'lead-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8);
      window.fbq('track', 'Lead', { content_name: 'Formulario encajamos', content_category: ok ? 'cualificado' : 'no cualificado', status: ok ? 'cualificado' : 'no_cualificado' }, { eventID: id });
      if (ok) window.fbq('trackCustom', 'LeadCualificado', { sector: d.sector || '', zona: d.zona || '', facturacion: d.facturacion || '', presupuesto: d.presupuesto || '' }, { eventID: id + '-q' });
    }
  };

  function start() { var v = get(); if (v === 'si') loadPixel(); else if (v !== 'no') show(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
