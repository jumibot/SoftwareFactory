/* Esquemas de red, de infraestructura y de sistemas de información (skill diagramas, tarea 550; decisión 572).
   El único motor de colocación y trazado: la página lo ejecuta al cargar y cada vez que se pliega o despliega algo.
   Python solo lee la descripción, la valida y la incrusta (scripts/esquemas.py), sin coordenadas.
   - colocar(datos): pone cada caja (regiones con su frontera, zonas, nodos, equipos sobre la frontera o el borde de una
     zona, la NAT con sus casillas, segmentos y las piezas de la vista de flujo) por una regla general.
   - Figura: dibuja, pliega cualquier caja a su icono y traza las flechas con las trece reglas generales (abajo, «Flechas»).
   - geometria(): lo dibujado, para los detectores de comprobar_diagramas.py y para las pruebas.
   Sin dependencias; en Node (pruebas), con un documento falso: sfEsquemas.usarDocumento(doc). */
(function (raiz) {
  "use strict";
  var DOC = typeof document !== "undefined" ? document : null;
  var NS = "http://www.w3.org/2000/svg";
  var MONO = "ui-monospace,Consolas,monospace";
  var ROT = "color-mix(in srgb,var(--texto-tenue) 55%,var(--texto))";
  var ZONA = "color-mix(in srgb,var(--texto-tenue) 75%,var(--borde))";
  var PL = "var(--primario-linea,var(--primario))", PT = "var(--primario-texto,var(--primario))";
  var CAJA = {
    normal: "fill:var(--pagina);stroke:var(--texto-suave);stroke-width:1.2",
    ext: "fill:var(--pagina);stroke:var(--texto-tenue);stroke-width:1.2",
    prev: "fill:var(--pagina);stroke:var(--texto-tenue);stroke-width:1.2;stroke-dasharray:4 3",
    foco: "fill:color-mix(in srgb,var(--fondo) 55%,var(--pagina));stroke:" + PL + ";stroke-width:2",
    func: "fill:color-mix(in srgb,var(--fondo) 55%,var(--pagina));stroke:" + PL + ";stroke-width:1.6;stroke-dasharray:6 4"
  };
  var FLECHA = {
    g: ["fill:none;stroke:var(--texto-suave);stroke-width:1.2", "g"],
    p: ["fill:none;stroke:" + PL + ";stroke-width:1.6", "p"],
    nv: ["fill:none;stroke:var(--texto-tenue);stroke-width:1.2;stroke-dasharray:5 4", "t"],
    l: ["fill:none;stroke:var(--texto-suave);stroke-width:1.4", null],
    lnv: ["fill:none;stroke:var(--texto-tenue);stroke-width:1.4;stroke-dasharray:5 4", null],
    f: ["fill:none;stroke:var(--texto-suave);stroke-width:1.6", "g"],
    fp: ["fill:none;stroke:" + PL + ";stroke-width:2", "p"]
  };
  var RANGO = { p: 0, fp: 0, g: 1, f: 1, l: 1, nv: 2, lnv: 2 };
  var T_NOMBRE = "font-family:var(--fuente-texto);font-size:14px;font-weight:650;fill:var(--texto)";
  var T_DET = "font-family:var(--fuente-texto);font-size:10.5px;fill:var(--texto-suave)";
  var T_LIN = "font-family:" + MONO + ";font-size:10px;fill:var(--texto-suave)";
  var T_ETQ = "font-family:" + MONO + ";font-size:9.5px;fill:var(--texto-suave)";
  var T_ZONA = "font-family:" + MONO + ";font-size:9.5px;font-weight:600;fill:" + ROT;
  var T_PIEZA = "font-family:var(--fuente-texto);font-size:13.5px;font-weight:650;fill:var(--texto)";
  var T_LLANO = "font-family:var(--fuente-texto);font-size:12px;fill:var(--texto-suave)";
  var T_NOTA = "font-family:var(--fuente-texto);font-size:10.5px;font-style:italic;fill:var(--texto-suave)";
  var NUBE = "M7.5 18.5h9.5a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7 10a4.25 4.25 0 0 0 .5 8.5z";
  // Plegado: icono de 40 (≥ 32 px a 375), nombre como un nodo y, como mucho, una línea con el dato clave.
  var IC = 40, NOMBRE_Y = 17, DATO_Y = 15;
  // Separación de la red plegada con lo de arriba y lo de abajo: cada flecha conserva unos 24 px de trazo.
  var SEP_ARRIBA = 38, SEP_ABAJO = 36;
  // Flechas (570, decisión 591): FUERA, del borde de una zona al carril de lo que sale por su lateral; CARRIL, entre dos
  // carriles; MIN_SEP, entre dos puntos de un mismo lado; PUNTA, del último codo al borde de la caja (8 de curva, 16 de
  // recta a la vista y 8 de punta); SALIDA, de la caja al primer codo.
  var FUERA = 20, CARRIL = 14, MIN_SEP = 14, PUNTA = 32, SALIDA = 20;

  function el(tag, at, padre) {
    var e = DOC.createElementNS(NS, tag);
    for (var k in at) if (at[k] !== undefined && at[k] !== null) e.setAttribute(k, at[k]);
    if (padre) padre.appendChild(e);
    return e;
  }
  function texto(padre, x, y, t, estilo, anchor) {
    var e = el("text", { x: x, y: y, style: estilo, "text-anchor": anchor || null }, padre);
    e.textContent = t;
    return e;
  }
  function icono(padre, nombre, x, y, s, color) {
    return el("use", { href: "#i-" + nombre, x: x, y: y, width: s, height: s, style: "color:" + color }, padre);
  }
  function nube(padre, x, y, w, h, estilo) {
    var sx = w / 17.75, sy = h / 14;
    return el("path", { d: NUBE, transform: "translate(" + (x - 3.25 * sx) + "," + (y - 4.5 * sy) + ") scale(" + sx + "," + sy + ")",
      style: estilo + ";vector-effect:non-scaling-stroke" }, padre);
  }
  function anchoTexto(t, estilo) {
    if (estilo === T_NOMBRE) return t.length * 7.7;
    if (estilo === T_PIEZA) return t.length * 7.4;
    if (estilo === T_LLANO) return t.length * 6.3;
    if (estilo === T_DET) return t.length * 5.7;
    return t.length * 5.9;
  }
  function marca(padre, x, y) {
    el("circle", { cx: x, cy: y, r: 6.5, style: "fill:var(--pagina);stroke:var(--texto-suave);stroke-width:1.1" }, padre);
    el("path", { d: "M" + (x - 3.5) + "," + y + " H" + (x + 3.5) + " M" + x + "," + (y - 3.5) + " V" + (y + 3.5), style: "stroke:var(--texto-suave);stroke-width:1.3" }, padre);
  }
  function circulo(g, cx, cy) {
    el("circle", { cx: cx, cy: cy, r: 6, style: "fill:var(--pagina);stroke:var(--texto-suave);stroke-width:1" }, g);
    el("path", { d: "M" + (cx - 3) + "," + cy + " H" + (cx + 3), style: "stroke:var(--texto-suave);stroke-width:1.2" }, g);
  }
  function solapa(a, b) { return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h; }
  function inflar(r, m) { return { x: r.x - m, y: r.y - m, w: r.w + 2 * m, h: r.h + 2 * m }; }

  // Montículo binario para la búsqueda de caminos.
  function Monticulo() { this.a = []; }
  Monticulo.prototype.meter = function (k, v) {
    var a = this.a; a.push([k, v]); var i = a.length - 1;
    while (i > 0) { var p = (i - 1) >> 1; if (a[p][0] <= a[i][0]) break; var t = a[p]; a[p] = a[i]; a[i] = t; i = p; }
  };
  Monticulo.prototype.sacar = function () {
    var a = this.a, r = a[0], u = a.pop();
    if (a.length) {
      a[0] = u; var i = 0;
      for (;;) {
        var l = 2 * i + 1, d = l + 1, m = i;
        if (l < a.length && a[l][0] < a[m][0]) m = l;
        if (d < a.length && a[d][0] < a[m][0]) m = d;
        if (m === i) break;
        var t = a[m]; a[m] = a[i]; a[i] = t; i = m;
      }
    }
    return r;
  };
  var DIRS = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  function dirDe(dx, dy) { return dx > 0 ? 0 : dy > 0 ? 1 : dx < 0 ? 2 : 3; }

  // ── Colocación: una regla general para cualquier esquema; los datos no llevan coordenadas ──
  // De arriba abajo, en el orden en que se escriben (las regiones, de fuera adentro); lo que une una flecha va en filas
  // distintas y lo demás puede compartir fila. Cada cosa, en la columna que deja más rectas sus flechas.
  var ANCHO = 400, PAD = 12, CABEZA = 28, HUECO_FILA = 32, HUECO_COL = 16, MAX_COL = 3;
  function anchoCaja(c) {
    if (c.tipo === "equipo") {
      return Math.max(160, 48 + anchoTexto(c.nombre, T_ETQ), 48 + (c.reglas ? anchoTexto(c.reglas, T_ETQ) : 0),
        48 + (c.nota ? anchoTexto(c.nota, T_DET) : 0)) + 24;
    }
    if (c.tipo === "nube") return 140;
    if (c.lineas) {
      var lw = 0;
      c.lineas.forEach(function (l) { lw = Math.max(lw, (l[0] + " " + l[1]).length * 6); });
      return Math.max(140, 38 + anchoTexto(c.nombre, T_NOMBRE) + 24, 24 + lw);
    }
    return Math.max(140, 38 + Math.max(anchoTexto(c.nombre, T_NOMBRE), c.detalle ? (c.mono ? c.detalle.length * 6 : anchoTexto(c.detalle, T_DET)) : 0) + 24);
  }
  function altoCaja(c) {
    if (c.tipo === "equipo") return c.nota ? 58 : c.reglas ? 50 : 44;
    if (c.tipo === "nube") return 60;
    if (c.lineas) return 44 + 16 * c.lineas.length;
    return c.detalle ? 48 : 40;
  }
  // Las casillas de una NAT: sus reenvíos a los dos lados de la casilla con su icono y su nombre.
  function celdas(c, x0, x1) {
    var r = c.reenvios || [], izq = r.slice(0, Math.ceil(r.length / 2)), der = r.slice(izq.length);
    var nom = (c.nombreDato || c.nombre).toUpperCase(), mid = 20 + anchoTexto(nom, T_ETQ) + 24, cx = (x0 + x1) / 2, l = [];
    if (!r.length) return [{ x1: x0, x2: x1, t: nom, icono: c.icono }];
    if (!der.length) { cx = x1 - mid / 2; }
    var a = cx - mid / 2, b = cx + mid / 2;
    izq.forEach(function (e, i) { l.push({ x1: x0 + (a - x0) * i / izq.length, x2: x0 + (a - x0) * (i + 1) / izq.length, t: e.t, nuevo: e.nuevo }); });
    l.push({ x1: a, x2: b, t: nom, icono: c.icono });
    der.forEach(function (e, i) { l.push({ x1: b + (x1 - b) * i / der.length, x2: b + (x1 - b) * (i + 1) / der.length, t: e.t, nuevo: e.nuevo }); });
    return l;
  }
  // Dos pasadas: la segunda alinea cada caja con lo que une aunque esté más abajo.
  function colocar(d) {
    var uno = colocarPasada(d, null), previo = {};
    uno.cajas.forEach(function (c) { previo[c.id] = c; });
    return colocarPasada(d, previo);
  }
  function colocarPasada(d, previo) {
    var cajas = {}, lista = [], orden = {}, n = 0;
    d.cajas.forEach(function (c0) {
      var c = JSON.parse(JSON.stringify(c0));
      if (c.tipo === "region" || c.tipo === "zona") c.contiene = c.contiene || [];
      if (c.tipo === "nat") {
        if (c.frontera) c.tipo = "puerta";
        else { c.tipo = "equipo"; c.reglas = c.reglas || (c.reenvios || []).map(function (e) { return e.t; }).join(" · "); }
      }
      if (c.tipo === "equipo" || c.tipo === "puerta" || c.tipo === "zona" || c.tipo === "region" || c.tipo === "segmento") {
        c.nombreDato = c.nombre; c.nombre = c.rotulo || c.nombre.toUpperCase();
      }
      if (c.tipo === "zona" && c.discontinua) c.trazo = "disc";
      if (c.tipo !== "region" && c.tipo !== "nube" && c.tipo !== "pieza") c.plegable = true;
      if (c.tipo === "pieza") { c.texto = c.detalle; c.foco = c.estilo === "foco"; c.padre = null; }
      if (c.estilo === "func" && c.tipo === "equipo") c.estilo = "func";
      cajas[c.id] = c; lista.push(c);
      if (c.tipo !== "region" && c.tipo !== "zona") orden[c.id] = n++;
    });
    var flechas = d.flechas.map(function (f) { return { de: f.de, a: f.a, tipo: f.tipo, t: f.etq || null, llano: !!f.llano }; });
    var hijos = {};
    lista.forEach(function (c) { (c.contiene || []).forEach(function (h) { hijos[c.id] = hijos[c.id] || []; hijos[c.id].push(h); }); });
    function clave(id) {
      var c = cajas[id];
      if (orden[id] !== undefined) return orden[id];
      var m = 1e9;
      (hijos[id] || []).forEach(function (h) { m = Math.min(m, clave(h)); });
      return m;
    }
    function dentro(id, cont) { var c = cajas[id]; while (c) { if (c.id === cont) return true; c = cajas[c.padre]; } return false; }
    function centro(c) { return c.x + c.w / 2; }
    // En la segunda pasada, lo que aún no está colocado cuenta donde quedó en la primera.
    function colocado(id) {
      var c = cajas[id];
      if (c && c.x !== undefined && c.tipo !== "region") return c;
      return previo && previo[id] && previo[id].tipo !== "region" ? previo[id] : null;
    }
    // El centro de lo que ya está colocado y se une con id (o con algo de dentro de id).
    function baricentro(id) {
      var xs = [];
      flechas.forEach(function (f) {
        var otro = dentro(f.de, id) && !dentro(f.a, id) ? f.a : dentro(f.a, id) && !dentro(f.de, id) ? f.de : null;
        var o = otro && colocado(otro);
        if (!o) return;
        if (o.tipo === "puerta") { var cel = celdaDe(o, f); xs.push((cel.x1 + cel.x2) / 2); } else xs.push(centro(o));
      });
      if (!xs.length) return null;
      xs.sort(function (a, b) { return a - b; });
      var m = Math.floor((xs.length - 1) / 2);
      return xs.length % 2 ? xs[m] : (xs[m] + xs[m + 1]) / 2;
    }
    var montados = {};
    lista.forEach(function (c) { if (c.sobre) (montados[c.sobre] = montados[c.sobre] || []).push(c); });
    // Las filas de un contenedor: en el orden de los datos; lo que une una flecha, una fila más abajo.
    function filas(ids) {
      ids.sort(function (a, b) { return clave(a) - clave(b); });
      var rango = {}, prev = 0;
      ids.forEach(function (id) {
        var r = prev;
        flechas.forEach(function (f) {
          ids.forEach(function (o) {
            if (o === id || rango[o] === undefined) return;
            if ((dentro(f.de, o) && dentro(f.a, id)) || (dentro(f.a, o) && dentro(f.de, id))) r = Math.max(r, rango[o] + 1);
          });
        });
        rango[id] = r; prev = r;
      });
      var grupos = [];
      ids.forEach(function (id) { (grupos[rango[id]] = grupos[rango[id]] || []).push(id); });
      return grupos.filter(Boolean);
    }
    // El rótulo de una zona o una región, donde no corte las flechas que entran a su primera fila: a la izquierda si
    // puede; si no, en el hueco más ancho entre los ejes de lo que entra, o a la derecha.
    function sitioRotulo(x0, x1, w, xs) {
      var libre = function (x) { return x >= x0 && x + w <= x1 && !xs.some(function (v) { return v > x - 10 && v < x + w + 10; }); };
      if (libre(x0)) return x0;
      var cands = xs.slice().sort(function (a, b) { return a - b; }).map(function (v) { return v + 12; }).concat([x1 - w]);
      for (var i = 0; i < cands.length; i++) if (libre(cands[i])) return cands[i];
      return x0;
    }
    function ejesPrimeraFila(ids) {
      var y0 = 1e9, xs = [];
      ids.forEach(function (id) { var c = cajas[id]; if (c.y !== undefined) y0 = Math.min(y0, c.y); });
      ids.forEach(function (id) {
        var c = cajas[id];
        if (c.y === undefined || c.y > y0 + 4) return;
        if (c.tipo === "zona" || c.tipo === "segmento") return;
        xs.push(c.x + c.w / 2);
      });
      return xs;
    }
    function ancha(c) { return c.tipo === "zona" || c.tipo === "segmento" || c.tipo === "equipo" && anchoCaja(c) > 200; }
    // Coloca los hijos de un contenedor desde y, en [x, x + W]; devuelve dónde acaban.
    function bloque(ids, x, W, y) {
      if (!ids.length) return y;
      var fs = [];
      filas(ids).forEach(function (g) {
        if (g.some(function (id) { return ancha(cajas[id]); })) g.forEach(function (id) { fs.push([id]); });
        else for (var i = 0; i < g.length; i += MAX_COL) fs.push(g.slice(i, i + MAX_COL));
      });
      // Columnas del contenedor: tantas como la fila más llena, si caben.
      var nc = 1;
      fs.forEach(function (f) { if (!ancha(cajas[f[0]])) nc = Math.max(nc, f.length); });
      var necesita = 0;
      fs.forEach(function (f) { if (!ancha(cajas[f[0]])) f.forEach(function (id) { necesita = Math.max(necesita, anchoCaja(cajas[id])); }); });
      while (nc > 1 && (W - (nc - 1) * HUECO_COL) / nc < Math.min(necesita, 150)) nc--;
      var CW = (W - (nc - 1) * HUECO_COL) / nc;
      var resto = [];
      fs.forEach(function (f) {
        if (f.length > nc) { for (var i = 0; i < f.length; i += nc) resto.push(f.slice(i, i + nc)); } else resto.push(f);
      });
      resto.forEach(function (f, i) {
        if (i) y += HUECO_FILA;
        var c0 = cajas[f[0]], alto = 0;
        if (ancha(c0)) {
          alto = colocarAncha(c0, x, W, y);
        } else {
          // Cada una, en la columna libre más cerca de lo que ya está colocado y se une con ella.
          var libres = [], k;
          for (k = 0; k < nc; k++) libres.push(k);
          var pref = f.map(function (id, j) { var b = baricentro(id); return { id: id, b: b, j: j }; });
          pref.sort(function (a, b) { return (a.b === null) - (b.b === null) || (a.b || 0) - (b.b || 0) || a.j - b.j; });
          var asign = {};
          pref.forEach(function (p) {
            var mejor = libres[0];
            if (p.b !== null) libres.forEach(function (k2) { if (Math.abs(x + k2 * (CW + HUECO_COL) + CW / 2 - p.b) < Math.abs(x + mejor * (CW + HUECO_COL) + CW / 2 - p.b)) mejor = k2; });
            asign[p.id] = mejor; libres.splice(libres.indexOf(mejor), 1);
          });
          // Una sola en la fila, sin columnas: se alinea con lo que une.
          f.forEach(function (id) {
            var c = cajas[id], w = Math.min(CW, Math.max(anchoCaja(c), Math.min(CW, 150))), cx = x + asign[id] * (CW + HUECO_COL) + CW / 2;
            var b = baricentro(id);
            if (f.length === 1 && b !== null && nc === 1) cx = Math.max(x + w / 2, Math.min(x + W - w / 2, b));
            c.w = Math.round(w); c.h = altoCaja(c); c.x = Math.round(cx - c.w / 2); c.y = y;
            alto = Math.max(alto, c.h);
          });
        }
        y += alto;
      });
      return y;
    }
    function colocarAncha(c, x, W, y) {
      if (c.tipo === "segmento") { c.x = x + 12; c.w = W - 24; c.y = y + 24; c.h = 0; c.etq = [c.x, y + 4]; return 28; }
      if (c.tipo === "equipo") {
        c.w = Math.min(W, anchoCaja(c)); c.h = altoCaja(c); c.y = y;
        var b = baricentro(c.id); c.x = Math.round(b === null ? x + (W - c.w) / 2 : Math.max(x, Math.min(x + W - c.w, b - c.w / 2)));
        c.etq = [c.x + 12, 0];
        return c.h;
      }
      // Una zona: su cabecera, lo de dentro y, si lo lleva, el equipo montado en su borde de abajo.
      c.x = x; c.w = W; c.y = y; c.etq = [x + 10, y + 9];
      var fin = bloque((hijos[c.id] || []).slice(), x + PAD, W - 2 * PAD, y + CABEZA + 8);
      c.etq = [sitioRotulo(x + 10, x + W - 10, 30 + c.nombre.length * 5.9, ejesPrimeraFila(hijos[c.id] || [])), y + 9];
      var alto = fin + 16 - y, m = montados[c.id];
      if (m) {
        var ym = fin + 16;
        m.forEach(function (e) { e.w = Math.min(W - 24, anchoCaja(e)); e.h = altoCaja(e); e.y = ym; e.x = Math.round(x + (W - e.w) / 2); e.etq = [e.x + 12, 0]; });
        var hm = Math.max.apply(null, m.map(function (e) { return e.h; }));
        alto = ym + hm / 2 - y;
        c.extraAbajo = hm / 2;
      }
      c.h = alto;
      return alto + (c.extraAbajo || 0);
    }
    var regiones = lista.filter(function (c) { return c.tipo === "region"; });
    var sueltos = lista.filter(function (c) { return !c.padre && c.tipo !== "region" && !c.frontera && !c.sobre; }).map(function (c) { return c.id; });
    var y = 8;
    if (d.vista === "flujo") {
      y = colocarFlujo(lista, flechas);
    } else if (regiones.length) {
      y = 0;
      regiones.forEach(function (r, i) {
        r.x = 0; r.w = ANCHO; r.tono = i % 2 === 0 ? 1 : 0;
        if (i === 0) r.y = 0;
        // Su rótulo, debajo de los equipos de la frontera de arriba si la tapan.
        var arriba = lista.filter(function (e) { return e.frontera && e.frontera[1] === r.id; });
        // Su rótulo, a la izquierda; si la región está vacía, a la derecha, fuera del eje de lo que la cruza; debajo de
        // los equipos de la frontera de arriba si lo tapan.
        var wr = 30 + r.nombre.length * 5.9, ex = r.contiene.length ? 12 : ANCHO - 12 - wr, ey = r.y + 8, bajo = r.y;
        arriba.forEach(function (e) { if (e.x < ex + wr && e.x + e.w > ex) bajo = Math.max(bajo, e.y + e.h); });
        if (bajo > r.y) ey = bajo + 6;
        r.etq = [ex, ey];
        // Bajo el rótulo, un carril libre para lo que sube a los equipos de la frontera de arriba.
        var ini = Math.max(ey + (arriba.length ? 40 : 24), arriba.reduce(function (m, e) { return Math.max(m, e.y + e.h + 16); }, 0));
        var fin = bloque(r.contiene.slice(), PAD, ANCHO - 2 * PAD, ini);
        if (arriba.length && r.contiene.length) {
          var ejes = ejesPrimeraFila(r.contiene);
          arriba.forEach(function (e) { (e.celdas || [{ x1: e.x, x2: e.x + e.w }]).forEach(function (cel) { if (!cel.icono) ejes.push((cel.x1 + cel.x2) / 2); }); });
          r.etq = [sitioRotulo(12, ANCHO - 12, wr, ejes), ey];
        }
        if (!r.contiene.length) fin = ey + 16;
        var abajo = lista.filter(function (e) { return e.frontera && e.frontera[0] === r.id; });
        var sig = regiones[i + 1];
        if (!sig) { r.h = fin + 16 - r.y; return; }
        var ye = fin + 16, hm = 0;
        abajo.forEach(function (e) {
          e.h = e.tipo === "puerta" ? 32 : altoCaja(e); hm = Math.max(hm, e.h); e.y = ye;
          if (e.tipo === "puerta") { e.x = 24; e.w = ANCHO - 48; }
          else { e.w = anchoCaja(e); var b = baricentro(e.id); e.x = Math.round(b === null ? (ANCHO - e.w) / 2 : Math.max(PAD, Math.min(ANCHO - PAD - e.w, b - e.w / 2))); e.etq = [e.x + 12, 0]; }
        });
        abajo.forEach(function (e) { e.y = ye + (hm - e.h) / 2; if (e.tipo === "puerta") e.celdas = celdas(e, e.x, e.x + e.w); });
        // Los de la misma frontera, sin pisarse: de izquierda a derecha, separados.
        abajo.sort(function (a, b) { return a.x - b.x; });
        for (var j = 1; j < abajo.length; j++) if (abajo[j].x < abajo[j - 1].x + abajo[j - 1].w + HUECO_COL) abajo[j].x = abajo[j - 1].x + abajo[j - 1].w + HUECO_COL;
        var frontera = abajo.length ? ye + hm / 2 : fin + 16;
        r.h = frontera - r.y; sig.y = frontera;
      });
      var ult = regiones[regiones.length - 1];
      y = ult.y + ult.h;
      if (sueltos.length) y = bloque(sueltos, PAD, ANCHO - 2 * PAD, y + 16) + 8;
    } else {
      y = bloque(sueltos, PAD, ANCHO - 2 * PAD, 16) + 16;
    }
    lista.forEach(function (c) { if (c.tipo === "equipo" && !c.etq) c.etq = [c.x + 12, 0]; });
    return { id: d.id || "esq", alto: Math.round(y), cajas: lista, flechas: flechas, leyenda: d.leyenda || [] };
  }
  // La vista de flujo: el camino principal en una columna, con su texto a la izquierda, y lo demás a su derecha.
  function colocarFlujo(lista, flechas) {
    var ids = lista.map(function (c) { return c.id; }), cajas = {};
    lista.forEach(function (c) { cajas[c.id] = c; });
    var cadena = [ids[0]], visto = {}; visto[ids[0]] = 1;
    for (;;) {
      var u = cadena[cadena.length - 1], sig = null;
      flechas.forEach(function (f) { if (!sig && f.de === u && f.tipo === "fp" && !visto[f.a]) sig = f.a; });
      if (!sig) break;
      cadena.push(sig); visto[sig] = 1;
    }
    var fila = {}, y = 16, PASO = 104;
    cadena.forEach(function (id, i) { var c = cajas[id]; c.x = 160; c.y = y + i * PASO; c.w = c.h = 40; c.lado = "izq"; fila[i] = 1; });
    var n = cadena.length;
    ids.forEach(function (id) {
      if (visto[id]) return;
      var c = cajas[id], ancla = -1;
      flechas.forEach(function (f) { var o = f.de === id ? f.a : f.a === id ? f.de : null; if (o && cadena.indexOf(o) >= 0 && ancla < 0) ancla = cadena.indexOf(o); });
      var k = ancla;
      while (k >= 0 && fila[k] === 2) k++;
      if (k < 0) { k = n++; c.x = 160; c.lado = "izq"; } else { c.x = 290; c.lado = "abajo"; }
      fila[k] = 2;
      c.y = y + k * PASO; c.w = c.h = 40;
    });
    return y + (n - 1) * PASO + 40 + 48;
  }
  // La casilla de una NAT por la que pasa una flecha: la nueva, si la flecha es nueva; si no, la primera ya existente.
  function celdaDe(c, f) {
    var l = c.celdas || [], nueva = f.tipo === "nv" || f.tipo === "lnv";
    for (var i = 0; i < l.length; i++) if (!l[i].icono && !!l[i].nuevo === nueva) return l[i];
    for (i = 0; i < l.length; i++) if (l[i].icono) return l[i];
    return { x1: c.x, x2: c.x + c.w };
  }

  function Figura(fig) {
    this.fig = fig;
    this.datos = JSON.parse(fig.querySelector("script.esq-spec").textContent);
    this.spec = colocar(this.datos);
    this.svg = fig.querySelector("svg.esq-svg");
    this.cajas = {};
    var s = this.spec, self = this;
    s.cajas.forEach(function (c) { self.cajas[c.id] = c; });
    var regiones = s.cajas.filter(function (c) { return c.tipo === "region"; });
    this.fronteras = regiones.filter(function (c) { return c.frontera; }).map(function (c) { return c.y; });
    // Solo se pliega la región que contiene algo: la marca «+» va en lo que se despliega.
    regiones.forEach(function (r) { r.plegable = s.cajas.some(function (c) { return c.padre === r.id; }); });
    this.plegadas = {};
    var inicial = fig.getAttribute("data-inicial") || "desplegado";
    s.cajas.forEach(function (c) { if (c.plegable && inicial === "plegado") self.plegadas[c.id] = true; });
    s.cajas.forEach(function (c) { if (c.plegable && c.plegada) self.plegadas[c.id] = true; });
    (fig.getAttribute("data-plegar") || "").split(/\s+/).forEach(function (id) { if (self.cajas[id] && self.cajas[id].plegable) self.plegadas[id] = true; });
    Array.prototype.forEach.call(fig.querySelectorAll("[data-esq-accion]"), function (b) {
      b.addEventListener("click", function () { self.todas(b.getAttribute("data-esq-accion") === "plegar"); });
    });
    // A los lados, el sitio de los carriles de fuera: el de la figura desplegada, para que plegar no cambie la escala.
    this.lados = [0, 0];
    var pl = this.plegadas;
    this.plegadas = {}; this.dibujar(); this.abrirLados(); this.lados = this.ladosUsados;
    if (Object.keys(pl).length) { this.plegadas = pl; this.dibujar(); }
  }
  // Lo que le falta a una flecha que sale y llega de lado para girar lejos de las dos cajas.
  function faltaDeLado(p) {
    var u = p.length - 1;
    if (u < 3 || p[0][1] !== p[1][1] || p[u][1] !== p[u - 1][1]) return 0;
    return Math.max(0, SALIDA - Math.abs(p[1][0] - p[0][0])) + Math.max(0, PUNTA - Math.abs(p[u][0] - p[u - 1][0]));
  }
  // Si una flecha gira pegada a sus cajas porque entre las dos columnas no hay hueco, sus cajas se apartan: primero
  // corriéndose hacia los bordes de su contenedor y luego estrechándose, sin recortar su texto. Una vez, con todo
  // desplegado: así plegar no mueve nada más.
  Figura.prototype.abrirLados = function () {
    var self = this, s = this.spec, antes = s.cajas.map(function (c) { return [c, c.x, c.w]; }), cambia = false;
    var total = function () { return self.trazos.reduce(function (t, p) { return t + faltaDeLado(p); }, 0); }, t0 = total();
    if (!t0) return;
    this.trazos.forEach(function (p, i) {
      if (!faltaDeLado(p)) return;
      var a = self.cajas[self.extremos[i][0]], b = self.cajas[self.extremos[i][1]], l = a.x < b.x ? a : b, d = l === a ? b : a;
      if (a.tipo !== "nodo" || b.tipo !== "nodo" || l.x + l.w >= d.x) return;
      [[l, -1], [d, 1]].forEach(function (it) {
        var c = it[0], sg = it[1], falta = SALIDA + PUNTA - (d.x - l.x - l.w), cont = self.cajas[c.padre] || { x: 0, w: ANCHO };
        if (falta <= 0) return;
        var tope = sg < 0 ? cont.x + PAD : cont.x + cont.w - PAD;
        s.cajas.forEach(function (o) {
          if (o === c || o.y >= c.y + c.h || o.y + o.h <= c.y || o.tipo === "zona" || o.tipo === "region") return;
          if (sg < 0 && o.x < c.x) tope = Math.max(tope, o.x + o.w + HUECO_COL);
          if (sg > 0 && o.x > c.x) tope = Math.min(tope, o.x - HUECO_COL);
        });
        var corre = Math.min(falta, Math.max(0, sg < 0 ? c.x - tope : tope - c.x - c.w));
        c.x += sg * corre; falta -= corre;
        var menos = Math.min(falta, Math.max(0, c.w - Math.ceil(anchoCaja(c))));
        if (sg > 0) c.x += menos;
        c.w -= menos;
        cambia = cambia || corre + menos > 0;
      });
    });
    if (!cambia) return;
    this.dibujar();
    if (total() < t0) return;
    antes.forEach(function (a) { a[0].x = a[1]; a[0].w = a[2]; });
    this.dibujar();
  };
  Figura.prototype.ancestros = function (id) {
    var r = [], c = this.cajas[id];
    while (c && c.padre) { r.push(c.padre); c = this.cajas[c.padre]; }
    return r;
  };
  Figura.prototype.visible = function (id) {
    var an = this.ancestros(id), v = id;
    for (var i = 0; i < an.length; i++) if (this.plegadas[an[i]]) v = an[i];
    return v;
  };
  Figura.prototype.oculta = function (id) { return this.visible(id) !== id; };
  // La línea que cruza un equipo: una frontera de red o, si lo dice la ficha, el borde de una zona.
  Figura.prototype.lineaDe = function (c) {
    if (c.tipo !== "equipo" && c.tipo !== "puerta") return undefined;
    var f = this.fronteras.filter(function (f) { return c.y < f && c.y + c.h > f; })[0];
    if (f === undefined && c.sobre) f = c.y + c.h / 2;
    return f;
  };
  Figura.prototype.etiquetas = function (c) {
    var p = c.plegado || [c.nombre, null];
    return { nombre: p[0], dato: p[1] };
  };
  Figura.prototype.altoChip = function (c) {
    return IC + NOMBRE_Y + (this.etiquetas(c).dato ? DATO_Y : 0) + 8;
  };
  Figura.prototype.altoPlegado = function (c) {
    var f = this.lineaDe(c), self = this;
    // Si un equipo va montado en su borde de abajo, se deja sitio para su icono.
    var montado = this.spec.cajas.some(function (d) { return d.sobre && !self.oculta(d.id) && d.y < c.y + c.h && d.y + d.h > c.y + c.h && d.id !== c.id; });
    if (montado && f === undefined) return (c.tipo === "region" ? 18 : 4) + this.altoChip(c) + IC / 2 + 30;
    if (f !== undefined) return (f - c.y) - IC / 2 + this.altoChip(c);
    return (c.tipo === "region" ? 18 : 4) + this.altoChip(c);
  };
  // Región plegada: el hueco libre entre los equipos de su frontera de arriba y los de abajo se ajusta al icono.
  Figura.prototype.huecoRegion = function (c) {
    var self = this, arriba = 0, abajo = 0;
    this.spec.cajas.forEach(function (d) {
      if (d.tipo !== "equipo" && d.tipo !== "puerta") return;
      var f = self.lineaDe(d);
      if (f === c.y && c.frontera) arriba = Math.max(arriba, d.y + d.h - c.y);
      if (f === c.y + c.h) abajo = Math.max(abajo, c.y + c.h - d.y);
    });
    var libre = c.h - arriba - abajo, necesita = SEP_ARRIBA + this.altoChip(c) + SEP_ABAJO;
    return { arriba: arriba, abajo: abajo, libre: libre, necesita: necesita };
  };
  Figura.prototype.calcularMapa = function () {
    var self = this, muertos = [], cubre = [], extras = {};
    this.chips = {};
    this.spec.cajas.forEach(function (c) {
      if (self.oculta(c.id)) return;
      if (self.plegadas[c.id] && c.tipo === "region") {
        var hr = self.huecoRegion(c), y0 = c.y + hr.arriba;
        if (hr.libre > hr.necesita) muertos.push([y0 + hr.necesita, c.y + c.h - hr.abajo]);
        else if (hr.libre < hr.necesita) { var q0 = c.y + c.h - hr.abajo; extras[q0] = Math.max(extras[q0] || 0, hr.necesita - hr.libre); }
        cubre.push([y0, y0 + Math.min(hr.libre, hr.necesita)]);
      } else if (self.plegadas[c.id] && c.tipo === "segmento") {
        // El segmento plegado: su icono donde estaba el rótulo, con aire arriba y abajo para las flechas.
        extras[c.y - 21] = Math.max(extras[c.y - 21] || 0, 22);
        extras[c.y + 4] = Math.max(extras[c.y + 4] || 0, self.altoChip(c) - 24);
        cubre.push([c.y - 20, c.y + 4]);
      } else if (self.plegadas[c.id]) {
        var hp = self.altoPlegado(c);
        if (c.h > hp) muertos.push([c.y + hp, c.y + c.h]);
        else if (hp > c.h) { var q = c.y + c.h; extras[q] = Math.max(extras[q] || 0, hp - c.h); }
        cubre.push([c.y, c.y + Math.min(hp, c.h)]);
      } else if (c.tipo === "zona") {
        cubre.push([c.y, c.y + 28 + (c.cabeza || 0)]);
      } else if (c.tipo === "region") {
        var ry = c.etq ? c.etq[1] : c.y + 8;
        cubre.push([ry - 4, ry + 18]);
      } else if (c.tipo === "segmento") {
        cubre.push([c.y - 20, c.y + 4]);
      } else {
        cubre.push([c.y, c.y + c.h]);
      }
    });
    var cortes = [];
    muertos.forEach(function (m) {
      var trozos = [m];
      cubre.forEach(function (cv) {
        var nuevos = [];
        trozos.forEach(function (t) {
          if (cv[1] <= t[0] || cv[0] >= t[1]) { nuevos.push(t); return; }
          if (cv[0] > t[0]) nuevos.push([t[0], cv[0]]);
          if (cv[1] < t[1]) nuevos.push([cv[1], t[1]]);
        });
        trozos = nuevos;
      });
      cortes = cortes.concat(trozos);
    });
    cortes.sort(function (a, b) { return a[0] - b[0]; });
    var unidos = [];
    cortes.forEach(function (c) {
      var u = unidos[unidos.length - 1];
      if (u && c[0] <= u[1]) u[1] = Math.max(u[1], c[1]); else unidos.push([c[0], c[1]]);
    });
    var aire = this.aire || [];      // más hueco donde una flecha lo pide para girar lejos de su punta (hueco)
    var ext = Object.keys(extras).map(function (k) { return [+k, extras[k]]; });
    // Lo plegado puede crecer (el icono es grande): lo de debajo baja; lo vacío se quita.
    this.mapa = function (y) {
      var d = 0;
      for (var i = 0; i < unidos.length; i++) {
        var a = unidos[i][0], b = unidos[i][1];
        if (y >= b) d += b - a; else if (y > a) d += y - a;
      }
      for (var j = 0; j < ext.length; j++) if (y >= ext[j][0] - 0.01) d -= ext[j][1];
      for (j = 0; j < aire.length; j++) if (y >= aire[j][0] - 0.01) d -= aire[j][1];
      return y - d;
    };
  };
  Figura.prototype.rect = function (c) {
    var y0 = this.mapa(c.y);
    if (this.plegadas[c.id] && c.tipo === "region") return { x: 0, y: y0, w: 400, h: this.mapa(c.y + c.h) - y0 };
    if (this.plegadas[c.id]) return { x: c.x, y: y0, w: c.w, h: this.altoPlegado(c) };
    return { x: c.x, y: y0, w: c.w, h: this.mapa(c.y + c.h) - y0 };
  };
  // Lo que queda de lo plegado: el icono, el nombre debajo como un nodo y, si hay, una línea con el dato clave.
  // Recolocación: la región plegada se pone en el eje de lo que une (la mediana de sus extremos), no en la esquina.
  Figura.prototype.ejeRegion = function (c, w, sinDefecto) {
    // Manda el camino principal: se alinea con el extremo de la flecha de más rango; si hay varios, la mediana.
    var self = this, xs = {}, mejor = 9;
    this.enCurso = this.enCurso || {};
    this.spec.flechas.forEach(function (f) {
      var vd = self.visible(f.de), va = self.visible(f.a), otro = null;
      if (vd === c.id && va !== c.id) otro = va; else if (va === c.id && vd !== c.id) otro = vd;
      if (!otro) return;
      var o = self.cajas[otro], rg = RANGO[f.tipo] || 1;
      if (o.tipo === "region" || rg > mejor || self.enCurso[otro]) return;
      if (rg < mejor) { xs = {}; mejor = rg; }
      var x = self.plegadas[otro] ? self.chip(o).cx : o.x + o.w / 2;
      if (o.tipo === "puerta" && !self.plegadas[otro]) { var cel = celdaDe(o, f); x = (cel.x1 + cel.x2) / 2; }
      xs[otro] = x;
    });
    var l = Object.keys(xs).map(function (k) { return xs[k]; }).sort(function (a, b) { return a - b; });
    if (!l.length && sinDefecto) return null;
    var x = l.length ? l[Math.floor((l.length - 1) / 2)] : 14 + w / 2;
    return Math.max(w / 2 + 4, Math.min(396 - w / 2, x));
  };
  // Un equipo plegado cuyas flechas van solo a redes plegadas se pone en su eje, para que las flechas suban rectas.
  Figura.prototype.ejeEquipo = function (c, r) {
    var self = this, xs = [], todas = true, alguna = false;
    if (this.lineaDe(c) === undefined) return r.x + r.w / 2;
    this.enCurso = this.enCurso || {};
    this.enCurso[c.id] = true;
    this.spec.flechas.forEach(function (f) {
      var vd = self.visible(f.de), va = self.visible(f.a), otro = vd === c.id ? va : va === c.id ? vd : null;
      if (!otro || otro === c.id) return;
      alguna = true;
      var o = self.cajas[otro];
      if (o.tipo !== "region" || !self.plegadas[otro]) { todas = false; return; }
      var x = self.ejeRegion(o, 60, true);
      if (x !== null) xs.push(x);
    });
    delete this.enCurso[c.id];
    if (!alguna || !todas || !xs.length) {
      // Una puerta plegada se queda en la casilla de su camino principal, para que las flechas sigan rectas.
      if (c.tipo === "puerta" && c.celdas) {
        var mejor = 9, x = null;
        this.spec.flechas.forEach(function (f) {
          var rg = RANGO[f.tipo] || 1;
          if ((f.de !== c.id && f.a !== c.id) || rg >= mejor) return;
          var cel = celdaDe(c, f); x = (cel.x1 + cel.x2) / 2; mejor = rg;
        });
        if (x !== null) return x;
      }
      return r.x + r.w / 2;
    }
    xs.sort(function (a, b) { return a - b; });
    return xs[Math.floor((xs.length - 1) / 2)];
  };
  Figura.prototype.chip = function (c) {
    if (this.chips && this.chips[c.id]) return this.chips[c.id];
    var r = this.rect(c), et = this.etiquetas(c);
    var w = Math.max(IC, anchoTexto(et.nombre, T_NOMBRE), et.dato ? anchoTexto(et.dato, T_DET) : 0) + 10;
    var cx = c.tipo === "region" || c.tipo === "segmento" ? this.ejeRegion(c, w) : this.ejeEquipo(c, r);
    var f = this.lineaDe(c);
    var it = f !== undefined ? this.mapa(f) - IC / 2 : c.tipo === "region" ? this.mapa(c.y + this.huecoRegion(c).arriba) + SEP_ARRIBA : c.tipo === "segmento" ? this.mapa(c.y - 20) : r.y + 4;
    var ny = it + IC + NOMBRE_Y, dy = et.dato ? ny + DATO_Y : null;
    var nb = (dy || ny) + 4;
    var k = { cx: cx, it: it, ib: it + IC, im: it + IC / 2, ny: ny, dy: dy, nb: nb, w: w, et: et, linea: f,
      hit: { x: cx - w / 2, y: it - 3, w: w, h: nb - it + 6 } };
    if (this.chips) this.chips[c.id] = k;
    return k;
  };
  // Para los detectores y las pruebas: lo que se pliega, plegar un estado y lo dibujado.
  Figura.prototype.plegables = function () {
    return this.spec.cajas.filter(function (c) { return c.plegable; }).map(function (c) { return c.id; });
  };
  Figura.prototype.estado = function (ids) {
    var self = this;
    this.plegadas = {};
    ids.forEach(function (id) { if (self.cajas[id] && self.cajas[id].plegable) self.plegadas[id] = true; });
    this.dibujar();
  };
  Figura.prototype.geometria = function () {
    var self = this, cajas = [];
    this.spec.cajas.forEach(function (c) {
      if (self.oculta(c.id) || (!self.plegadas[c.id] && (c.tipo === "region" || c.tipo === "segmento"))) return;
      var k = self.plegadas[c.id] ? self.chip(c) : null;
      cajas.push({ id: c.id, tipo: c.tipo, plegada: !!k, r: k ? { x: k.cx - IC / 2, y: k.it, w: IC, h: IC } : self.rect(c) });
    });
    return { flechas: this.trazos.map(function (p, i) { return { pts: p, de: self.extremos[i][0], a: self.extremos[i][1], punta: self.extremos[i][2] }; }),
      etiquetas: this.etqs.map(function (e) { return { t: e.t, m: e.m, pts: e.pts }; }),
      fronteras: this.lineasF.slice(), cajas: cajas, alto: this.altoTotal };
  };
  Figura.prototype.todas = function (plegar) {
    var self = this;
    this.spec.cajas.forEach(function (c) { if (c.plegable) { if (plegar) self.plegadas[c.id] = true; else delete self.plegadas[c.id]; } });
    this.dibujar();
  };
  Figura.prototype.alternar = function (id) {
    if (this.plegadas[id]) delete this.plegadas[id]; else this.plegadas[id] = true;
    this.dibujar(id);
  };
  Figura.prototype.control = function (g, c, plegada) {
    var self = this, n = this.etiquetas(c).nombre;
    g.setAttribute("tabindex", "0");
    g.setAttribute("role", "button");
    g.setAttribute("aria-expanded", plegada ? "false" : "true");
    g.setAttribute("aria-label", (plegada ? "Desplegar " : "Plegar ") + n);
    g.setAttribute("data-esq-id", c.id);
    g.style.cursor = "pointer";
    var t = el("title", {}, g); t.textContent = (plegada ? "Desplegar " : "Plegar ") + n;
    g.addEventListener("click", function (e) { e.stopPropagation(); self.alternar(c.id); });
    g.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); self.alternar(c.id); }
      else if (e.key === "Escape") { e.preventDefault(); g.blur(); }
    });
  };
  Figura.prototype.dibujarPlegada = function (capa, c) {
    var k = this.chip(c), g = el("g", { "class": "esq-chip" }, capa);
    var color = (c.estilo === "foco" || c.estilo === "func" || c.tipo === "puerta") ? PL : "var(--texto)";
    el("rect", { x: k.hit.x, y: k.hit.y, width: k.hit.w, height: k.hit.h, rx: 4, style: "fill:transparent;stroke:none" }, g);
    // En el borde de una zona, el icono corta su línea.
    if (c.sobre && this.fronteras.indexOf(k.linea) < 0) el("rect", { x: k.cx - IC / 2 - 2, y: k.it, width: IC + 4, height: IC, style: "fill:var(--pagina)" }, g);
    icono(g, c.iconoPlegado || c.icono, k.cx - IC / 2, k.it, IC, color);
    marca(g, k.cx + IC / 2 + 8, k.ib - 6);
    texto(g, k.cx, k.ny, k.et.nombre, T_NOMBRE, "middle");
    if (k.et.dato) texto(g, k.cx, k.dy, k.et.dato, T_DET, "middle");
    this.control(g, c, true);
  };

  // Lo que ocupa cada cosa visible, para que flechas y etiquetas no lo pisen.
  Figura.prototype.ocupa = function (c) {
    var self = this;
    if (this.plegadas[c.id]) { var k = this.chip(c); return [k.hit, { x: k.cx + IC / 2, y: k.ib - 13, w: 15, h: 14 }]; }   // y su «+»
    if (c.tipo === "segmento") return [];
    if (c.tipo === "zona") { var e = c.etq || [c.x + 10, c.y + 9 + (c.cabeza || 0)]; return [{ x: e[0] - 4, y: self.mapa(e[1]) - 7, w: 30 + c.nombre.length * 5.9, h: 30 }]; }
    if (c.tipo === "region") { var q = c.etq || [12, c.y + 8]; return [{ x: q[0], y: self.mapa(q[1]), w: 22 + c.nombre.length * 5.9, h: 16 }]; }
    var r = this.rect(c), l = [r];
    if (c.tipo === "pieza") {
      var tw = Math.max(anchoTexto(c.nombre, T_PIEZA), c.texto ? anchoTexto(c.texto, T_LLANO) : 0) + 4;
      if (c.lado === "abajo") l.push({ x: r.x + r.w / 2 - tw / 2, y: r.y + r.h + 4, w: tw, h: 36 });
      else if (c.lado === "der") l.push({ x: r.x + r.w + 10, y: r.y + r.h / 2 - 16, w: tw, h: 36 });
      else l.push({ x: r.x - 10 - tw, y: r.y + r.h / 2 - 16, w: tw, h: 36 });
    }
    return l;
  };
  // Caminos en ángulo recto: búsqueda A* sobre una rejilla de 4, sin cruzar cajas, rótulos ni fronteras.
  Figura.prototype.enrutar = function (salidas, llegadas, excluir, alto, entre) {
    var self = this, obst = [], s = this.spec;
    s.cajas.forEach(function (c) {
      if (excluir.indexOf(c.id) >= 0 || self.oculta(c.id)) return;
      self.ocupa(c).forEach(function (r) { obst.push(inflar(r, c.tipo === "zona" ? 2 : self.plegadas[c.id] ? 4 : 6)); });
    });
    this.mascaras.forEach(function (m) { obst.push(inflar(m, 4)); });
    // De lo plegado que es extremo de la flecha, solo el icono recibe: su nombre y su dato no se cruzan.
    excluir.forEach(function (id) {
      if (!self.plegadas[id]) return;
      var k = self.chip(self.cajas[id]);
      obst.push({ x: k.cx - k.w / 2 - 3, y: k.ib + 1, w: k.w + 6, h: k.nb - k.ib + 1 });
    });
    var huecos = [];
    excluir.forEach(function (id) {
      var c = self.cajas[id], f = self.lineaDe(c);
      if (f === undefined) return;
      if (self.plegadas[c.id]) { var k = self.chip(c); huecos.push([self.mapa(f), k.cx - IC / 2 - 8, k.cx + IC / 2 + 16]); }
      else { var r = self.rect(c); huecos.push([self.mapa(f), r.x, r.x + r.w]); }
    });
    var lineas = this.fronteras.map(function (f) { return self.mapa(f); });
    // Un tramo de salida o de llegada que cruza algo (el nombre de una zona, otra caja) no vale.
    function despejado(pt) {
      var r = { x: Math.min(pt.p[0], pt.q[0]), y: Math.min(pt.p[1], pt.q[1]), w: Math.abs(pt.p[0] - pt.q[0]) + 0.1, h: Math.abs(pt.p[1] - pt.q[1]) + 0.1 };
      return !obst.some(function (o) { return solapa(o, r); });
    }
    salidas = salidas.filter(despejado); llegadas = llegadas.filter(despejado);
    if (!salidas.length || !llegadas.length) return null;
    var bordes = [];                 // las alturas de los bordes de las zonas: una flecha no corre sobre ellos
    this.zonasVistas().forEach(function (z) { bordes.push(z.y, z.y + z.h); });
    var xs = {}, ys = {};
    // Entre cajas del mismo contenedor, sin salir de él.
    var arr = this.ancestros(excluir[0]), arr2 = this.ancestros(excluir[1]);
    var casa = entre ? null : this.zonasVistas().filter(function (z) { return arr.indexOf(z.id) >= 0 && arr2.indexOf(z.id) >= 0; })
      .sort(function (a, b) { return a.w - b.w; })[0];
    var xa = casa ? Math.ceil((casa.x + 6) / 4) * 4 : entre ? -60 : 0, xb = casa ? casa.x + casa.w - 6 : entre ? 460 : 400;
    for (var x = xa; x <= xb; x += 4) xs[x] = 1;
    for (var y = 0; y <= alto; y += 4) ys[y] = 1;
    lineas.forEach(function (f) { ys[f] = 1; });
    salidas.concat(llegadas).forEach(function (pt) { xs[pt.p[0]] = xs[pt.q[0]] = 1; ys[pt.p[1]] = ys[pt.q[1]] = 1; });
    // Si hay un tramo recto libre entre una salida y una llegada, ese es el camino.
    function libre(a, b) {
      var n = Math.max(1, Math.round((Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1])) / 2));
      for (var t = 1; t < n; t++) {
        var x = a[0] + (b[0] - a[0]) * t / n, y = a[1] + (b[1] - a[1]) * t / n;
        for (var o = 0; o < obst.length; o++) { var r = obst[o]; if (x > r.x && x < r.x + r.w && y > r.y && y < r.y + r.h) return false; }
        if (lineas.some(function (f) { return Math.abs(f - y) < 0.5; }) && !huecos.some(function (h) { return Math.abs(h[0] - y) < 0.5 && x >= h[1] && x <= h[2]; })) return false;
      }
      return true;
    }
    for (var si = 0; si < salidas.length; si++) for (var li = 0; li < llegadas.length; li++) {
      var A = salidas[si], L = llegadas[li];
      if (A.d !== L.d) continue;
      var dx = L.p[0] - A.p[0], dy = L.p[1] - A.p[1];
      if ((Math.abs(dx) < 0.01 && dy * DIRS[A.d][1] > 0) || (Math.abs(dy) < 0.01 && dx * DIRS[A.d][0] > 0)) {
        if (libre(A.p, L.p)) return [A.p, L.p];
      }
    }
    var X = Object.keys(xs).map(Number).sort(function (a, b) { return a - b; });
    var Y = Object.keys(ys).map(Number).sort(function (a, b) { return a - b; });
    var ix = {}, iy = {};
    X.forEach(function (v, i) { ix[v] = i; }); Y.forEach(function (v, i) { iy[v] = i; });
    var NX = X.length, NY = Y.length;
    var bloq = new Uint8Array(NX * NY);
    for (var j = 0; j < NY; j++) for (var i = 0; i < NX; i++) {
      var px = X[i], py = Y[j], b = 0;
      for (var o = 0; o < obst.length && !b; o++) { var r = obst[o]; if (px > r.x && px < r.x + r.w && py > r.y && py < r.y + r.h) b = 1; }
      if (!b && lineas.indexOf(py) >= 0) {
        b = 1;
        huecos.forEach(function (h) { if (Math.abs(h[0] - py) < 0.01 && px >= h[1] && px <= h[2]) b = 0; });
      }
      bloq[j * NX + i] = b;
    }
    // Los puertos y su tramo recto de salida o llegada no se bloquean.
    salidas.concat(llegadas).forEach(function (pt) { bloq[iy[pt.q[1]] * NX + ix[pt.q[0]]] = 0; });
    var ocup = this.ocupado;
    var metas = {};
    llegadas.forEach(function (l, n) { metas[ix[l.q[0]] + "," + iy[l.q[1]] + "," + l.d] = n; });
    var dist = {}, previo = {}, heap = new Monticulo();
    function h(i, j) {
      var m = 1e9;
      llegadas.forEach(function (l) { m = Math.min(m, Math.abs(X[i] - l.q[0]) + Math.abs(Y[j] - l.q[1])); });
      return m;
    }
    salidas.forEach(function (sa, n) {
      var i = ix[sa.q[0]], j = iy[sa.q[1]], k = i + "," + j + "," + sa.d;
      dist[k] = sa.coste || 0; previo[k] = "s" + n; heap.meter(h(i, j) + dist[k], [i, j, sa.d, dist[k]]);
    });
    var fin = null, vueltas = 0;
    while (heap.a.length && vueltas++ < 300000) {
      var cur = heap.sacar()[1];
      if (cur[0] === "fin") { fin = cur[1]; break; }
      var ci = cur[0], cj = cur[1], cd = cur[2], cg = cur[3];
      var ck = ci + "," + cj + "," + cd;
      if (cg > dist[ck]) continue;
      if (metas[ck] !== undefined) heap.meter(cg + (llegadas[metas[ck]].coste || 0), ["fin", ck]);
      for (var d = 0; d < 4; d++) {
        if (d === (cd + 2) % 4) continue;
        var ni = ci + DIRS[d][0], nj = cj + DIRS[d][1];
        if (ni < 0 || nj < 0 || ni >= NX || nj >= NY || bloq[nj * NX + ni]) continue;
        var paso = Math.abs(X[ni] - X[ci]) + Math.abs(Y[nj] - Y[cj]);
        var oc = ocup[Math.round(X[ni] / 4) * 4 + "," + Math.round(Y[nj] / 4) * 4];
        if (entre && d % 2 === 1 && entre([[X[ci], Math.min(Y[cj], Y[nj])], [X[ci], Math.max(Y[cj], Y[nj])]], 0)) paso *= 8;
        if (d % 2 === 0 && bordes.some(function (b) { return Math.abs(b - Y[nj]) < 10; })) paso *= 4;
        var g2 = cg + paso + (d !== cd ? 26 : 0) + (oc && oc !== excluir[0] && oc !== excluir[1] ? paso * 2 : 0);
        var nk = ni + "," + nj + "," + d;
        if (dist[nk] === undefined || g2 < dist[nk]) { dist[nk] = g2; previo[nk] = ck; heap.meter(g2 + h(ni, nj), [ni, nj, d, g2]); }
      }
    }
    if (!fin) return null;
    var pts = [], k2 = fin;
    while (k2.charAt(0) !== "s") { var a = k2.split(","); pts.push([X[+a[0]], Y[+a[1]]]); k2 = previo[k2]; }
    pts.reverse();
    var sa = salidas[+k2.slice(1)], ll = llegadas[metas[fin]];
    return [sa.p].concat(pts, [ll.p]);
  };
  // Puertos: lo plegado, por su icono (arriba, abajo, a los lados); lo desplegado, por el punto de su trazado.
  Figura.prototype.puertos = function (c, punto, dir, llegada) {
    function rej(v) { return Math.round(v * 100) / 100; }
    function pt(p, d) {
      var sg = llegada ? -1 : 1;
      return { p: [rej(p[0]), rej(p[1])], q: [rej(p[0] + DIRS[d][0] * 12 * sg), rej(p[1] + DIRS[d][1] * 12 * sg)], d: d, coste: d % 2 === 0 ? 40 : 0 };
    }
    if (this.plegadas[c.id]) {
      var k = this.chip(c), l = [];
      if (llegada) {
        l.push(pt([k.cx, k.it - 2], 1));
        l.push(pt([k.cx, k.nb + 2], 3));
        if (k.linea === undefined) { l.push(pt([k.cx - IC / 2 - 4, k.im], 0)); l.push(pt([k.cx + IC / 2 + 4, k.im], 2)); }
      } else {
        l.push(pt([k.cx, k.nb + 2], 1));
        l.push(pt([k.cx, k.it - 2], 3));
        if (k.linea === undefined) { l.push(pt([k.cx + IC / 2 + 4, k.im], 0)); l.push(pt([k.cx - IC / 2 - 4, k.im], 2)); }
      }
      return l;
    }
    // Desplegado: el punto de su trazado y el centro de cada lado.
    var r = this.rect(c), l2 = [pt(punto, dir)];
    var cx = rej(r.x + r.w / 2), cy = rej(r.y + r.h / 2);
    if (llegada) { l2.push(pt([cx, r.y], 1), pt([cx, r.y + r.h], 3), pt([r.x, cy], 0), pt([r.x + r.w, cy], 2)); }
    else { l2.push(pt([cx, r.y + r.h], 1), pt([cx, r.y], 3), pt([r.x + r.w, cy], 0), pt([r.x, cy], 2)); }
    return l2;
  };
  // Dónde poner la etiqueta de una flecha: junto a uno de sus tramos, sin pisar nada.
  Figura.prototype.sitioEtiqueta = function (pts, t, estilo, laxo) {
    // Siempre del mismo lado y a la misma distancia: a la derecha de los tramos verticales y encima de los horizontales;
    // al otro lado, solo si ahí choca.
    var w = anchoTexto(t, estilo) + 6, cand = [], otro = [];
    var izq = Math.min.apply(null, [2].concat(pts.map(function (q) { return q[0]; }))), der = Math.max.apply(null, [398].concat(pts.map(function (q) { return q[0]; })));
    for (var i = pts.length - 2; i >= 0; i--) {
      var a = pts[i], b = pts[i + 1];
      if (Math.abs(a[0] - b[0]) < 0.01) {
        var y0 = Math.min(a[1], b[1]), y1 = Math.max(a[1], b[1]);
        if (y1 - y0 < (laxo ? 14 : 26)) continue;
        var ys = b[1] > a[1] ? [y1 - 10, (y0 + y1) / 2 + 5, y0 + 20] : [y0 + 20, (y0 + y1) / 2 + 5, y1 - 10];
        ys.forEach(function (y) { cand.push([a[0] + 9, y, "start"]); otro.push([a[0] - 9, y, "end"]); });
      } else {
        var x0 = Math.min(a[0], b[0]), x1 = Math.max(a[0], b[0]);
        if (x1 - x0 < w + 12) continue;
        cand.push([(x0 + x1) / 2, a[1] - 10, "middle"]);
        otro.push([(x0 + x1) / 2, a[1] + 19, "middle"]);
      }
    }
    // En un tramo horizontal, también junto a sus extremos, y en uno vertical, a cualquier altura: donde no tape el borde
    // de una zona (por ejemplo, en el hueco entre dos).
    for (i = pts.length - 2; i >= 0; i--) {
      a = pts[i]; b = pts[i + 1];
      if (Math.abs(a[0] - b[0]) < 0.01) {
        for (var yv = Math.min(a[1], b[1]) + 14; yv <= Math.max(a[1], b[1]) - 4; yv += 4) otro.push([a[0] + 9, yv, "start"], [a[0] - 9, yv, "end"]);
        continue;
      }
      if (Math.abs(a[0] - b[0]) < w + 12) continue;
      [Math.max(a[0], b[0]) - w / 2 - 6, Math.min(a[0], b[0]) + w / 2 + 6].forEach(function (xm) { otro.push([xm, a[1] - 10, "middle"], [xm, a[1] + 19, "middle"]); });
    }
    cand = cand.concat(otro);
    for (var n = 0; n < cand.length; n++) {
      var c = cand[n], x0r = c[2] === "end" ? c[0] - w + 3 : c[2] === "middle" ? c[0] - w / 2 : c[0] - 3;
      var m = { x: x0r, y: c[1] - 11, w: w, h: 14 };
      if (m.x < (laxo ? -84 : izq) || m.x + m.w > (laxo ? 484 : der)) continue;
      if (this.choca(m, pts, laxo)) continue;
      return { x: c[0], y: c[1], anc: c[2] };
    }
    return laxo ? null : this.sitioEtiqueta(pts, t, estilo, true);
  };
  Figura.prototype.choca = function (m, propios, laxo) {
    var self = this, r = inflar(m, 3), rc = inflar(m, 6);
    if (this.mascaras.some(function (o) { return solapa(r, o); })) return true;
    var choque = this.spec.cajas.some(function (c) {
      if (self.oculta(c.id)) return false;
      var cajaPlena = !self.plegadas[c.id] && c.tipo !== "zona" && c.tipo !== "region";
      return self.ocupa(c).some(function (o) { return solapa(cajaPlena ? rc : r, o); });
    });
    if (choque) return true;
    var lin = this.fronteras.some(function (f) { var y = self.mapa(f); return y > r.y && y < r.y + r.h; });
    if (lin) return true;
    // Ni sobre el borde de una zona: lo taparía.
    if (this.zonasVistas().some(function (z) {
      var dx = r.x < z.x + z.w && r.x + r.w > z.x, dy = r.y < z.y + z.h && r.y + r.h > z.y;
      return dx && dy && !(r.x > z.x && r.x + r.w < z.x + z.w && r.y > z.y && r.y + r.h < z.y + z.h);
    })) return true;
    var rr = inflar(m, laxo ? 1 : 5);
    return this.trazos.some(function (tr) {
      if (tr === propios) return false;
      for (var i = 0; i < tr.length - 1; i++) {
        var a = tr[i], b = tr[i + 1];
        var sr = { x: Math.min(a[0], b[0]), y: Math.min(a[1], b[1]), w: Math.abs(a[0] - b[0]) + 0.1, h: Math.abs(a[1] - b[1]) + 0.1 };
        if (solapa(rr, sr)) return true;
      }
      return false;
    });
  };

  // Las zonas desplegadas que se ven, con su rectángulo.
  Figura.prototype.zonasVistas = function () {
    if (!this._zonas) {
      var self = this;
      this._zonas = this.spec.cajas.filter(function (c) { return c.tipo === "zona" && !self.plegadas[c.id] && !self.oculta(c.id); }).map(function (c) {
        var r = self.rect(c), x0 = 1e9, x1 = -1e9;
        self.spec.cajas.forEach(function (d) {
          if (d.tipo === "zona" && !self.plegadas[d.id] || self.oculta(d.id) || self.ancestros(d.id).indexOf(c.id) < 0) return;
          var q = self.plegadas[d.id] ? self.chip(d).hit : self.rect(d);
          x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x + q.w);
        });
        return { id: c.id, x: r.x, y: r.y, w: r.w, h: r.h, x0: x0, x1: x1 };      // x0, x1: de la primera a la última de sus cajas
      });
    }
    return this._zonas;
  };
  // Entre dos contenedores (570): si una ruta corre pegada al borde de una zona, entre su borde y sus cajas o por dentro
  // de una zona que no es de ninguno de sus extremos. null, si no hay más zonas que las que comparten los dos.
  Figura.prototype.entreZonas = function (de, a) {
    var self = this, za = this.ancestros(de), zb = this.ancestros(a), vistas = this.zonasVistas();
    var comun = {};
    za.forEach(function (z) { if (zb.indexOf(z) >= 0) comun[z] = 1; });
    if (!vistas.some(function (z) { return !comun[z.id]; })) return null;
    return function (pts, minimo) {
      for (var i = 0; i < pts.length - 1; i++) {
        var p = pts[i], q = pts[i + 1], x = p[0];
        if (Math.abs(x - q[0]) > 0.01) continue;
        var y0 = Math.min(p[1], q[1]), y1 = Math.max(p[1], q[1]);
        for (var k = 0; k < vistas.length; k++) {
          var z = vistas[k];
          if (Math.min(y1, z.y + z.h) - Math.max(y0, z.y) <= (minimo === undefined ? 4 : minimo)) continue;
          if (Math.min(Math.abs(x - z.x), Math.abs(x - z.x - z.w)) < FUERA - 2) return true;
          if (comun[z.id] || z.id === de || z.id === a || x < z.x || x > z.x + z.w) continue;
          if (za.indexOf(z.id) < 0 && zb.indexOf(z.id) < 0 || x < z.x0 || x > z.x1) return true;
        }
      }
      return false;
    };
  };

  // Se dibuja y, si una flecha gira demasiado cerca de su punta o de su caja porque entre las dos no hay hueco, se abre
  // más hueco entre ellas y se dibuja otra vez.
  Figura.prototype.dibujar = function (foco) {
    this.aire = [];
    for (var v = 0; v < 4; v++) {
      this.dibujarUna();
      if (v === 3 || !this.masAire()) break;
    }
    if (foco) {
      var nd = this.svg.querySelector('[data-esq-id="' + foco + '"]');
      if (nd) nd.focus();
    }
  };
  Figura.prototype.masAire = function () {
    var self = this, pide = {};
    function abrir(a, b, falta) {
      var arr = a.y < b.y ? a : b, aba = arr === a ? b : a, y0 = arr.y + arr.h, y1 = aba.y;
      if ((arr.tipo === "zona" || arr.tipo === "region") && !self.plegadas[arr.id]) return;
      // el corte, por donde no parta ninguna caja
      var hoja = function (y) { return !self.spec.cajas.some(function (c) { return c.tipo !== "zona" && c.tipo !== "region" && !self.oculta(c.id) && c.y < y - 0.01 && c.y + c.h > y + 0.01; }); };
      for (var y = y1; y >= y0; y -= 4) if (hoja(y)) { pide[y] = Math.max(pide[y] || 0, Math.ceil(falta / 4) * 4); return; }
    }
    this.trazos.forEach(function (pts, i) {
      var u = pts.length - 1;
      if (u < 2) return;
      var falta = (pts[u][0] === pts[u - 1][0] ? Math.max(0, PUNTA - Math.abs(pts[u][1] - pts[u - 1][1])) : 0)
        + (pts[0][0] === pts[1][0] ? Math.max(0, SALIDA - Math.abs(pts[1][1] - pts[0][1])) : 0);
      if (falta >= 1) abrir(self.cajas[self.extremos[i][0]], self.cajas[self.extremos[i][1]], falta);
    });
    this.sinSitio.forEach(function (e) { abrir(self.cajas[e[0]], self.cajas[e[1]], 8); });
    Object.keys(pide).forEach(function (y) { self.aire.push([+y, pide[y]]); });
    return Object.keys(pide).length > 0;
  };
  Figura.prototype.dibujarUna = function () {
    var self = this, s = this.spec, svg = this.svg, p = s.id;
    this._zonas = null;
    this.sinSitio = [];              // las flechas con una etiqueta que no cabe junto a ellas
    this.calcularMapa();
    var anchas = [];                 // lo que va de lado a lado: se alarga al saber cuánto sitio piden los carriles
    this.mascaras = []; this.trazos = []; this.extremos = []; this.ocupado = {}; this.lineasF = []; this.etqs = [];
    while (svg.lastChild && svg.lastChild.nodeName !== "title" && svg.lastChild.nodeName !== "desc") svg.removeChild(svg.lastChild);
    var defs = el("defs", {}, svg);
    [["g", "var(--texto-suave)", 8], ["p", PL, 8.4], ["t", "var(--texto-tenue)", 8]].forEach(function (m) {
      var mk = el("marker", { id: p + "-m" + m[0], viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: m[2], markerHeight: m[2], markerUnits: "userSpaceOnUse", orient: "auto-start-reverse" }, defs);
      el("path", { d: "M0,0 L10,5 L0,10 z", style: "fill:" + m[1] }, mk);
    });
    var capaZonas = el("g", {}, svg), capaFlechas = el("g", {}, svg), capaEtq = el("g", {}, svg), capaCajas = el("g", {}, svg);
    // Regiones de red: bandas con su frontera; plegada, la región se queda en su icono, sin fondo.
    var bandas = [];
    s.cajas.forEach(function (c) {
      if (c.tipo !== "region") return;
      var y0 = self.mapa(c.y), y1 = self.mapa(c.y + c.h), plegada = !!self.plegadas[c.id];
      var fondo = c.tono && !plegada ? "var(--fondo-suave)" : "var(--pagina)";
      bandas.push([y0, y1, fondo]);
      if (!plegada) anchas.push([el("rect", { x: 0, y: y0, width: 400, height: y1 - y0, style: "fill:" + fondo }, capaZonas), "r"]);
      if (c.frontera) {
        var huecos = s.cajas.filter(function (d) {
          if ((d.tipo !== "puerta" && d.tipo !== "equipo") || self.oculta(d.id)) return false;
          return self.lineaDe(d) === c.y;
        }).map(function (d) {
          if (self.plegadas[d.id]) { var k = self.chip(d); return [k.cx - IC / 2 - 8, k.cx + IC / 2 + 16]; }
          return [d.x - 6, d.x + d.w + 6 + (d.tipo === "puerta" && d.plegable ? 22 : 0)];
        }).sort(function (m, n) { return m[0] - n[0]; });
        var x = 0;
        huecos.concat([[400, 400]]).forEach(function (h) {
          if (h[0] - x > 8) {
            var ln = el("line", { x1: x, y1: y0, x2: h[0], y2: y0, style: "stroke:var(--texto-tenue);stroke-width:1.2" }, capaZonas);
            if (x === 0) anchas.push([ln, "i"]);
            if (h[0] === 400) anchas.push([ln, "d"]);
            self.lineasF.push([x, h[0], y0]);
          }
          x = Math.max(x, h[1]);
        });
      }
      if (plegada) { self.dibujarPlegada(capaCajas, c); return; }
      var e = c.etq || [12, c.y + 8], ey = self.mapa(e[1]);
      var gr = el("g", { "class": "esq-rotulo" }, capaCajas);
      el("rect", { x: e[0] - 4, y: ey - 7, width: 30 + c.nombre.length * 5.9, height: 30, rx: 3, style: "fill:transparent" }, gr);
      icono(gr, c.icono, e[0], ey, 14, ROT);
      texto(gr, e[0] + 20, ey + 11, c.nombre, T_ZONA);
      if (c.plegable) self.control(gr, c, false);
    });
    function fondoEn(y) {
      for (var i = 0; i < bandas.length; i++) if (y >= bandas[i][0] && y < bandas[i][1]) return bandas[i][2];
      return "var(--pagina)";
    }
    // Redes como segmentos y como nubes (vista topológica).
    s.cajas.forEach(function (c) {
      if (self.oculta(c.id)) return;
      if (c.tipo === "segmento" && self.plegadas[c.id]) { self.dibujarPlegada(capaCajas, c); return; }
      if (c.tipo === "segmento") {
        var y = self.mapa(c.y);
        el("line", { x1: c.x, y1: y, x2: c.x + c.w, y2: y, style: "stroke:" + ROT + ";stroke-width:2.6;stroke-linecap:round" }, capaZonas);
        var e = c.etq || [c.x, c.y - 18];
        var gs = el("g", { "class": "esq-rotulo" }, capaCajas), sy = self.mapa(e[1]);
        el("rect", { x: e[0] - 4, y: sy - 7, width: 30 + c.nombre.length * 5.9, height: 30, rx: 3, style: "fill:transparent" }, gs);
        icono(gs, "segmento", e[0], sy, 14, ROT);
        texto(gs, e[0] + 20, sy + 11, c.nombre, T_ZONA);
        if (c.plegable) self.control(gs, c, false);
      } else if (c.tipo === "nube") {
        var r = self.rect(c);
        nube(capaCajas, r.x, r.y, r.w, r.h, c.estilo === "prev" ? CAJA.prev : CAJA.normal);
        texto(capaCajas, r.x + r.w / 2, r.y + r.h * 0.68, c.nombre, T_NOMBRE.replace("14px", "13px"), "middle");
      }
    });
    // Zonas.
    s.cajas.forEach(function (c) {
      if (c.tipo !== "zona" || self.oculta(c.id)) return;
      if (self.plegadas[c.id]) { self.dibujarPlegada(capaCajas, c); return; }
      var r = self.rect(c);
      el("rect", { x: r.x, y: r.y, width: r.w, height: r.h, rx: 8, style: "fill:none;stroke:" + ZONA + ";stroke-width:1" + (c.trazo === "disc" ? ";stroke-dasharray:6 4" : "") }, capaZonas);
      var e = c.etq || [c.x + 10, c.y + 9 + (c.cabeza || 0)];
      var ey = self.mapa(e[1]);
      var gz = el("g", { "class": "esq-rotulo" }, capaCajas);
      el("rect", { x: e[0] - 4, y: ey - 8, width: 30 + c.nombre.length * 5.9, height: 34, rx: 3, style: "fill:transparent" }, gz);
      icono(gz, c.icono, e[0], ey, 14, ROT);
      texto(gz, e[0] + 20, ey + 11, c.nombre, T_ZONA);
      if (c.plegable) self.control(gz, c, false);
    });
    // Flechas. Reglas generales, las mismas para cualquier figura:
    // 1. Cada flecha une los dos extremos visibles; lo plegado funde las que van a la misma pareja.
    // 2. Recta si los extremos se miran (por el centro del más estrecho, por el centro de lo plegado o por la casilla de la NAT).
    // 3. Si no, o si la recta pisa algo, un solo codo: sale por el centro de un lado y entra por el lado del otro que lo mira,
    //    buscando el carril libre más cercano al centro.
    // 4. Las que llegan o salen por el mismo lado se reparten a lo largo de él, ordenadas por de dónde vienen.
    // 5. Solo si nada de eso cabe, la búsqueda de caminos, con el menor número de codos.
    // 6. Entre dos contenedores, lo que sale por un lateral va por fuera de ellos, a FUERA del borde, una por carril.
    // 7. Cada flecha, su punto en el borde: a MIN_SEP de los demás de ese lado.
    var grupos = {}, orden = [];
    var flechas = s.flechas.slice();
    // Un equipo montado en el borde de una zona queda unido a ella cuando la zona se pliega.
    s.cajas.forEach(function (d) {
      if (!d.sobre) return;
      s.cajas.forEach(function (z) {
        if (z.tipo !== "zona" || z.id === d.id) return;
        var b = z.y + z.h;
        if (b > d.y && b < d.y + d.h && d.x >= z.x - 1 && d.x + d.w <= z.x + z.w + 1) {
          var t = (s.flechas.filter(function (f) { return f.de === d.id || f.a === d.id; })[0] || {}).tipo || "g";
          flechas.push({ de: z.id, a: d.id, tipo: t, soloPlegada: z.id });
        }
      });
    });
    flechas.forEach(function (f, idx) {
      var vd = self.visible(f.de), va = self.visible(f.a);
      if (vd === va) return;
      if (f.soloPlegada && !self.plegadas[self.visible(f.soloPlegada)]) return;
      var toca = vd !== f.de || va !== f.a || self.plegadas[vd] || self.plegadas[va];
      var k = toca ? vd + ">" + va : "f" + idx;
      if (!grupos[k]) { grupos[k] = { de: vd, a: va, fl: [] }; orden.push(k); }
      grupos[k].fl.push(f);
    });
    var pendientes = [], trazoDe = null;
    self.etqs = [];
    function etiqueta(x, y, t, tipo, anc, llano, pts) {
      var est = llano ? T_LLANO : (tipo === "p" ? T_ETQ.replace("var(--texto-suave)", PT) : T_ETQ);
      var w = anchoTexto(t, llano ? T_LLANO : T_ETQ) + 6, x0 = anc === "end" ? x - w + 3 : anc === "middle" ? x - w / 2 : x - 3;
      var m = { x: x0, y: y - (llano ? 13 : 11), w: w, h: llano ? 17 : 14 };
      self.mascaras.push(m);
      self.etqs.push({ m: m, pts: pts, t: t });
      pendientes.push(function () {
        el("rect", { x: m.x, y: m.y, width: m.w, height: m.h, rx: 2, style: "fill:" + fondoEn(y - 4) }, capaEtq);
        texto(capaEtq, x, y, t, est, anc === "start" ? null : anc);
      });
    }
    function trazar(pts, tipo, de) {
      var est = FLECHA[tipo || "g"];
      el("path", { d: trazado(pts), style: est[0], "marker-end": est[1] ? "url(#" + p + "-m" + est[1] + ")" : null }, capaFlechas);
      self.trazos.push(pts);
      self.extremos.push([trazoDe[0], trazoDe[1], !!est[1]]);
      for (var i = 0; i < pts.length - 1; i++) {
        var a = pts[i], b = pts[i + 1], n = Math.max(1, Math.round((Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1])) / 4));
        for (var j = 0; j <= n; j++) self.ocupado[Math.round((a[0] + (b[0] - a[0]) * j / n) / 4) * 4 + "," + Math.round((a[1] + (b[1] - a[1]) * j / n) / 4) * 4] = de || 1;
      }
    }
    var alto = this.mapa(s.alto);
    function rej(v) { return Math.round(v * 100) / 100; }
    var corto = false;               // el tramo recto junto a la caja: el entero o, si así no hay ruta, 12
    function puerto(pt, d, llegada) {
      var sg = llegada ? -1 : 1;
      var l = corto ? 12 : llegada ? PUNTA : SALIDA;
      return { p: [rej(pt[0]), rej(pt[1])], q: [rej(pt[0] + DIRS[d][0] * l * sg), rej(pt[1] + DIRS[d][1] * l * sg)], d: d };
    }
    // Geometría de un extremo: su cuerpo (por donde se entra y se sale) y qué lados admite.
    function extremo(id, f, fin) {
      var c = self.cajas[id], e = { id: id, c: c };
      if (self.plegadas[id]) {
        var k = self.chip(c);
        e.r = { x: k.cx - 22, y: k.it, w: 44, h: k.nb - k.it };
        e.fx = k.cx; e.fy = k.im; e.top = k.it - 2; e.bot = k.nb + 2; e.izq = k.cx - 24; e.der = k.cx + 24;
        e.soloV = self.lineaDe(c) !== undefined;
      } else {
        var r = c.tipo === "segmento" ? { x: c.x, y: self.mapa(c.y), w: c.w, h: 0 } : self.rect(c);
        if (c.tipo === "pieza" && c.lado === "abajo") r = { x: r.x, y: r.y, w: r.w, h: r.h + 40 };
        e.r = r; e.top = r.y; e.bot = r.y + r.h; e.izq = r.x; e.der = r.x + r.w;
        e.soloV = self.lineaDe(c) !== undefined || c.tipo === "puerta" || c.tipo === "segmento";
        if (c.tipo === "puerta") {
          // La flecha va a la casilla de su reenvío, por su centro.
          var cel = celdaDe(c, f); e.fx = (cel.x1 + cel.x2) / 2; e.celda = [cel.x1 + 10, cel.x2 - 10];
        }
      }
      e.cx = e.r.x + e.r.w / 2; e.cy = e.r.y + e.r.h / 2;
      e.margen = c.tipo === "segmento" ? 12 : 14;
      return e;
    }
    // Lo plegado recibe en el centro de su icono, o un poco a un lado si así la flecha va recta.
    function rangoX(e) { return self.plegadas[e.id] ? [e.fx - 14, e.fx + 14] : e.celda ? e.celda : e.fx !== undefined ? [e.fx, e.fx] : [e.r.x + e.margen, e.r.x + e.r.w - e.margen]; }
    function rangoY(e) { return self.plegadas[e.id] ? [e.fy - 12, e.fy] : e.fy !== undefined ? [e.fy, e.fy] : [e.r.y + 10, e.r.y + e.r.h - 10]; }
    function pisa(pts, gr) {
      // Los rótulos de las zonas y regiones que contienen a los extremos también cuentan: ninguna flecha los cruza.
      var excl = {}; excl[gr.de] = 1; excl[gr.a] = 1;
      var rs = [];
      s.cajas.forEach(function (c) { if (!excl[c.id] && !self.oculta(c.id)) self.ocupa(c).forEach(function (r) { rs.push(inflar(r, c.tipo === "zona" ? 2 : 5)); }); });
      // Lo plegado que es extremo: su nombre no se cruza.
      [gr.de, gr.a].forEach(function (id) { if (self.plegadas[id]) { var k = self.chip(self.cajas[id]); rs.push({ x: k.cx - k.w / 2, y: k.ib + 2, w: k.w, h: k.nb - k.ib - 4 }); } });
      return rs.some(function (r) {
          for (var i = 0; i < pts.length - 1; i++) {
          var a = pts[i], b = pts[i + 1];
          if (solapa(r, { x: Math.min(a[0], b[0]) - 0.5, y: Math.min(a[1], b[1]) - 0.5, w: Math.abs(a[0] - b[0]) + 1, h: Math.abs(a[1] - b[1]) + 1 })) return true;
        }
        return false;
      }) || self.fronteras.some(function (f0) {
        // Una frontera solo se cruza por un equipo que esté sobre ella.
        var fy = self.mapa(f0);
        for (var i = 0; i < pts.length - 1; i++) {
          var a = pts[i], b = pts[i + 1];
          if (a[0] === b[0] && (a[1] - fy) * (b[1] - fy) < 0) {
            var ok = [gr.de, gr.a].some(function (id) { return self.lineaDe(self.cajas[id]) === f0; });
            if (!ok) return true;
          }
          if (a[1] === b[1] && Math.abs(a[1] - fy) < 3) return true;
        }
        return false;
      });
    }
    // La x del carril k por fuera de las zonas que quedan entre las alturas ya e yb, por la izquierda (-1) o la derecha (1).
    function carril(sg, ya, yb, k) {
      var y0 = Math.min(ya, yb), y1 = Math.max(ya, yb), xs = [sg < 0 ? 12 : 388];
      self.zonasVistas().forEach(function (z) { if (z.y < y1 && z.y + z.h > y0) xs.push(sg < 0 ? z.x : z.x + z.w); });
      return (sg < 0 ? Math.min.apply(null, xs) : Math.max.apply(null, xs)) + sg * (FUERA + CARRIL * k);
    }
    // Valores de un rango, del preferido hacia fuera.
    function barrido(lo, hi, pref) {
      var l = [], v = Math.max(lo, Math.min(hi, pref));
      l.push(v);
      if (hi - lo < 8 * MIN_SEP && v - lo >= MIN_SEP) l.push(v - MIN_SEP);
      if (hi - lo < 8 * MIN_SEP && hi - v >= MIN_SEP) l.push(v + MIN_SEP);
      for (var d = 8; d <= 400; d += 8) { if (v + d <= hi) l.push(v + d); if (v - d >= lo) l.push(v - d); if (v + d > hi && v - d < lo) break; }
      return l;
    }
    function plan(gr) {
      var f0 = gr.fl[0], A = extremo(gr.de, f0, "de"), B = extremo(gr.a, f0, "a");
      gr.A = A; gr.B = B;
      var sepV = A.r.y + A.r.h <= B.r.y + 4 || B.r.y + B.r.h <= A.r.y + 4;
      var sepH = A.r.x + A.r.w <= B.r.x + 4 || B.r.x + B.r.w <= A.r.x + 4;
      var baja = B.cy > A.cy, dcha = B.cx > A.cx, i, x, y, pts;
      var entre = self.entreZonas(gr.de, gr.a), nr, mal = function (q) { return pisa(q, gr) || (entre && entre(q)); };
      gr.entre = entre;
      var corta = function (q) {       // gira demasiado cerca de su punta o de su caja
        var u = q.length - 1, l = function (m, n) { return Math.abs(m[0] - n[0]) + Math.abs(m[1] - n[1]); };
        return l(q[u], q[u - 1]) < PUNTA - 0.01 || l(q[0], q[1]) < SALIDA - 0.01;
      };
      // Recta vertical.
      if (sepV) {
        var ra = rangoX(A), rb = rangoX(B), lo = Math.max(ra[0], rb[0]), hi = Math.min(ra[1], rb[1]);
        if (lo <= hi) {
          var pref = A.fx !== undefined ? A.fx : B.fx !== undefined ? B.fx : (A.r.w <= B.r.w ? A.cx : B.cx);
          var xs = barrido(lo, hi, pref);
          for (i = 0; i < xs.length; i++) {
            x = xs[i];
            pts = [[x, baja ? A.bot : A.top], [x, baja ? B.top : B.bot]];
            if (!mal(pts)) return { tipo: "recta", lados: [baja ? "abajo" : "arriba", baja ? "arriba" : "abajo"], pos: [x, x], pts: pts };
          }
        }
      }
      // Recta horizontal.
      if (sepH && !A.soloV && !B.soloV) {
        var ya = rangoY(A), yb = rangoY(B), lo2 = Math.max(ya[0], yb[0]), hi2 = Math.min(ya[1], yb[1]);
        if (lo2 <= hi2) {
          var pref2 = A.fy !== undefined ? A.fy : B.fy !== undefined ? B.fy : (A.r.h <= B.r.h ? A.cy : B.cy);
          var ys = barrido(lo2, hi2, pref2);
          for (i = 0; i < ys.length; i++) {
            y = ys[i];
            pts = [[dcha ? A.der : A.izq, y], [dcha ? B.izq : B.der, y]];
            if (!pisa(pts, gr)) return { tipo: "recta", lados: [dcha ? "derecha" : "izquierda", dcha ? "izquierda" : "derecha"], pos: [y, y], pts: pts };
          }
        }
      }
      // Un codo. c1: sale de lado y entra por arriba o por abajo; c2: sale por arriba o por abajo y entra de lado.
      var cands = [];
      if (!A.soloV) {
        var rb2 = B.fx !== undefined ? [B.fx, B.fx] : [B.r.x + 8, B.r.x + B.r.w - 8], ay = A.fy !== undefined ? A.fy : A.cy;
        barrido(rb2[0], rb2[1], B.fx !== undefined ? B.fx : B.cx).forEach(function (xe) {
          var sale = xe > A.r.x + A.r.w + 8 ? "derecha" : xe < A.r.x - 8 ? "izquierda" : null;
          if (!sale) return;
          if (baja ? B.top < ay + 12 : B.bot > ay - 12) return;
          var p1 = [sale === "derecha" ? A.der : A.izq, ay], q = [xe, baja ? B.top : B.bot];
          cands.push({ tipo: "codo", lados: [sale, baja ? "arriba" : "abajo"], pos: [ay, xe], pts: [p1, [xe, ay], q] });
        });
      }
      if (!B.soloV) {
        var ra2 = A.fx !== undefined ? [A.fx, A.fx] : [A.r.x + 8, A.r.x + A.r.w - 8], by = B.fy !== undefined ? B.fy : B.cy;
        barrido(ra2[0], ra2[1], A.fx !== undefined ? A.fx : A.cx).forEach(function (xs0) {
          var entra = xs0 < B.r.x - 8 ? "izquierda" : xs0 > B.r.x + B.r.w + 8 ? "derecha" : null;
          if (!entra) return;
          if (baja ? A.bot > by - 12 : A.top < by + 12) return;
          var p1 = [xs0, baja ? A.bot : A.top], q = [entra === "izquierda" ? B.izq : B.der, by];
          cands.push({ tipo: "codo", lados: [baja ? "abajo" : "arriba", entra], pos: [xs0, by], pts: [p1, [xs0, by], q] });
        });
      }
      // El último tramo deja sitio para la etiqueta, si la flecha la lleva.
      var ts0 = []; gr.fl.forEach(function (f) { if (f.t && ts0.indexOf(f.t) < 0) ts0.push(f.t); });
      var necesita = ts0.length ? anchoTexto(ts0.join(" · "), f0.llano ? T_LLANO : T_ETQ) + 6 + 12 + 2 * MIN_SEP : 0;
      var largo = function (pp) {
        var l = 0; for (var j = 0; j < pp.length - 1; j++) l += Math.abs(pp[j + 1][0] - pp[j][0]) + Math.abs(pp[j + 1][1] - pp[j][1]);
        var u = pp.length - 1, ult = Math.abs(pp[u][0] - pp[u - 1][0]) + Math.abs(pp[u][1] - pp[u - 1][1]);
        var hor = pp[u][1] === pp[u - 1][1];
        return l + (hor && ult < necesita ? 1000 : 0);
      };
      cands.sort(function (a, b) { return largo(a.pts) - largo(b.pts); });
      for (i = 0; i < cands.length; i++) if (!corta(cands[i].pts) && !mal(cands[i].pts)) return cands[i];
      // Dos codos por un carril libre: sale recta, cruza por un hueco y entra recta.
      var zs = [];
      if (sepV) {
        var ra3 = rangoX(A), rb3 = rangoX(B), y0 = baja ? A.bot + 12 : B.bot + 12, y1 = baja ? B.top - 12 : A.top - 12;
        if (y0 <= y1) {
          var xsA = barrido(ra3[0], ra3[1], A.fx !== undefined ? A.fx : A.cx).slice(0, 40), xsB = barrido(rb3[0], rb3[1], B.fx !== undefined ? B.fx : B.cx).slice(0, 40);
          var ysM = barrido(y0, y1, (y0 + y1) / 2);
          xsA.forEach(function (xa) { xsB.forEach(function (xb) { if (Math.abs(xa - xb) < 8) return; ysM.forEach(function (ym) {
            zs.push({ tipo: "z", lados: [baja ? "abajo" : "arriba", baja ? "arriba" : "abajo"], pts: [[xa, baja ? A.bot : A.top], [xa, ym], [xb, ym], [xb, baja ? B.top : B.bot]] });
          }); }); });
        }
      }
      if (sepH && !A.soloV && !B.soloV) {
        var ya3 = rangoY(A), yb3 = rangoY(B), x0 = dcha ? A.der + 12 : B.der + 12, x1 = dcha ? B.izq - 12 : A.izq - 12;
        if (x0 <= x1) {
          var ysA = barrido(ya3[0], ya3[1], A.fy !== undefined ? A.fy : A.cy).slice(0, 8), ysB = barrido(yb3[0], yb3[1], B.fy !== undefined ? B.fy : B.cy).slice(0, 8);
          barrido(x0, x1, (x0 + x1) / 2).forEach(function (xm) { ysA.forEach(function (ya) { ysB.forEach(function (yb) { if (Math.abs(ya - yb) < 8) return;
            zs.push({ tipo: "z", lados: [dcha ? "derecha" : "izquierda", dcha ? "izquierda" : "derecha"], pts: [[dcha ? A.der : A.izq, ya], [xm, ya], [xm, yb], [dcha ? B.izq : B.der, yb]] });
          }); }); });
        }
      }
      var desv = function (z) { var P = z.pts; return Math.abs(P[0][0] - (A.fx !== undefined ? A.fx : A.cx)) + Math.abs(P[3][0] - (B.fx !== undefined ? B.fx : B.cx)); };
      zs.sort(function (a, b) { return largo(a.pts) - largo(b.pts) || desv(a) - desv(b); });
      for (i = 0, nr = 0; i < zs.length && nr < 4000; i++) if (!corta(zs[i].pts) && ++nr && !mal(zs[i].pts)) return zs[i];
      // Por fuera de los contenedores, por un lado o por el otro: sale y entra de lado.
      if (entre && !A.soloV && !B.soloV) {
        var fs = [];
        [-1, 1].forEach(function (sg) {
          var ya4 = rangoY(A), yb4 = rangoY(B);
          barrido(ya4[0], ya4[1], A.fy !== undefined ? A.fy : A.cy).forEach(function (ya) {
            barrido(yb4[0], yb4[1], B.fy !== undefined ? B.fy : B.cy).forEach(function (yb) {
              var xc = carril(sg, ya, yb, 0), ld = sg < 0 ? "izquierda" : "derecha";
              fs.push({ tipo: "fuera", sg: sg, lados: [ld, ld], pts: [[sg < 0 ? A.izq : A.der, ya], [xc, ya], [xc, yb], [sg < 0 ? B.izq : B.der, yb]] });
            });
          });
        });
        // (su etiqueta cabe en cualquiera de sus tres tramos: aquí solo cuenta el largo)
        var coste = function (z) {
          var P = z.pts;
          return Math.abs(P[0][0] - P[1][0]) + Math.abs(P[1][1] - P[2][1]) + Math.abs(P[2][0] - P[3][0]) + 4 * (Math.abs(P[0][1] - A.cy) + Math.abs(P[3][1] - B.cy));
        };
        fs.sort(function (a, b) { return coste(a) - coste(b); });
        for (i = 0; i < fs.length; i++) if (!mal(fs[i].pts)) return fs[i];
      }
      // Lo que gira cerca, solo si no hay otra cosa (masAire abre luego el hueco).
      for (i = 0; i < cands.length; i++) if (!mal(cands[i].pts)) return cands[i];
      for (i = 0; i < zs.length && i < 4000; i++) if (!mal(zs[i].pts)) return zs[i];
      return { tipo: "libre" };
    }
    orden.sort(function (a, b) { return (RANGO[grupos[a].fl[0].tipo] || 1) - (RANGO[grupos[b].fl[0].tipo] || 1); });
    orden.forEach(function (k) { grupos[k].plan = plan(grupos[k]); });
    // Reparto: los extremos que comparten lado y quedan a menos de MIN_SEP se separan, ordenados por de dónde vienen.
    var lados = {};
    orden.forEach(function (k) {
      var gr = grupos[k], pl = gr.plan;
      if (pl.tipo === "libre") return;
      [0, 1].forEach(function (n) {
        var e = n === 0 ? gr.A : gr.B, otro = n === 0 ? gr.B : gr.A, ld = pl.lados[n];
        if (e.c.tipo === "segmento") return;
        var kk = e.id + "|" + ld, horiz = ld === "arriba" || ld === "abajo";
        var pos = n === 0 ? (pl.tipo === "codo" && !horiz ? pl.pts[0][1] : pl.pts[0][horiz ? 0 : 1]) : pl.pts[pl.pts.length - 1][horiz ? 0 : 1];
        // Orden sin cruces: las rectas, por la posición del otro extremo; en un codo que gira junto a este lado,
        // la que gira antes va más cerca del giro.
        var ord = horiz ? otro.cx : otro.cy;
        var giraAqui = pl.tipo === "codo" && ((n === 0 && horiz === (pl.lados[0] === "arriba" || pl.lados[0] === "abajo")) || (n === 1 && horiz === (pl.lados[1] === "arriba" || pl.lados[1] === "abajo")));
        if (giraAqui) {
          var P0 = pl.pts, j0 = n === 0 ? 0 : 2, L = Math.abs(P0[1][horiz ? 1 : 0] - P0[j0][horiz ? 1 : 0]);
          var dir = Math.sign(P0[n === 0 ? 2 : 0][horiz ? 0 : 1] - P0[1][horiz ? 0 : 1]);
          // Las que giran a un lado van antes que las que giran al otro; entre las del mismo lado, la que gira antes va por fuera.
          ord = dir * (10000 - L);
        }
        // Por fuera: lo que sube, arriba y, de ello, primero lo que va más cerca; lo que baja, debajo y al revés.
        if (pl.tipo === "fuera") {
          var dist = Math.abs(pl.pts[3][1] - pl.pts[0][1]);
          ord = (otro.cy < e.cy ? -1 : 1) * (10000 - dist);
        }
        (lados[kk] = lados[kk] || []).push({ gr: gr, n: n, pos: pos, orden: ord, horiz: horiz, e: e });
      });
    });
    Object.keys(lados).forEach(function (kk) {
      var todos = lados[kk];
      if (todos.length < 2) return;
      todos.sort(function (a, b) { return a.pos - b.pos; });
      // Grupos de extremos que quedan a menos de MIN_SEP: cada grupo se reparte por separado.
      var grupos2 = [[todos[0]]];
      for (var i = 1; i < todos.length; i++) {
        if (todos[i].pos - todos[i - 1].pos < MIN_SEP) grupos2[grupos2.length - 1].push(todos[i]); else grupos2.push([todos[i]]);
      }
      grupos2.forEach(function (l) {
        if (l.length < 2) return;
        l.sort(function (a, b) { return a.orden - b.orden; });
        var e = l[0].e, horiz = l[0].horiz;
        var lo = horiz ? e.r.x + 8 : e.r.y + 8, hi = horiz ? e.r.x + e.r.w - 8 : e.r.y + e.r.h - 8;
        if (self.plegadas[e.id]) { var c0 = horiz ? e.cx : e.fy; lo = c0 - (horiz ? 16 : 18); hi = c0 + (horiz ? 16 : 0); }   // de lado, por encima del «+»
        var sp = Math.min(MIN_SEP, (hi - lo) / (l.length - 1));
        var media = l.reduce(function (t, it) { return t + it.pos; }, 0) / l.length;
        var copia = l.map(function (it) { return { tipo: it.gr.plan.tipo, pts: it.gr.plan.pts.map(function (q) { return q.slice(); }) }; });
        function aplicar(ini) {
          var ok = true;
          l.forEach(function (it, i) {
            var pl = it.gr.plan; pl.tipo = copia[i].tipo; pl.pts = copia[i].pts.map(function (q) { return q.slice(); });
            var v = ini + i * sp, P = pl.pts, j = it.n === 0 ? 0 : P.length - 1;
            if (it.horiz) P[j][0] = v; else P[j][1] = v;
            if (pl.tipo === "recta") {
              var otroE = it.n === 0 ? it.gr.B : it.gr.A, r = it.horiz ? rangoX(otroE) : rangoY(otroE), jo = P.length - 1 - j;
              if ((otroE.fx === undefined || self.plegadas[otroE.id]) && v >= r[0] && v <= r[1]) { if (it.horiz) P[jo][0] = v; else P[jo][1] = v; if (pisa(P, it.gr)) ok = false; }
              else { pl.tipo = "puertos"; ok = false; }
            } else if (pl.tipo === "codo") {
              if (it.horiz) P[1][0] = v; else P[1][1] = v;
              if (pisa(P, it.gr)) ok = false;
            } else if (pl.tipo === "z" || pl.tipo === "fuera") {
              var jj = j === 0 ? 1 : P.length - 2;
              if (it.horiz) P[jj][0] = v; else P[jj][1] = v;
              if (pisa(P, it.gr)) ok = false;
            }
          });
          return ok;
        }
        // Se prueba el reparto centrado y, si algo pisa, desplazado hacia uno u otro lado.
        var base = Math.max(lo, Math.min(hi - sp * (l.length - 1), media - sp * (l.length - 1) / 2)), hecho = false;
        for (var d = 0; d <= 84 && !hecho; d += 2) {
          [base - d, base + d].forEach(function (ini) {
            if (hecho || ini < lo - 0.01 || ini + sp * (l.length - 1) > hi + 0.01) return;
            if (aplicar(ini)) hecho = true;
          });
        }
        if (!hecho) { aplicar(base); l.forEach(function (it) { if (it.gr.plan.tipo !== "recta" || pisa(it.gr.plan.pts, it.gr)) it.gr.plan.tipo = "puertos"; }); }
      });
    });
    // Los carriles de fuera, uno por flecha: el más corto, el más cerca de los contenedores. Dos que no coinciden en altura
    // (a MIN_SEP o más) comparten carril.
    var puestos = [];
    orden.map(function (k) { return grupos[k]; }).filter(function (gr) { return gr.plan.tipo === "fuera"; }).sort(function (a, b) {
      return Math.abs(a.plan.pts[3][1] - a.plan.pts[0][1]) - Math.abs(b.plan.pts[3][1] - b.plan.pts[0][1]);
    }).forEach(function (gr) {
      var P = gr.plan.pts, sg = gr.plan.sg, m = MIN_SEP / 2 - 0.1, y0 = Math.min(P[0][1], P[3][1]) - m, y1 = Math.max(P[0][1], P[3][1]) + m, k = 0, x;
      for (;; k++) {
        x = carril(sg, P[0][1], P[3][1], k);
        // una caja que sobresale de los contenedores también pide su tramo recto
        x = sg < 0 ? Math.min(x, P[0][0] - SALIDA, P[3][0] - PUNTA) : Math.max(x, P[0][0] + SALIDA, P[3][0] + PUNTA);
        if (!puestos.some(function (q) { return Math.abs(q[0] - x) < CARRIL - 0.01 && q[1] < y1 && q[2] > y0; })) break;
      }
      puestos.push([x, y0, y1]);
      P[1][0] = P[2][0] = x;
    });
    var DIRL = { arriba: [1, 3], abajo: [3, 1], izquierda: [0, 2], derecha: [2, 0] };
    // Los puntos ya usados de cada lado de cada caja: ninguna flecha toma uno a menos de MIN_SEP de otro, salvo si en
    // ninguno de sus lados queda sitio.
    var anclas = {};
    function anotar(id, ld, v) { (anclas[id + "|" + ld] = anclas[id + "|" + ld] || []).push(v); }
    function anotarRuta(gr, pts) {
      var u = pts.length - 1;
      [[gr.A, pts[0], pts[1]], [gr.B, pts[u], pts[u - 1]]].forEach(function (it) {
        var e = it[0], a = it[1], b = it[2], v = a[0] === b[0];
        anotar(e.id, v ? (b[1] < a[1] ? "arriba" : "abajo") : (b[0] < a[0] ? "izquierda" : "derecha"), v ? a[0] : a[1]);
      });
    }
    function todosLados(e, llegada, justo) {
      var l = [];
      ["arriba", "abajo", "izquierda", "derecha"].forEach(function (ld) {
        var horiz = ld === "arriba" || ld === "abajo";
        if (e.soloV && !horiz) return;
        var pref = horiz ? (e.fx !== undefined ? e.fx : e.cx) : (e.fy !== undefined ? e.fy : e.cy);
        var rg = horiz ? rangoX(e) : rangoY(e), usados = anclas[e.id + "|" + ld] || [];
        if (self.plegadas[e.id]) rg = horiz ? [pref - 16, pref + 16] : [pref - 16, pref];
        var libres = barrido(rg[0], rg[1], pref).filter(function (v) { return !usados.some(function (u) { return Math.abs(u - v) < MIN_SEP - 0.01; }); });
        if (!libres.length && !justo) return;
        (libres.length ? libres.slice(0, 3) : [pref]).forEach(function (v, i) {
          var pt = puerto(horiz ? [v, ld === "arriba" ? e.top : e.bot] : [ld === "izquierda" ? e.izq : e.der, v], DIRL[ld][llegada ? 0 : 1], llegada);
          pt.coste = 4 * i;
          l.push(pt);
        });
      });
      return l;
    }
    function buscar(gr, sal, lle) { return self.enrutar(sal, lle, [gr.de, gr.a], alto, gr.entre); }
    // Se pasa de largo y vuelve: dos tramos seguidos en sentidos contrarios, casi pegados.
    function gancho(q) {
      for (var i = 0; i + 3 < q.length; i++) {
        var a = q[i], b = q[i + 1], c = q[i + 2], d = q[i + 3];
        if ((b[0] - a[0]) * (d[0] - c[0]) + (b[1] - a[1]) * (d[1] - c[1]) < 0 && Math.abs(c[0] - b[0]) + Math.abs(c[1] - b[1]) < 16) return true;
      }
      return false;
    }
    // Un escalón de pocos píxeles sobra: se quita alineando sus dos tramos, también corriendo el punto de salida o de
    // llegada, si con eso la flecha no pisa nada ni se pega a otra.
    function enderezar(q, gr) {
      function pegada(t) {
        return orden.some(function (k) {
          var o = grupos[k];
          return o !== gr && o.pts && o.pts.some(function (b, j) {
            if (!j) return false;
            var a = o.pts[j - 1];
            return t.some(function (d, i) {
              if (!i) return false;
              var c = t[i - 1], e = a[0] === b[0] ? 0 : 1;
              return c[e] === d[e] && a[e] === b[e] && Math.abs(c[e] - a[e]) < 8 && Math.min(Math.max(a[1 - e], b[1 - e]), Math.max(c[1 - e], d[1 - e])) - Math.max(Math.min(a[1 - e], b[1 - e]), Math.min(c[1 - e], d[1 - e])) > 4;
            });
          });
        });
      }
      function cabe(E, p, sig) {       // el punto, en su lado y con su sitio
        var v = p[0] === sig[0], rg = v ? rangoX(E) : rangoY(E), x = v ? p[0] : p[1];
        var ld = v ? (sig[1] < p[1] ? "arriba" : "abajo") : (sig[0] < p[0] ? "izquierda" : "derecha");
        return x >= rg[0] && x <= rg[1] && !(anclas[E.id + "|" + ld] || []).some(function (w) { return Math.abs(w - x) < MIN_SEP - 0.01; });
      }
      for (var i = 1; i + 2 < q.length; i++) {
        var e = q[i][0] === q[i + 1][0] ? 1 : 0, largo = Math.abs(q[i][e] - q[i + 1][e]);
        if (largo >= 16 || (q[i][1 - e] - q[i - 1][1 - e]) * (q[i + 2][1 - e] - q[i + 1][1 - e]) <= 0) continue;
        for (var m = 0; m < 2; m++) {
          var t = q.map(function (a) { return a.slice(); }), u = t.length - 1;
          if (m) t[i + 2][e] = t[i + 1][e] = q[i][e]; else t[i - 1][e] = t[i][e] = q[i + 1][e];
          if (m ? i + 2 < u && q[i + 3][e] !== undefined && (q[i + 3][e] - q[i][e]) * (q[i + 3][e] - q[i + 2][e]) <= 0 : i - 1 > 0 && (q[i - 2][e] - q[i + 1][e]) * (q[i - 2][e] - q[i - 1][e]) <= 0) continue;
          if (i - 1 === 0 && !m && !cabe(gr.A, t[0], t[1])) continue;
          if (i + 2 === u && m && !cabe(gr.B, t[u], t[u - 1])) continue;
          if (pisa(t, gr) || (gr.entre && gr.entre(t)) || pegada(t)) continue;
          return enderezar(limpiar(t), gr);
        }
      }
      return q;
    }
    function largoDe(q) { for (var l = 0, i = 1; i < q.length; i++) l += Math.abs(q[i][0] - q[i - 1][0]) + Math.abs(q[i][1] - q[i - 1][1]); return l; }
    // Primero, las que ya tienen su ruta; luego, con lo que dejan libre, las que hay que buscar.
    orden.forEach(function (k) {
      var pl = grupos[k].plan;
      if (pl.tipo !== "libre" && pl.tipo !== "puertos") { grupos[k].pts = limpiar(pl.pts); anotarRuta(grupos[k], grupos[k].pts); }
    });
    orden.forEach(function (k) {
      var gr = grupos[k], f0 = gr.fl[0], pts = gr.pts;
      for (var v = 0; !pts && v < 2; v++) {
        // con sus tramos rectos enteros, salvo si eso obliga a dar un rodeo
        corto = false;
        pts = buscar(gr, todosLados(gr.A, false, v > 0), todosLados(gr.B, true, v > 0));
        corto = true;
        var cortas = buscar(gr, todosLados(gr.A, false, v > 0), todosLados(gr.B, true, v > 0));
        if (cortas && (!pts || largoDe(pts) > largoDe(cortas) + 40 || gancho(limpiar(pts)))) pts = cortas;
      }
      corto = false;
      if (!pts) return;
      if (!gr.pts) { pts = enderezar(limpiar(pts), gr); anotarRuta(gr, pts); }
      trazoDe = [gr.de, gr.a];
      trazar(pts, f0.tipo, gr.de);
      gr.pts = pts;
    });
    // Las etiquetas, cuando ya están todas las flechas: así ninguna estorba el camino de otra.
    orden.forEach(function (k) {
      var gr = grupos[k], f0 = gr.fl[0], ts = [];
      if (!gr.pts) return;
      gr.fl.forEach(function (f) { if (f.t && ts.indexOf(f.t) < 0) ts.push(f.t); });
      if (ts.length) {
        var t = ts.join(" · "), sitio = self.sitioEtiqueta(gr.pts, t, f0.llano ? T_LLANO : T_ETQ);
        if (!sitio) self.sinSitio.push([gr.de, gr.a]);
        if (sitio) etiqueta(sitio.x, sitio.y, t, f0.tipo, sitio.anc, f0.llano, gr.pts);
      }
    });
    pendientes.forEach(function (fn) { fn(); });
    // Puertas, equipos, nodos y piezas.
    s.cajas.forEach(function (c) {
      if (c.tipo === "zona" || c.tipo === "region" || c.tipo === "segmento" || c.tipo === "nube" || self.oculta(c.id)) return;
      var r = self.rect(c);
      if (c.tipo === "pieza") {
        var gp = el("g", {}, capaCajas);
        if (c.forma === "nube") {
          nube(gp, r.x, r.y, r.w, r.h, "fill:var(--pagina);stroke:var(--texto-suave);stroke-width:1.6");
          icono(gp, c.icono, r.x + r.w / 2 - 10, r.y + r.h * 0.42, 20, PL);
        } else {
          icono(gp, c.icono, r.x, r.y, r.w, c.foco ? PL : "var(--texto)");
        }
        var my = r.y + r.h / 2, lx, an;
        if (c.lado === "der") { lx = r.x + r.w + 12; an = null; } else if (c.lado === "abajo") { lx = r.x + r.w / 2; an = "middle"; } else { lx = r.x - 12; an = "end"; }
        if (c.lado === "abajo") {
          texto(gp, lx, r.y + r.h + 18, c.nombre, T_PIEZA, an);
          if (c.texto) texto(gp, lx, r.y + r.h + 34, c.texto, T_LLANO, an);
        } else {
          texto(gp, lx, my - 2, c.nombre, T_PIEZA, an);
          if (c.texto) texto(gp, lx, my + 15, c.texto, T_LLANO, an);
        }
        return;
      }
      if (self.plegadas[c.id]) { self.dibujarPlegada(capaCajas, c); return; }
      var g = el("g", {}, capaCajas);
      if (c.tipo === "equipo") {
        var est = c.estilo || "foco", fc = est === "foco" || est === "func";
        el("rect", { x: r.x, y: r.y, width: r.w, height: r.h, rx: 6, style: CAJA[est] }, g);
        icono(g, c.icono, c.etq[0], r.y + 12, 20, fc ? PL : "var(--texto-suave)");
        texto(g, c.etq[0] + 28, r.y + 19, c.nombre, fc ? T_ZONA.replace(ROT, PT) : T_ZONA);
        if (c.reglas) texto(g, c.etq[0] + 28, r.y + 35, c.reglas, fc ? T_ETQ.replace("var(--texto-suave)", PT) : T_ETQ);
        if (c.nota) texto(g, c.etq[0] + 28, r.y + 51, c.nota, T_NOTA);
        if (c.plegable) { circulo(g, r.x + r.w - 11, r.y + 11); self.control(g, c, false); }
        return;
      }
      if (c.tipo === "puerta") {
        el("rect", { x: r.x, y: r.y, width: r.w, height: r.h, rx: 4, style: CAJA.foco }, g);
        c.celdas.forEach(function (cel, i) {
          if (i > 0) el("line", { x1: cel.x1, y1: r.y, x2: cel.x1, y2: r.y + r.h, style: "stroke:" + PL + ";stroke-width:1" }, g);
          if (cel.nuevo) el("rect", { x: cel.x1 + 4, y: r.y + 4, width: cel.x2 - cel.x1 - 8, height: r.h - 8, rx: 2, style: "fill:none;stroke:var(--texto-tenue);stroke-dasharray:3 2" }, g);
          if (cel.icono) {
            var ancho = 20 + cel.t.length * 5.9, x0 = (cel.x1 + cel.x2) / 2 - ancho / 2;
            icono(g, cel.icono, x0, r.y + 8, 16, PL);
            texto(g, x0 + 21, r.y + 20, cel.t, T_ZONA.replace(ROT, PT));
          } else {
            texto(g, (cel.x1 + cel.x2) / 2, r.y + 20, cel.t, cel.nuevo ? T_ETQ : T_ETQ.replace("var(--texto-suave)", PT), "middle");
          }
        });
        if (c.plegable) {
          el("rect", { x: r.x + r.w, y: r.y + r.h / 2 - 12, width: 22, height: 24, style: "fill:transparent" }, g);
          circulo(g, r.x + r.w + 11, r.y + r.h / 2);
          self.control(g, c, false);
        }
        return;
      }
      el("rect", { x: r.x, y: r.y, width: r.w, height: r.h, rx: 6, style: CAJA[c.estilo || "normal"] }, g);
      var colorIc = c.estilo === "foco" ? PL : "var(--texto-suave)";
      if (c.lineas) {
        icono(g, c.icono, r.x + 10, r.y + 10, 20, colorIc);
        texto(g, r.x + 38, r.y + 25, c.nombre, T_NOMBRE);
        c.lineas.forEach(function (l, i) {
          var ty = r.y + 48 + i * 16;
          var tt = el("text", { x: r.x + 12, y: ty, style: T_LIN }, g);
          var k = el("tspan", { style: "fill:var(--texto-tenue)" }, tt); k.textContent = l[0] + " ";
          var v = el("tspan", { style: l[2] ? "fill:" + PT + ";font-weight:700" : null }, tt); v.textContent = l[1];
        });
      } else if (c.detalle) {
        icono(g, c.icono, r.x + 10, r.y + 14, 20, colorIc);
        texto(g, r.x + 38, r.y + 20, c.nombre, T_NOMBRE);
        texto(g, r.x + 38, r.y + 37, c.detalle, c.mono ? T_LIN : T_DET);
      } else if (r.h <= 40) {
        // Caja baja de una sola línea: icono más pequeño y la marca a media altura, para que el nombre quepa.
        icono(g, c.icono, r.x + 8, r.y + r.h / 2 - 8, 16, colorIc);
        texto(g, r.x + 29, r.y + r.h / 2 + 5, c.nombre, T_NOMBRE.replace("14px", "13px"));
        if (c.plegable) { circulo(g, r.x + r.w - 10, r.y + r.h / 2); self.control(g, c, false); }
        return;
      } else {
        icono(g, c.icono, r.x + 10, r.y + r.h / 2 - 10, 20, colorIc);
        texto(g, r.x + 36, r.y + r.h / 2 + 5, c.nombre, T_NOMBRE);
      }
      if (c.plegable) { circulo(g, r.x + r.w - 11, r.y + 11); self.control(g, c, false); }
    });
    // Leyenda y alto.
    var h = alto;
    if (s.leyenda.length) el("line", { x1: 8, y1: h + 4, x2: 392, y2: h + 4, style: "stroke:var(--linea);stroke-width:1" }, svg);
    s.leyenda.forEach(function (it, i) {
      var x = 8 + (i % 2) * 196, y = h + 26 + Math.floor(i / 2) * 22;
      if (it[0] === "caja") el("rect", { x: x, y: y - 9, width: 28, height: 12, rx: 2, style: "fill:color-mix(in srgb,var(--fondo) 55%,var(--pagina));stroke:" + PL + ";stroke-width:1.6" }, svg);
      else if (it[0] === "func") el("rect", { x: x, y: y - 9, width: 28, height: 12, rx: 2, style: CAJA.func }, svg);
      else if (it[0] === "ext") el("rect", { x: x, y: y - 9, width: 28, height: 12, rx: 2, style: "fill:none;stroke:var(--texto-tenue);stroke-width:1.2" }, svg);
      else if (it[0] === "zona") el("rect", { x: x, y: y - 9, width: 28, height: 12, rx: 3, style: "fill:none;stroke:" + ZONA + ";stroke-width:1.2;stroke-dasharray:5 3" }, svg);
      else if (it[0] === "seg") el("path", { d: "M" + x + "," + (y - 3) + " H" + (x + 28), style: "stroke:" + ROT + ";stroke-width:2.6;stroke-linecap:round" }, svg);
      else el("path", { d: "M" + x + "," + (y - 3) + " H" + (x + 28), style: FLECHA[it[0]][0] }, svg);
      texto(svg, x + 36, y + 1, it[1], T_DET);
    });
    var total = s.leyenda.length ? h + 16 + Math.ceil(s.leyenda.length / 2) * 22 : h + 8;
    // El ancho: el de la colocación y, a cada lado, lo que piden los carriles de fuera y sus etiquetas.
    var xi = 0, xd = 400;
    self.trazos.forEach(function (t) { t.forEach(function (q) { xi = Math.min(xi, q[0] - 8); xd = Math.max(xd, q[0] + 8); }); });
    self.mascaras.forEach(function (m) { xi = Math.min(xi, m.x - 4); xd = Math.max(xd, m.x + m.w + 4); });
    this.ladosUsados = [-xi, xd - 400];
    xi = -Math.max(-xi, this.lados[0]); xd = 400 + Math.max(xd - 400, this.lados[1]);
    if (xi < 0 || xd > 400) anchas.forEach(function (it) {
      if (it[1] === "r") { it[0].setAttribute("x", xi); it[0].setAttribute("width", xd - xi); }
      else if (it[1] === "i") it[0].setAttribute("x1", xi); else it[0].setAttribute("x2", xd);
    });
    svg.setAttribute("viewBox", xi + " 0 " + (xd - xi) + " " + total);
    svg.style.maxWidth = xd - xi > 400 ? Math.round((xd - xi) * 1.1) + "px" : "";
    this.altoTotal = total;
  };
  function limpiar(pts) {
    var r = [];
    pts.forEach(function (p) {
      var u = r[r.length - 1];
      if (u && Math.abs(u[0] - p[0]) < 0.01 && Math.abs(u[1] - p[1]) < 0.01) return;
      r.push(p);
    });
    var s = [];
    r.forEach(function (p) {
      if (s.length >= 2) {
        var a = s[s.length - 2], b = s[s.length - 1];
        if ((Math.abs(a[0] - b[0]) < 0.01 && Math.abs(b[0] - p[0]) < 0.01) || (Math.abs(a[1] - b[1]) < 0.01 && Math.abs(b[1] - p[1]) < 0.01)) s.pop();
      }
      s.push(p);
    });
    return s;
  }
  function trazado(pts) {
    var d = "M" + pts[0][0] + "," + pts[0][1];
    for (var i = 1; i < pts.length - 1; i++) {
      var a = pts[i - 1], b = pts[i], c = pts[i + 1];
      var l1 = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]), l2 = Math.abs(c[0] - b[0]) + Math.abs(c[1] - b[1]);
      var r = Math.min(8, l1 / 2, l2 / 2);
      var u1 = [(b[0] - a[0]) / l1, (b[1] - a[1]) / l1], u2 = [(c[0] - b[0]) / l2, (c[1] - b[1]) / l2];
      d += " L" + (b[0] - u1[0] * r) + "," + (b[1] - u1[1] * r) + " Q" + b[0] + "," + b[1] + " " + (b[0] + u2[0] * r) + "," + (b[1] + u2[1] * r);
    }
    var z = pts[pts.length - 1];
    return d + " L" + z[0] + "," + z[1];
  }
  function iniciar() {
    Array.prototype.forEach.call(DOC.querySelectorAll("figure[data-esquema]"), function (f) {
      if (f._esq || f.hasAttribute("data-motor-error")) return;
      // Si no se puede dibujar, al lector no se le enseña nada: la figura se oculta con el motivo en data-motor-error,
      // como en motor.js; lo leen el generador, que entonces no deja la página, y comprobar_diagramas.py.
      try { f._esq = new Figura(f); } catch (e) {
        f.setAttribute("data-motor-error", String(e && e.message || e));
        f.style.display = "none";
      }
    });
    // Pestañas de las vistas: una sola visible; flechas, Inicio y Fin para moverse.
    Array.prototype.forEach.call(DOC.querySelectorAll("[data-vistas]"), function (v) {
      if (v._vistas) return;
      v._vistas = true;
      var tabs = Array.prototype.slice.call(v.querySelectorAll('[role="tab"]'));
      function elegir(t, foco) {
        tabs.forEach(function (o) {
          var sel = o === t;
          o.setAttribute("aria-selected", sel ? "true" : "false");
          o.tabIndex = sel ? 0 : -1;
          DOC.getElementById(o.getAttribute("aria-controls")).hidden = !sel;
        });
        if (foco) t.focus();
      }
      tabs.forEach(function (t, i) {
        t.addEventListener("click", function () { elegir(t, false); });
        t.addEventListener("keydown", function (e) {
          var j = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : e.key === "Home" ? 0 : e.key === "End" ? tabs.length - 1 : null;
          if (j === null) return;
          e.preventDefault();
          elegir(tabs[(j + tabs.length) % tabs.length], true);
        });
      });
    });
  }
  var api = { iniciar: iniciar, colocar: colocar, Figura: Figura, usarDocumento: function (d) { DOC = d; } };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else {
    raiz.sfEsquemas = api;
    if (DOC.readyState === "loading") DOC.addEventListener("DOMContentLoaded", iniciar); else iniciar();
    // Una sección sustituida por su versión nueva trae sus figuras sin dibujar (tools/kit_documentos/actualizar.js).
    (raiz.sfAlActualizar = raiz.sfAlActualizar || []).push({ nombre: "esquemas", reiniciar: iniciar });
  }
})(this);
