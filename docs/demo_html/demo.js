// NEX.IA · demostración en HTML (D-242): la aplicación real responde desde las respuestas grabadas de una empresa de demostración.
// Solo lectura: ningún registro sale del navegador. La fecha queda fija en la de la grabación para que las pantallas coincidan.
(function () {
  var FIJA = Date.parse('2026-12-21T09:00:00-05:00');
  var _D = Date;
  function D() { var a = Array.prototype.slice.call(arguments); return a.length ? new (Function.prototype.bind.apply(_D, [null].concat(a)))() : new _D(FIJA); }
  D.prototype = _D.prototype; D.now = function () { return FIJA; }; D.parse = _D.parse; D.UTC = _D.UTC;
  window.Date = D;
  var _fetch = window.fetch.bind(window);
  var mem = {};
  var ss = { get: function (k) { try { return sessionStorage.getItem(k); } catch (x) { return mem[k] || null; } },
             set: function (k, v) { try { sessionStorage.setItem(k, v); } catch (x) { mem[k] = v; } },
             del: function (k) { try { sessionStorage.removeItem(k); } catch (x) { delete mem[k]; } } };
  var qs = new URLSearchParams(location.search);
  if (qs.get('demo')) { ss.set('nexia_demo', qs.get('demo')); ss.set('nexia_token', 'demo'); try { history.replaceState(null, '', location.pathname + location.hash); } catch (x) { /* visor sin historial */ } }
  var demo = ss.get('nexia_demo') || qs.get('demo'), datos = null, cargando = null;
  function cargar() {
    if (datos) return Promise.resolve(datos);
    if (!demo) return Promise.resolve(null);
    return cargando || (cargando = _fetch('datos/' + demo + '.json').then(function (r) { return r.json(); }).then(function (d) { datos = d; return d; }));
  }
  function resp(estado, cuerpo) { return new Response(estado === 204 ? null : JSON.stringify(cuerpo), { status: estado, headers: { 'Content-Type': 'application/json' } }); }
  function clave(m, u) {
    var e = Array.from(u.searchParams.entries()).sort(function (a, b) { return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0; });
    var q = new URLSearchParams(e).toString();
    return m + ' ' + u.pathname + (q ? '?' + q : '');
  }
  var SOLO_LECTURA = { codigo: 'DEMO', mensaje: 'Esta es una demostración de solo lectura: los registros se hacen en NEX.IA con su propia empresa. Escríbanos para activarla.' };
  window.fetch = function (entrada, init) {
    init = init || {};
    var u = new URL(typeof entrada === 'string' ? entrada : entrada.url || String(entrada), location.href);
    var i = u.pathname.indexOf('/api/');
    if (i < 0) return _fetch(entrada, init);
    var ruta = u.pathname.slice(i), m = (init.method || 'GET').toUpperCase();
    var url = new URL(ruta + u.search, location.origin);
    if (ruta === '/api/auth/logout') { ss.del('nexia_demo'); ss.del('nexia_token'); setTimeout(function () { location.href = 'index.html'; }, 50); return Promise.resolve(resp(204)); }
    if (ruta === '/api/auth/login') {
      var correo = ''; try { correo = JSON.parse(init.body).correo; } catch (x) { /* sin cuerpo */ }
      var d = (window.NEXIA_DEMOS || []).filter(function (x) { return x.correo === correo; })[0];
      if (!d) return Promise.resolve(resp(401, { codigo: 'DEMO', mensaje: 'Use uno de los usuarios de la portada de la demostración.' }));
      demo = d.clave; datos = null; cargando = null; ss.set('nexia_demo', demo);
      return cargar().then(function (x) { var r = x.respuestas['POST /api/auth/login']; return resp(200, r ? r.cuerpo : { token: 'demo' }); });
    }
    if (m !== 'GET') return Promise.resolve(resp(403, SOLO_LECTURA));
    return cargar().then(function (x) {
      if (!x) { setTimeout(function () { location.href = 'index.html'; }, 50); return resp(401, { mensaje: 'Elija una empresa en la portada' }); }
      var k = clave(m, url), r = x.respuestas[k];
      if (!r) {
        var base = m + ' ' + url.pathname, alt = Object.keys(x.respuestas).filter(function (c) { return c === base || c.indexOf(base + '?') === 0; });
        if (alt.length) r = x.respuestas[alt[0]];
      }
      if (!r) return resp(404, { codigo: 'DEMO', mensaje: 'Esta consulta no está incluida en la demostración.' });
      return resp(r.estado, r.cuerpo);
    });
  };
})();
