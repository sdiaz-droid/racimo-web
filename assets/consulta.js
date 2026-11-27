/* Formulario de consulta de precio → resellers@racimo.tech (vía FormSubmit).
   Regla de UX (Aldana, 13/11): al tocar «Enviar» SIEMPRE pasa algo visible, justo debajo del botón:
   falta un dato (cuál y por qué) · enviando · enviado · no enviado (con el motivo y qué hacer).
   Cualquier link con data-consulta="Producto" marca ese producto antes de bajar al formulario. */
(() => {
  'use strict';
  const form = document.getElementById('form');
  if (!form) return;
  const marcar = nombre => form.querySelectorAll('input[name="Productos"]').forEach(i => { if (i.value === nombre) i.checked = true; });
  document.addEventListener('click', e => { const a = e.target.closest('[data-consulta]'); if (a) marcar(a.dataset.consulta); });
  const q = new URLSearchParams(location.search).get('producto');
  if (q) marcar(q);

  const btn = form.querySelector('button[type=submit]');
  const textoBtn = btn ? btn.innerHTML : '';
  const enviar = form.querySelector('.enviar');
  // línea de estado única, debajo del botón (los avisos viejos .faltan / .error quedan ocultos)
  const linea = document.createElement('p');
  linea.className = 'estado-envio'; linea.setAttribute('role', 'status'); linea.setAttribute('aria-live', 'polite');
  (enviar || form).insertAdjacentElement(enviar ? 'afterend' : 'beforeend', linea);
  form.querySelectorAll('.faltan, .error').forEach(p => p.remove());

  const decir = (tipo, html) => { linea.dataset.tipo = tipo; linea.innerHTML = html; };
  const callar = () => { linea.dataset.tipo = ''; linea.innerHTML = ''; };
  const boton = ocupado => {
    if (!btn) return;
    if (ocupado) { btn.innerHTML = '<span class="girando" aria-hidden="true"></span>Enviando…'; btn.disabled = true; btn.setAttribute('aria-busy', 'true'); }
    else { btn.innerHTML = textoBtn; btn.disabled = false; btn.removeAttribute('aria-busy'); }
  };

  // ── validación con mensaje por campo ──
  const nombreCampo = el => {
    const l = el.closest('.campo')?.querySelector('label');
    return l ? l.childNodes[0].textContent.trim() : (el.name || 'un dato');
  };
  const motivo = el => {
    const v = el.validity;
    if (el.tagName === 'SELECT' && v.valueMissing) return 'Elige una opción.';
    if (v.valueMissing) return 'Completa este dato.';
    if (v.typeMismatch && el.type === 'email') return 'Revisa el email, por ejemplo: nombre@empresa.com';
    return el.validationMessage || 'Revisa este dato.';
  };
  const limpiarCampo = c => { c.classList.remove('falta'); c.querySelector('.msg-campo')?.remove(); };
  form.addEventListener('input', e => { const c = e.target.closest('.campo'); if (c && c.classList.contains('falta') && e.target.checkValidity()) limpiarCampo(c); });
  form.addEventListener('change', e => { const c = e.target.closest('.campo'); if (c && c.classList.contains('falta') && e.target.checkValidity()) limpiarCampo(c); });

  // ── éxito (AJAX o vuelta del envío clásico) ──
  const guardar = d => { try { sessionStorage.setItem('racimo-consulta', String(d['Nombre'] || '')); } catch (e) {} };
  function listo(datos) {
    form.style.minHeight = form.offsetHeight + 'px';
    const g = form.querySelector('.gracias');
    if (g && !g.querySelector('.ok-ic')) g.insertAdjacentHTML('afterbegin', '<span class="ok-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m6 12.5 4 4 8-9"/></svg></span>');
    const nombre = String(datos['Nombre'] || '').trim().split(' ')[0];
    const h = g && g.querySelector('h3');
    if (h && nombre) h.textContent = `¡Listo, ${nombre}! Recibimos tu consulta.`;
    callar();
    form.dataset.estado = 'ok';
    if (g) {
      g.tabIndex = -1;
      const r = g.getBoundingClientRect();
      if (r.top < 80 || r.bottom > innerHeight) g.scrollIntoView({ behavior: 'smooth', block: 'center' });
      g.focus({ preventScroll: true });
    }
  }
  // al volver con «Atrás» Chrome puede restaurar la página a mitad de un envío: se reinicia
  addEventListener('pageshow', e => { if (e.persisted && form.dataset.estado === 'enviando') { form.dataset.estado = ''; boton(false); callar(); } });

  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (form.dataset.estado === 'enviando') { decir('enviando', 'Ya estamos enviando tu consulta, espera unos segundos…'); return; }
    form.querySelectorAll('.campo.falta').forEach(limpiarCampo);

    // 1 · falta algo: cada campo dice qué le falta y la línea de estado resume cuáles
    const malos = [...form.querySelectorAll('input, select, textarea')].filter(el => el.name && el.type !== 'hidden' && !el.checkValidity());
    if (malos.length) {
      malos.forEach(el => {
        const c = el.closest('.campo'); if (!c) return;
        c.classList.add('falta');
        c.insertAdjacentHTML('beforeend', `<small class="msg-campo">${motivo(el)}</small>`);
      });
      const nombres = malos.map(nombreCampo);
      const lista = nombres.length === 1 ? nombres[0] : nombres.slice(0, -1).join(', ') + ' y ' + nombres[nombres.length - 1];
      form.dataset.estado = 'incompleto';
      decir('falta', `<b>No se envió todavía.</b> ${malos.length === 1 ? 'Falta un dato' : `Faltan ${malos.length} datos`}: ${lista}. Están marcados en rojo.`);
      malos[0].scrollIntoView({ behavior: 'smooth', block: 'center' });
      malos[0].focus({ preventScroll: true });
      return;
    }

    const fd = new FormData(form);
    // sin campo trampa: el autocompletado de Chrome lo llenaba y el envío se cortaba en silencio (13/11)
    const datos = {};
    for (const [k, v] of fd.entries()) { if (k === '_honey' || k === '_next' || k === '_captcha') continue; datos[k] = datos[k] ? datos[k] + ', ' + v : v; }

    // 2 · enviando
    boton(true);
    form.dataset.estado = 'enviando';
    decir('enviando', 'Enviando tu consulta…');
    const lento = setTimeout(() => decir('enviando', 'Enviando tu consulta… puede tardar unos segundos más.'), 4000);
    guardar(datos);
    const corte = new AbortController();
    const reloj = setTimeout(() => corte.abort(), 15000);
    try {
      // El formulario es de Nexus (data-nexus-form="<slug>"): el envío va a su endpoint
      // relativo, que el sitio reenvía a Nexus. Ahí se crea el lead en el pipeline de
      // Racimo. El captcha lo agrega el pixel de atribución (/js/track.js).
      const slug = form.dataset.nexusForm;
      if (!slug) throw Object.assign(new Error('sin-form'), { razon: 'el formulario no está conectado' });
      const q = new URLSearchParams(location.search);
      let T = null; try { T = (window.pxsolTrack && window.pxsolTrack.params) ? window.pxsolTrack.params() : null; } catch (e) {}
      const TU = (T && T.utm) || {}, TC = (T && T.click) || {};
      let J = (T && T.journey) || []; if (!J.length) J = [{ url: location.href, ref: document.referrer || '', ts: Date.now() }];
      // Los nombres de los campos del formulario de Nexus «racimo-consulta» (los define
      // su editor en /web/formularios del espacio Racimo).
      const CAMPOS = { 'Nombre': 'nombre', 'Empresa': 'empresa', 'email': 'email', 'WhatsApp': 'whatsapp', 'País': 'pais',
        'Hoteles en cartera': 'hoteles_en_cartera', 'Productos': 'que_quieres_sumar', 'Mensaje': 'algo_mas_que_quieras_contarnos', 'Página': 'pagina' };
      const data = {};
      for (const k in datos) data[CAMPOS[k] || k] = datos[k];
      const cuerpo = {
        slug, data,
        utmSource: q.get('utm_source') || TU.utm_source || undefined, utmMedium: q.get('utm_medium') || TU.utm_medium || undefined,
        utmCampaign: q.get('utm_campaign') || TU.utm_campaign || undefined, utmTerm: q.get('utm_term') || TU.utm_term || undefined,
        utmContent: q.get('utm_content') || TU.utm_content || undefined,
        gclid: q.get('gclid') || TC.gclid || undefined, fbclid: q.get('fbclid') || TC.fbclid || undefined, ttclid: q.get('ttclid') || TC.ttclid || undefined,
        conversionUrl: location.href, referrerUrl: (T && T.referrer) || document.referrer || undefined, landingUrl: (T && T.landingUrl) || location.href, journey: J
      };
      const r = await fetch('/api/web-forms/submit', {
        method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(cuerpo), signal: corte.signal
      });
      if (!r.ok) {
        const j = await r.json().catch(() => ({}));
        throw Object.assign(new Error('http'), { razon: r.status === 429 ? 'se enviaron muchas consultas seguidas desde tu conexión' : (j.error ? `el servidor respondió: «${j.error}»` : `el servidor de formularios respondió con un error (${r.status})`) });
      }
      // 3 · enviado
      listo(datos);
    } catch (err) {
      if (!navigator.onLine) {
        form.dataset.estado = 'error'; boton(false);
        decir('error', '<b>No se envió.</b> No hay conexión a internet. Revisa tu conexión y vuelve a tocar «Enviar consulta».');
        return;
      }
      const razon = err.name === 'AbortError' ? 'el servidor de formularios no respondió a tiempo' : (err.razon || 'no pudimos conectar con el servidor de formularios');
      form.dataset.estado = 'error'; boton(false);
      decir('error', `<b>No se envió:</b> ${razon}. Vuelve a intentarlo en un momento o escríbenos a <a href="mailto:resellers@racimo.tech">resellers@racimo.tech</a>.`);
    } finally { clearTimeout(reloj); clearTimeout(lento); }
  });
})();
