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
  // Con flujos (tarea 576), cada flecha lleva el color del suyo; lo nuevo o previsto, discontinuo («-d»).
  var FLUJO = { segundo: ["var(--segundo)", "var(--segundo)"], acento: [PL, PT], morado: ["var(--b-morado,#9333ea)", "var(--b-morado,#9333ea)"],
    verde: ["var(--b-verde,#15803d)", "var(--b-verde,#15803d)"], fondo: ["var(--texto-suave)", "var(--texto-suave)"] };
  Object.keys(FLUJO).forEach(function (k) {
    var e = "fill:none;stroke:" + FLUJO[k][0] + ";stroke-width:" + (k === "fondo" ? 1.2 : 1.6);
    FLECHA["c-" + k] = [e, "c-" + k]; FLECHA["c-" + k + "-d"] = [e + ";stroke-dasharray:5 4", "c-" + k];
  });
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
    var flechas = d.flechas.map(function (f) { return { de: f.de, a: f.a, tipo: f.tipo, t: [f.paso, f.etq].filter(Boolean).join(" ") || null, llano: !!f.llano,
      trazo: f.flujo ? "c-" + (f.color || "fondo") + (f.disc ? "-d" : "") : f.tipo }; });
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
    this.conFicha = {};
    Array.prototype.forEach.call(fig.querySelectorAll("[data-ficha]"), function (f) { self.conFicha[f.getAttribute("data-ficha")] = true; });
    var pl0 = inicio(this.datos.cajas, fig.getAttribute("data-inicial"));
    s.cajas.forEach(function (c) { if (c.plegable && pl0[c.id]) self.plegadas[c.id] = true; });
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
  // Lo que tiene ficha la abre al pulsarlo (assets/diagramas.js), y se pliega o se despliega con su marca, aparte.
  Figura.prototype.marcaDe = function (g, capa, c, x, y, plegada) {
    var pinta = plegada ? marca : circulo;
    if (!this.conFicha[c.id]) { pinta(g, x, y); this.control(g, c, plegada); return; }
    g.setAttribute("class", (g.getAttribute("class") || "") + " d-nodo"); g.setAttribute("data-nodo", c.id);
    var b = el("g", { "class": "esq-plega" }, capa);
    el("rect", { "class": "esq-toque", x: x - 14, y: y - 14, width: 28, height: 28, style: "fill:transparent;stroke:none" }, b);
    pinta(b, x, y); this.control(b, c, plegada);
  };
  function toque(g, rs) {
    el("path", { "class": "d-caja d-toque", style: "fill:transparent;stroke:none",
      d: rs.map(function (r) { return "M" + r.x + "," + r.y + "h" + r.w + "v" + r.h + "h" + -r.w + "z"; }).join("") }, g);
  }
  Figura.prototype.dibujarPlegada = function (capa, c) {
    var k = this.chip(c), g = el("g", { "class": "esq-chip" }, capa);
    var color = (c.estilo === "foco" || c.estilo === "func" || c.tipo === "puerta") ? PL : "var(--texto)";
    // se pulsa en el icono y en su nombre; las flechas llegan al icono
    toque(g, [{ x: k.cx - IC / 2 - 3, y: k.hit.y, w: IC + 6, h: IC + 6 }, { x: k.hit.x, y: k.ib + 3, w: k.hit.w, h: k.hit.y + k.hit.h - k.ib - 3 }]);
    // En el borde de una zona, el icono corta su línea.
    if (c.sobre && this.fronteras.indexOf(k.linea) < 0) el("rect", { x: k.cx - IC / 2 - 2, y: k.it, width: IC + 4, height: IC, style: "fill:var(--pagina)" }, g);
    icono(g, c.iconoPlegado || c.icono, k.cx - IC / 2, k.it, IC, color);
    texto(g, k.cx, k.ny, k.et.nombre, T_NOMBRE, "middle");
    if (k.et.dato) texto(g, k.cx, k.dy, k.et.dato, T_DET, "middle");
    this.marcaDe(g, capa, c, k.cx + IC / 2 + 8, k.ib - 6, true);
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
    if (this.fig._alDibujar) this.fig._alDibujar(this.svg);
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
    Object.keys(FLUJO).forEach(function (k) {
      if (!s.flechas.some(function (f) { return f.trazo && f.trazo.replace(/-d$/, "") === "c-" + k; })) return;
      var mk = el("marker", { id: p + "-mc-" + k, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 8.4, markerHeight: 8.4, markerUnits: "userSpaceOnUse", orient: "auto-start-reverse" }, defs);
      el("path", { d: "M0,0 L10,5 L0,10 z", style: "fill:" + FLUJO[k][0] }, mk);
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
          flechas.push({ de: z.id, a: d.id, tipo: t, trazo: t, soloPlegada: z.id });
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
      var fl = /^c-([a-z]+)/.exec(tipo), col = fl && fl[1] !== "fondo" ? FLUJO[fl[1]][1] : null;
      var est = col ? (llano ? T_LLANO : T_ETQ).replace("var(--texto-suave)", col) : llano ? T_LLANO : (tipo === "p" ? T_ETQ.replace("var(--texto-suave)", PT) : T_ETQ);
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
      el("path", { d: trazado(pts), "data-de": trazoDe[0], "data-a": trazoDe[1], style: est[0], "marker-end": est[1] ? "url(#" + p + "-m" + est[1] + ")" : null }, capaFlechas);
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
      trazar(pts, f0.trazo, gr.de);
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
        if (sitio) etiqueta(sitio.x, sitio.y, t, f0.trazo, sitio.anc, f0.llano, gr.pts);
      }
    });
    pendientes.forEach(function (fn) { fn(); });
    // Puertas, equipos, nodos y piezas.
    s.cajas.forEach(function (c) {
      if (c.tipo === "zona" || c.tipo === "region" || c.tipo === "segmento" || c.tipo === "nube" || self.oculta(c.id)) return;
      var r = self.rect(c);
      if (c.tipo === "pieza") {
        var gp = el("g", {}, capaCajas);
        toque(gp, self.ocupa(c));
        if (self.conFicha[c.id]) { gp.setAttribute("class", "d-nodo"); gp.setAttribute("data-nodo", c.id); }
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
        el("rect", { x: r.x, y: r.y, width: r.w, height: r.h, rx: 6, "class": "d-caja", style: CAJA[est] }, g);
        icono(g, c.icono, c.etq[0], r.y + 12, 20, fc ? PL : "var(--texto-suave)");
        texto(g, c.etq[0] + 28, r.y + 19, c.nombre, fc ? T_ZONA.replace(ROT, PT) : T_ZONA);
        if (c.reglas) texto(g, c.etq[0] + 28, r.y + 35, c.reglas, fc ? T_ETQ.replace("var(--texto-suave)", PT) : T_ETQ);
        if (c.nota) texto(g, c.etq[0] + 28, r.y + 51, c.nota, T_NOTA);
        if (c.plegable) self.marcaDe(g, capaCajas, c, r.x + r.w - 11, r.y + 11, false);
        return;
      }
      if (c.tipo === "puerta") {
        el("rect", { x: r.x, y: r.y, width: r.w, height: r.h, rx: 4, "class": "d-caja", style: CAJA.foco }, g);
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
          self.marcaDe(g, capaCajas, c, r.x + r.w + 11, r.y + r.h / 2, false);
        }
        return;
      }
      el("rect", { x: r.x, y: r.y, width: r.w, height: r.h, rx: 6, "class": "d-caja", style: CAJA[c.estilo || "normal"] }, g);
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
        if (c.plegable) self.marcaDe(g, capaCajas, c, r.x + r.w - 10, r.y + r.h / 2, false);
        return;
      } else {
        icono(g, c.icono, r.x + 10, r.y + r.h / 2 - 10, 20, colorIc);
        texto(g, r.x + 36, r.y + r.h / 2 + 5, c.nombre, T_NOMBRE);
      }
      if (c.plegable) self.marcaDe(g, capaCajas, c, r.x + r.w - 11, r.y + 11, false);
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
  // ── Esquemas por niveles (tarea 576; decisiones 591, 594, 597 y 598): los que declaran sus flujos ──
  // El modelo es la figura que el propietario dio por perfecta (598). Reglas generales, las mismas para cualquier esquema:
  // 1. Niveles: lo que sigue a una pieza, un nivel más abajo; las ramas de un reparto y las piezas hermanas, en la misma fila,
  //    aunque una sea carpeta y otra pieza. Lo que vuelve no baja de nivel.
  // 2. Columnas: la fila con más piezas reparte el ancho; lo demás se pone en el eje de lo que une.
  // 3. Cada flecha, un solo tramo vertical (su carril) y, como mucho, un codo a cada lado. El carril, el juego de todos que
  //    menos cruza, pisa y se aleja; su etiqueta, al lado, en la banda entre dos filas; su condición, junto a su destino.
  // 4. Plegar no mueve nada de lado: solo cambia el alto de las filas. Nada se coloca a mano en los datos.
  // Decisión provisional del reparto de laterales (591 frente a 598): la flecha entre carpetas apiladas va por dentro de los
  // marcos, a MARGEN de ellos, como la figura aprobada. Con false, por fuera de todas las carpetas, como pide la 591.
  var LATERAL_POR_DENTRO = true;
  var MARGEN = 10, SEPARA = 220;
  var ANCHA = { p: "a", W: 860, MAX: 860, clase: "ancho solo-ancho", lado: 63, letras: 24, sub: 44, caja: 127, marco: 4, ancho: true };
  var ESTRECHA = { p: "e", W: 400, MAX: 480, clase: "vertical solo-estrecho", lado: 47, letras: 13, sub: 22, caja: 59, marco: 2, ancho: false };
  var AL = 48, AL2 = 62, CAB = 32, BANDA = 58, PADZ = 12;
  var PASO_LINEA = 12, GROSOR = 13;                 // entre líneas de una etiqueta; entre dos flechas de un mismo lado de un icono

  function escapar(t) { return String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function cortes(t) { return (t || "").split("//").map(function (x) { return x.trim(); }).filter(Boolean); }
  // Las líneas de un texto: donde dice el autor (« // ») y, en lo que no cabe, entre palabras.
  function partir(t, max) {
    var out = [];
    cortes(t).forEach(function (l) {
      var linea = "";
      l.split(" ").forEach(function (w) {
        if (linea && (linea + " " + w).length > max) { out.push(linea); linea = w; } else linea = linea ? linea + " " + w : w;
      });
      if (linea) out.push(linea);
    });
    return out;
  }
  function unicos(l) { return l.filter(function (x, i) { return l.indexOf(x) === i; }); }

  // El nivel de cada cosa de una misma caja, según las flechas entre ellas. reparte: la que reparte, cuyas ramas van a la par.
  function nivelar(ids, pares, reparte) {
    var d = {}, niv = {}, llega = {};
    ids.forEach(function (a) { llega[a] = {}; });
    pares.forEach(function (p) { llega[p[0]][p[1]] = 1; });
    ids.forEach(function (k) { ids.forEach(function (a) { if (llega[a][k]) ids.forEach(function (b) { if (llega[k][b]) llega[a][b] = 1; }); }); });
    var origen = unicos(pares.map(function (p) { return p[0]; }));
    function inundar(cola) {
      while (cola.length) {
        var u = cola.shift();
        pares.forEach(function (p) { if (p[0] === u && d[p[1]] === undefined) { d[p[1]] = d[u] + 1; cola.push(p[1]); } });
      }
    }
    // Se empieza por lo que nadie alcanza desde fuera de su ciclo; en un ciclo, por donde sale su primera flecha.
    var raices = [];
    origen.forEach(function (a) {
      if (ids.some(function (b) { return llega[b][a] && !llega[a][b]; })) return;
      if (raices.some(function (r) { return llega[r][a] && llega[a][r]; })) return;
      raices.push(a);
    });
    raices.forEach(function (r) { d[r] = 0; });
    inundar(raices.slice());
    var ramas = {};
    if (reparte) pares.forEach(function (p) { if (p[0] === reparte && d[p[1]] > d[reparte]) ramas[p[1]] = 1; });
    var baja = pares.filter(function (p) {
      var u = p[0], v = p[1];
      if (d[u] === undefined) return false;
      if (ramas[v] && u !== reparte && d[u] > d[reparte]) return false;
      return !llega[v][u] || d[v] > d[u];
    });
    ids.forEach(function (a) { niv[a] = 0; });
    for (var i = 0; i < ids.length; i++) baja.forEach(function (p) { niv[p[1]] = Math.max(niv[p[1]], Math.min(ids.length, niv[p[0]] + 1)); });
    // Una entrada que solo alimenta algo de más abajo se pone justo encima de ello.
    ids.forEach(function (a) {
      var sig = baja.filter(function (p) { return p[0] === a; }), ent = baja.some(function (p) { return p[1] === a; });
      if (!ent && sig.length) niv[a] = Math.max(0, Math.min.apply(null, sig.map(function (p) { return niv[p[1]]; })) - 1);
    });
    var filas = [];
    ids.forEach(function (a) { (filas[niv[a]] = filas[niv[a]] || []).push(a); });
    return filas.filter(Boolean);
  }

  // Una forma (la ancha o la estrecha) de la figura: sus filas, sus columnas y, en cada estado de plegado, su dibujo.
  function Niveles(datos, k) {
    var self = this;
    this.d = datos; this.k = k; this.cajas = {}; this.orden = [];
    datos.cajas.forEach(function (c) { self.cajas[c.id] = c; });
    datos.cajas.forEach(function (c) { (c.contiene || []).forEach(function (h) { self.cajas[h].padre = c.id; }); });
    datos.cajas.forEach(function (c) { if (c.tipo !== "zona") self.orden.push(c.id); });
    this.maquetar();
  }
  Niveles.prototype = {
    hojas: function (id) {
      var c = this.cajas[id], self = this;
      if (c.tipo !== "zona" || !(c.contiene || []).length) return [id];
      return [].concat.apply([], c.contiene.map(function (h) { return self.hojas(h); }));
    },
    esHoja: function (id) { return this.cajas[id].tipo !== "zona" || !(this.cajas[id].contiene || []).length; },
    dentro: function (id, cont) { for (var c = this.cajas[id]; c; c = this.cajas[c.padre]) if (c.id === cont) return true; return false; },
    nombre: function (c) { return partir(c.nombre, this.k.ancho ? 22 : 13); },
    detalle: function (c) {
      var k = this.k, t = !k.ancho && c.corto !== undefined ? c.corto : c.tipo === "zona" ? c.dato : c.detalle || c.reglas;
      if (c.lineas) return c.lineas.map(function (l) { return l[0] + " " + l[1]; });
      return c.tipo === "zona" ? cortes(t) : partir(t, k.sub).slice(0, 2);
    },
    medio: function (id) {                          // lo que pide una hoja a cada lado de su eje
      var n = this.nombre(this.cajas[id]).reduce(function (m, t) { return Math.max(m, t.length * 7.5); }, 0) / 2;
      return { nombre: n, lado: Math.max(this.k.lado, n + 10) };
    },
    maquetar: function () {
      var self = this, d = this.d, k = this.k;
      this.filasDe = {};
      var primero = function (id) { return Math.min.apply(null, self.hojas(id).map(function (h) { var i = self.orden.indexOf(h); return i < 0 ? 999 : i; })); };
      var flechas = d.flechas.filter(function (f) { return !f.vuelta; });
      function filas(cont) {
        var ids = d.cajas.filter(function (c) { return (c.padre || null) === cont; }).map(function (c) { return c.id; })
          .sort(function (a, b) { return primero(a) - primero(b); });
        var de = function (x) { return ids.filter(function (i) { return self.dentro(x, i); })[0]; };
        var pares = flechas.map(function (f) { return [de(f.de), de(f.a)]; }).filter(function (p) { return p[0] && p[1] && p[0] !== p[1]; });
        self.filasDe[cont] = nivelar(ids, pares, d.reparte && ids.indexOf(d.reparte) >= 0 ? d.reparte : null);
        ids.forEach(function (i) { if (!self.esHoja(i)) filas(i); });
      }
      filas(null);
      // Lo que no cabe en una fila pasa a la siguiente; la estrecha puede crecer un poco antes.
      var cabe = function (id) {
        if (self.esHoja(id)) return 2 * Math.max(self.medio(id).nombre + 8, k.ancho ? 52 : 42);
        return 2 * PADZ + Math.max.apply(null, self.filasDe[id].map(function (f) { return f.reduce(function (t, h) { return t + cabe(h); }, 0); }));
      };
      var anchoFila = this.arrimar(cabe);
      this.W = k.W;
      Object.keys(this.filasDe).reverse().forEach(function (cont) {
        var sitio = k.MAX - 8, nuevas = [];
        for (var c = self.cajas[cont]; c; c = self.cajas[c.padre]) sitio -= 2 * PADZ;
        self.filasDe[cont].forEach(function (f) {
          var fila = [], w = 0;
          f.forEach(function (id) {
            var q = cabe(id);
            if (fila.length && (w + q > sitio || fila.length === 6)) { nuevas.push(fila); fila = []; w = 0; }
            fila.push(id); w += q;
          });
          nuevas.push(fila);
        });
        self.filasDe[cont] = nuevas;
      });
      this.filasDe["null"].forEach(function (f) { self.W = Math.max(self.W, Math.min(k.MAX, 8 + anchoFila(f))); });
      this.ordenar();
    },
    // Una pieza suelta que tiene otras entre ella y la pieza con la que se une va al lado de esta, a su altura y fuera de su
    // carpeta (tarea 491), si cabe en su fila: una a cada lado de la carpeta. La que ya la tiene enfrente se queda en su nivel.
    arrimar: function (cabe) {
      var self = this, k = this.k, filas = this.filasDe["null"], junto = this.junto = {}, orden = this.orden;
      function raiz(id) { for (var c = self.cajas[id]; c.padre; c = self.cajas[c.padre]); return c.id; }
      // lo que mide una fila: con una arrimada, su carpeta con sitio para su nombre y, entre las dos, la etiqueta
      function anchoFila(f) {
        var hay = f.some(function (i) { return junto[i]; });
        return f.reduce(function (t, i) {
          return t + (junto[i] ? cabe(i) + self.etiquetaJunto(i) + 14 : hay ? Math.max(cabe(i), k.lado + PADZ + self.rotuloDe(i)) : cabe(i));
        }, 0);
      }
      function filaDe(id) { for (var i = 0; i < filas.length; i++) if (filas[i].indexOf(id) >= 0) return i; return -1; }
      // ¿está en la primera o en la última fila de su carpeta, la que mira hacia allí?
      function enBorde(h, abajo) {
        for (var c = self.cajas[h]; c.padre; c = self.cajas[c.padre]) {
          var f = self.filasDe[c.padre];
          if (f[abajo ? f.length - 1 : 0].indexOf(c.id) < 0) return false;
        }
        return true;
      }
      orden.filter(function (s) { return !self.cajas[s].padre; }).forEach(function (s) {
        var fs = filaDe(s), veces = {}, enfrente = false;
        self.d.flechas.forEach(function (f) {
          var o = f.de === s ? f.a : f.a === s ? f.de : null;
          if (!o || o === s) return;
          var z = raiz(o), fz = filaDe(z);
          if (!self.esHoja(o) || z === o || Math.abs(fz - fs) === 1 && enBorde(o, fz < fs)) enfrente = true;
          else veces[o] = (veces[o] || 0) + 1;
        });
        var anclas = Object.keys(veces).sort(function (a, b) { return veces[b] - veces[a] || orden.indexOf(a) - orden.indexOf(b); });
        if (enfrente || !anclas.length) return;
        var z = raiz(anclas[0]), fila = filas[filaDe(z)], suyas = fila.filter(function (i) { return junto[i]; });
        // sola en su fila, o con otra ya arrimada: entre dos carpetas no hay sitio para ella
        if (fila.length - suyas.length !== 1 || suyas.length > 1) return;
        junto[s] = anclas[0];
        if (anchoFila(fila.concat(s)) > k.W - 8) { delete junto[s]; return; }       // sin encoger la figura
        filas[fs].splice(filas[fs].indexOf(s), 1);
        if (suyas.length) fila.unshift(s); else fila.push(s);
      });
      this.filasDe["null"] = filas.filter(function (f) { return f.length; });
      return anchoFila;
    },
    // Lo que pide el nombre de una carpeta a un lado del carril que le entra por el techo.
    rotuloDe: function (z) { return Math.max.apply(null, this.cajas[z].nombre.split(" ").map(function (s) { return s.length; })) * 5.75 + 54; },
    // Lo que pide, a lo ancho, la etiqueta de la flecha entre una pieza arrimada y la suya.
    etiquetaJunto: function (s) {
      var self = this, k = this.k, o = this.junto[s];
      return this.d.flechas.reduce(function (m, f) {
        if (!(f.de === s && f.a === o || f.a === s && f.de === o)) return m;
        var ls = partir(!k.ancho && f.corta !== undefined ? f.corta : f.etq, k.letras);
        return Math.max(m, ls.reduce(function (t, l) { return Math.max(t, l.length * 5.5); }, 0) + (f.paso ? 12 : 0));
      }, 0) + 16;
    },
    // Lo que estorba una pieza arrimada por el lado en que está: las piezas que quedan entre ella y la suya.
    estorba: function () {
      var self = this, t = 0;
      Object.keys(this.junto).forEach(function (s) {
        var o = self.junto[s], a = Math.min(self.x[s], self.x[o]), b = Math.max(self.x[s], self.x[o]);
        self.orden.forEach(function (h) { if (h !== s && h !== o && self.fila[h] === self.fila[o] && self.x[h] > a && self.x[h] < b) t += 3000; });
      });
      return t;
    },
    // El orden de cada fila: el de los datos, salvo que cambiar dos vecinas acorte y descruce las flechas.
    ordenar: function () {
      var self = this, conts = Object.keys(this.filasDe), mejor;
      function coste() { self.columnas(); return self.enredo() + self.estorba(); }
      mejor = coste();
      for (var v = 0, cambia = true; v < 6 && cambia; v++) {
        cambia = false;
        conts.forEach(function (c) {
          self.filasDe[c].forEach(function (f) {
            for (var i = 0; i + 1 < f.length; i++) {
              var t = f[i]; f[i] = f[i + 1]; f[i + 1] = t;
              var q = coste();
              if (q < mejor - 60) { mejor = q; cambia = true; } else { f[i + 1] = f[i]; f[i] = t; }
            }
          });
        });
      }
      this.columnas();
    },
    enredo: function () {
      var self = this, t = 0, P = this.d.flechas.map(function (f) {
        var a = [self.centro(f.de), self.fila[f.de] || 0], b = [self.centro(f.a), self.fila[f.a] || 0];
        return a[1] <= b[1] ? a.concat(b) : b.concat(a);
      });
      P.forEach(function (p, i) {
        t += Math.abs(p[0] - p[2]);
        P.slice(i + 1).forEach(function (q) { if (p[1] < q[3] && q[1] < p[3] && (p[0] - q[0]) * (p[2] - q[2]) < -1) t += 300; });
      });
      return t;
    },
    centro: function (id) {
      var self = this, xs = this.hojas(id).map(function (x) { return self.x[x]; });
      return (Math.min.apply(null, xs) + Math.max.apply(null, xs)) / 2;
    },
    // Las columnas: un eje por hoja. No depende de lo plegado.
    columnas: function () {
      var self = this, k = this.k, W = this.W, filas = [], x = this.x = {}, fila = this.fila = {};
      // cada fila global: las hojas de una fila de cada celda de un nivel, de izquierda a derecha
      var niveles = this.filasDe["null"].map(function (celdas) {
        var subs = [];
        (function bajar(ids, n) {
          var usadas = 1;
          ids.forEach(function (id) {
            if (self.junto[id]) return;
            if (self.esHoja(id)) { (subs[n] = subs[n] || []).push(id); return; }
            var m = n;
            self.filasDe[id].forEach(function (f) { m += bajar(f, m); });
            usadas = Math.max(usadas, m - n);
          });
          return usadas;
        })(celdas, 0);
        subs = subs.filter(Boolean);
        subs.forEach(function (s) { s.forEach(function (h) { fila[h] = filas.length; }); filas.push(s); });
        // las arrimadas, en la fila de la suya: su sitio es el que deja su carpeta, por el lado en que están de ella
        var n = { hojas: [].concat.apply([], subs), subs: subs, izq: null, der: null }, z = 0;
        celdas.forEach(function (id) {
          if (!self.junto[id]) { z = 1; return; }
          fila[id] = fila[self.junto[id]];
          n[z ? "der" : "izq"] = id; n.zona = celdas.filter(function (c) { return !self.junto[c]; })[0];
        });
        return n;
      });
      this.d.cajas.forEach(function (c) { if (fila[c.id] === undefined) fila[c.id] = fila[self.hojas(c.id)[0]]; });
      function ruta(h) { var r = [h], c = self.cajas[h]; while (c.padre) { r.unshift(c.padre); c = self.cajas[c.padre]; } return r; }
      function comun(ra, rb) { var i = 0; while (ra[i] === rb[i]) i++; return i; }
      // Entre dos hojas, sitio para sus nombres y sus carriles y, si son de carpetas distintas, para sus marcos.
      function separa(a, b, justo) {
        var ra = ruta(a), rb = ruta(b), i = comun(ra, rb), z = ra.length + rb.length - 2 - 2 * i, ma = self.medio(a), mb = self.medio(b);
        return (justo ? ma.nombre + mb.nombre + 24 : ma.lado + mb.lado + 14) + (z ? PADZ * z + (justo ? 8 : 10) : 0);
      }
      function pares(hs) {           // quién va a la izquierda de quién: el orden de sus celdas donde se separan
        var l = [];
        hs.forEach(function (a) { hs.forEach(function (b) {
          if (a === b) return;
          var ra = ruta(a), rb = ruta(b), i = comun(ra, rb);
          var f = (self.filasDe[i ? ra[i - 1] : "null"] || []).filter(function (q) { return q.indexOf(ra[i]) >= 0 && q.indexOf(rb[i]) >= 0; })[0];
          if (f && f.indexOf(ra[i]) < f.indexOf(rb[i])) l.push([a, b]);
        }); });
        return l;
      }
      function margen(h) { return k.marco + PADZ * (ruta(h).length - 1) + Math.min(self.medio(h).lado, Math.max(self.medio(h).nombre + 6, k.ancho ? 52 : 44)); }
      function sitio(s) { return s ? self.etiquetaJunto(s) + 14 + self.medio(s).lado + Math.max(self.medio(s).nombre + 6, k.ancho ? 52 : 44) : 0; }
      function encajar(hs, pide, n) {
        var mi = sitio(n.izq), md = sitio(n.der), rot = n.zona ? self.rotuloDe(n.zona) : 0;
        function der(h) { return n.zona ? Math.max(margen(h), rot + k.marco) + md : margen(h); }
        var ps = pares(hs), y = {}, mal;
        for (var modo = 0; modo < 2; modo++) {
          hs.forEach(function (h) { y[h] = pide[h]; });
          for (var v = 0; v < 400; v++) {
            hs.forEach(function (h) { y[h] = Math.max(margen(h) + mi, Math.min(W - der(h), y[h])); });
            mal = 0;
            ps.forEach(function (p) { var f = separa(p[0], p[1], modo > 0) - (y[p[1]] - y[p[0]]); if (f > 0.01) { mal = Math.max(mal, f); y[p[0]] -= f / 2; y[p[1]] += f / 2; } });
            if (mal < 0.5) break;
          }
          if (mal < 0.5) break;
        }
        hs.forEach(function (h) { x[h] = Math.round(y[h]); });
      }
      function llena(n) { return Math.max.apply(null, n.subs.map(function (s) { return s.length; })); }
      // La que más piezas tiene reparte el ancho.
      var ancla = niveles.reduce(function (m, n, i) { return llena(n) > llena(niveles[m]) ? i : m; }, 0);
      function vecinos(h, sel) {
        return unicos(self.d.flechas.map(function (f) {
          var dh = self.dentro(h, f.de), ah = self.dentro(h, f.a);
          if (dh === ah) return null;
          return dh ? f.a : f.de;
        }).filter(function (o) { return o && sel(o); }));
      }
      function poner(n, desde) {
        var pide = {}, pendientes = n.subs.slice();
        if (!desde) {
          var mas = n.subs.reduce(function (m, f) { return f.length > m.length ? f : m; }, []);
          mas.forEach(function (h, i) { pide[h] = W * (i + 0.5) / mas.length; });
        }
        if (desde === "abajo") pendientes.reverse();
        var de = function (q) { return x[q] !== undefined ? x[q] : pide[q]; };
        var puesta = function (o) { return self.hojas(o).every(function (q) { return de(q) !== undefined; }); };
        var eje = function (o) { var l = self.hojas(o).map(de); return (Math.min.apply(null, l) + Math.max.apply(null, l)) / 2; };
        pendientes.forEach(function (f) {
          f.forEach(function (h, i) {
            if (pide[h] !== undefined) return;
            var v = vecinos(h, function (o) { return puesta(o) && (desde === "abajo" ? fila[o] > fila[h] : fila[o] < fila[h]); });
            if (!v.length) v = vecinos(h, puesta);
            pide[h] = v.length ? v.map(eje).reduce(function (a, b) { return a + b; }, 0) / v.length : W * (i + 0.5) / f.length;
          });
        });
        encajar(n.hojas, pide, n);
        // En la misma columna que la única que tiene encima, si cabe.
        n.subs.slice(1).forEach(function (f, i) { f.forEach(function (h) {
          var v = vecinos(h, function (o) { return n.subs[i].indexOf(o) >= 0; });
          if (v.length !== 1 || Math.abs(x[v[0]] - x[h]) > 40) return;
          var ok = pares(n.hojas).every(function (p) { return p[0] !== h && p[1] !== h || (p[0] === h ? x[p[1]] - x[v[0]] : x[v[0]] - x[p[0]]) >= separa(p[0], p[1], true) - 0.5; });
          if (ok && x[v[0]] >= margen(h) - 8 && x[v[0]] <= W - margen(h) + 8) x[h] = x[v[0]];
        }); });
        if (!n.zona) return;
        var borde = function (s) { return n.hojas.map(function (h) { return x[h] + s * (self.medio(h).lado + PADZ * (ruta(h).length - 2)); }); };
        var a = Math.min.apply(null, borde(-1)), b = Math.max.apply(null, borde(1).concat(n.hojas.map(function (h) { return x[h] + self.rotuloDe(n.zona); }).slice(0, 1)));
        if (n.izq) x[n.izq] = Math.round(a - 14 - self.etiquetaJunto(n.izq) - self.medio(n.izq).lado);
        if (n.der) x[n.der] = Math.round(b + self.etiquetaJunto(n.der) + self.medio(n.der).lado);
      }
      poner(niveles[ancla], null);
      for (var i = ancla + 1; i < niveles.length; i++) poner(niveles[i], "arriba");
      for (i = ancla - 1; i >= 0; i--) poner(niveles[i], "abajo");
      this.marcos();
    },
    // Los marcos de las carpetas y lo que mide cada pieza desplegada.
    marcos: function () {
      var self = this, k = this.k, m = this.marco = {}, ancho = this.ancho = {};
      function poner(cont, x0, x1) {
        self.filasDe[cont].forEach(function (f) {
          var ext = f.map(function (id) {
            var hs = self.hojas(id);
            var l = function (h, s) { var p = 0, c = self.cajas[h]; while (c.padre && c.id !== id) { p += PADZ; c = self.cajas[c.padre]; } return self.x[h] + s * (self.medio(h).lado + p); };
            var e = self.junto[id] ? self.etiquetaJunto(id) : 0;       // entre la arrimada y el marco, su etiqueta
            return [Math.min.apply(null, hs.map(function (h) { return l(h, -1); })) - e, Math.max.apply(null, hs.map(function (h) { return l(h, 1); })) + e];
          });
          var fin = x0;
          f.forEach(function (id, i) {
            var a = ext[i][0], b = ext[i][1], sig = ext[i + 1], h0 = self.x[self.hojas(id)[0]];
            if (self.esHoja(id)) { fin = Math.max(fin, b); return; }
            if (!i) a = x0;
            else {
              var tope = fin + 14;
              // se abre hasta la columna de la que le llega algo de arriba: la flecha entra por su techo
              self.d.flechas.forEach(function (fl) {
                var o = self.dentro(fl.a, id) && !self.dentro(fl.de, id) ? fl.de : self.dentro(fl.de, id) && !self.dentro(fl.a, id) ? fl.a : null;
                if (o && self.fila[o] < self.fila[id] && self.x[o] !== undefined && self.x[o] - 40 > tope && self.x[o] < a + 30) a = Math.min(a, self.x[o] - 40);
              });
              a = Math.min(Math.max(a, tope), h0 - self.medio(self.hojas(id)[0]).nombre - 8);
            }
            if (i === f.length - 1) b = x1;       // (hasta el borde o hasta la arrimada)
            else if (self.junto[f[i + 1]]) b = sig[0];
            else if (sig) b = Math.min(b, sig[0] - (self.esHoja(f[i + 1]) ? 8 : 20) / 2);
            m[id] = [Math.round(a), Math.round(b)]; fin = b;
          });
          f.forEach(function (id) { if (m[id]) poner(id, m[id][0] + PADZ, m[id][1] - PADZ); });
          f.forEach(function (id, i) {
            if (!self.esHoja(id)) return;
            var cx = self.x[id], izq = cx - x0 - (cont === "null" ? 4 : 0), der = x1 - cx - (cont === "null" ? 4 : 0);
            if (i) izq = Math.min(izq, m[f[i - 1]] ? cx - m[f[i - 1]][1] - (self.junto[id] ? self.etiquetaJunto(id) : 12) : (cx - self.x[f[i - 1]]) / 2 - 8);
            if (i + 1 < f.length) der = Math.min(der, m[f[i + 1]] ? m[f[i + 1]][0] - (self.junto[id] ? self.etiquetaJunto(id) : 12) - cx : (self.x[f[i + 1]] - cx) / 2 - 8);
            var pide = Math.max(self.medio(id).nombre + (k.ancho ? 34 : 20), self.detalle(self.cajas[id]).reduce(function (t, s) { return Math.max(t, s.length * 2.75 + (k.ancho ? 34 : 14)); }, 0));
            ancho[id] = Math.round(Math.max(34, Math.min(izq, der, Math.max(k.caja, pide))));
          });
        });
      }
      poner("null", k.marco, this.W - k.marco);
    },

    // ── El dibujo de un estado de plegado ──
    dibujar: function (plegadas, croqueta) {
      var lineas = {}, self = this;
      this.croq = croqueta; this.pl = plegadas;
      // El rótulo de una carpeta va donde no lo cruza ningún carril: su alto depende de los carriles, y ellos, del alto.
      for (var v = 0; v < 5; v++) {
        this.lineasRot = lineas;
        this.alturas();
        this.enrutar();
        var pide = this.rotulos(), igual = true;
        Object.keys(pide).forEach(function (id) { if ((lineas[id] || 1) < pide[id]) { igual = false; lineas[id] = pide[id]; } });
        if (igual) break;
      }
      // lo que pasa por debajo de la última fila, dentro del dibujo
      this.flechasV.forEach(function (v) {
        v.pts.forEach(function (q) { self.alto = Math.max(self.alto, q[1] + 8); });
        if (v.o.et) self.alto = Math.max(self.alto, v.o.et.m.y + v.o.et.m.h + 4);
      });
      return this.pintar();
    },
    visible: function (id) { var v = id; for (var c = this.cajas[id]; c.padre; c = this.cajas[c.padre]) if (this.pl[c.padre]) v = c.padre; return v; },
    // Las flechas que se ven: lo plegado junta las del mismo flujo y sentido entre las mismas dos piezas.
    flechasVistas: function () {
      var self = this, l = [], ya = {};
      this.d.flechas.forEach(function (f, i) {
        var a = self.visible(f.de), b = self.visible(f.a), cl = a + ">" + b + ">" + f.flujo;
        if (a === b) return;
        if (ya[cl] && (a !== f.de || b !== f.a)) { ya[cl].fl.push(f); ya[cl].disc = ya[cl].disc && f.disc; return; }
        l.push(ya[cl] = { i: i, de: a, a: b, fl: [f], flujo: f.flujo, color: f.color, fondo: f.fondo, disc: f.disc });
      });
      return l;
    },
    textos: function (v) {                          // las líneas de la etiqueta de una flecha, con su paso, y su condición
      var self = this, k = this.k, num = [], li = [], si = null, fl = v.fl.filter(function (f) { return !f.vuelta; });
      if (!fl.length) {                             // la respuesta de una pregunta no repite su etiqueta
        if (this.flechasV.some(function (o) { return o !== v && o.de === v.a && o.a === v.de && o.flujo === v.flujo; })) return { li: [], num: [], si: null };
        fl = v.fl;
      }
      fl.forEach(function (f) {
        var ls = partir((!k.ancho || fl.length > 1) && f.corta !== undefined ? f.corta : f.etq, k.letras);
        // Si lo que reparte está plegado, la condición sigue a la flecha que sale de él.
        if (v.de !== f.de && self.pl[v.de]) {
          var antes = self.d.flechas.filter(function (g) { return g.a === f.de && g.si && self.visible(g.de) !== v.de; })[0];
          if (antes) ls = partir((!k.ancho && antes.siCorto || antes.si) + ":", k.letras).concat(ls);
        }
        if (f.si && v.a === f.a) {
          var s = partir(!k.ancho && f.siCorto || f.si, k.ancho ? 28 : 14), z = self.cajas[v.a].padre;
          if (z && !self.dentro(v.de, z) && !si) si = s; else ls = ls.concat(s);
        }
        if (!ls.length && f.paso) ls = [""];        // un paso sin etiqueta enseña su número
        ls.forEach(function (s, i) { num.push(i ? "" : f.paso || ""); li.push(s); });
      });
      return { li: li, num: num, si: si };
    },
    alturas: function () {
      var self = this, g = this.g = {}, bandas = this.bandas = [], cond = this.cond = {};
      this.flechasV = this.flechasVistas();
      this.flechasV.forEach(function (v) { v.t = self.textos(v); });
      var es = function (id) { return !!self.pl[id]; }, suelta = function (id) { return self.esHoja(id) || es(id); };
      function altoDe(id) {
        var c = self.cajas[id], n = self.nombre(c).length, s = self.detalle(c).length;
        if (es(id)) return IC + 27 + 17.5 * (n - 1);
        return Math.max(s > 1 ? AL2 : AL, 24 + 17.5 * (n - 1) + 14 * (s + 1));
      }
      function chip(id, y) {
        var nom = self.nombre(self.cajas[id]);
        g[id] = { id: id, chip: true, cx: self.esHoja(id) ? self.x[id] : Math.round(self.centro(id)), top: y, bot: y + IC + 21 + 17.5 * (nom.length - 1), nw: Math.max.apply(null, nom.map(function (t) { return t.length * 7.5; })) / 2 };
      }
      function hueco(arriba, abajo) {               // las líneas de la etiqueta más alta de las que cruzan entre dos filas
        var m = 0;
        self.flechasV.forEach(function (v) {
          var en = function (x, l) { return l.some(function (i) { return self.dentro(x, i); }); };
          if (en(v.de, arriba) && en(v.a, abajo) || en(v.a, arriba) && en(v.de, abajo)) m = Math.max(m, v.t.li.length);
        });
        return m;
      }
      function filas(cont, y, x0, x1) {
        var hechas = [];
        self.filasDe[cont].forEach(function (f, n) {
          if (n) {
            var h = hueco(hechas, f), alto = cont === "null" ? h ? Math.max(BANDA, 26 + h * PASO_LINEA) : 40 : h ? Math.max(50, 26 + h * PASO_LINEA) : 30;
            bandas.push({ y0: y, y1: y + alto, x0: x0, x1: x1 });
            y += alto;
          }
          hechas = hechas.concat(f);
          var sueltas = f.filter(suelta), zonas = f.filter(function (id) { return !suelta(id); });
          var alto2 = sueltas.reduce(function (m, id) { return Math.max(m, altoDe(id)); }, 0);
          var altoIc = sueltas.filter(es).reduce(function (m, id) { return Math.max(m, altoDe(id)); }, 0);
          // junto a una carpeta abierta, la pieza suelta va a la altura de su techo; si no, las de una fila, centradas entre sí
          sueltas.forEach(function (id) {
            var h2 = altoDe(id), yy = zonas.length ? y + 6 : y + (alto2 - h2) / 2;
            // los iconos de una fila, a la misma altura aunque un nombre ocupe dos líneas
            if (es(id)) { chip(id, zonas.length ? yy : y + 4 + (alto2 - altoIc) / 2); return; }
            var cx = self.x[id], w = self.ancho[id];
            g[id] = { id: id, x: cx - w, x2: cx + w, cx: cx, top: yy, bot: yy + h2 };
            if (self.croq) g[id].rx = Math.min(h2, 2 * w) / 2;
          });
          var fin = y + (sueltas.length ? alto2 + (zonas.length ? 6 : 0) : 0);
          zonas.forEach(function (id) {
            var m = self.marco[id], yc = y + CAB + PASO_LINEA * ((self.lineasRot[id] || 1) - 1);
            var nc = self.flechasV.reduce(function (t, v) { return v.t.si && self.cajas[v.a].padre === id ? Math.max(t, v.t.si.length) : t; }, 0);
            if (nc) { cond[id] = [yc, yc + 10 + PASO_LINEA * nc]; yc = cond[id][1]; }
            var yb = filas(id, yc, m[0], m[1]) + PADZ;
            g[id] = { id: id, zona: true, x: m[0], x2: m[1], cx: (m[0] + m[1]) / 2, top: y, bot: yb };
            fin = Math.max(fin, yb);
          });
          // las arrimadas, a la altura de la suya o, si está plegada, de lo que se ve de ella
          f.forEach(function (id) {
            if (cont !== "null" || !self.junto[id]) return;
            var o = g[self.visible(self.junto[id])], n = g[id], eje = function (q) { return q.chip ? q.top + IC / 2 : (q.top + q.bot) / 2; }, dy = eje(o) - eje(n);
            n.top += dy; n.bot += dy;
            if (n.top < y) { dy = y - n.top; [n, o].forEach(function (q) { q.top += dy; q.bot += dy; }); }
            fin = Math.max(fin, n.bot + 4, o.bot + 4);
          });
          y = fin;
        });
        return y;
      }
      this.alto = filas("null", 4, 0, this.W) + 6;
    },
    // Dónde toca una flecha de carril x a una pieza: de frente (arriba o abajo) o por un lado. null, si no puede.
    toca: function (n, x, porAbajo) {
      if (!n.chip) {
        if (x >= n.x + 12 && x <= n.x2 - 12) {
          var r = n.rx || 0, d = Math.min(r, Math.max(0, x < n.x + r ? n.x + r - x : x - n.x2 + r)), c = r - Math.sqrt(r * r - d * d);
          return { lado: 0, y: porAbajo ? n.bot - c : n.top + c, x: x };
        }
        if (x > n.x - 20 && x < n.x2 + 20) return null;
        var s = x < n.x ? -1 : 1;
        return { lado: s, y: (n.top + n.bot) / 2, x: s < 0 ? n.x : n.x2, n: n };
      }
      var dx = x - n.cx, q = Math.abs(dx);
      if (q <= (porAbajo ? Math.max(16, n.nw - 4) : 16)) return { lado: 0, y: porAbajo ? n.bot + 2 : n.top, x: x };
      if (q < Math.max(44, porAbajo ? n.nw + 7 : 0)) return null;
      return { lado: dx < 0 ? -1 : 1, y: n.top + IC / 2, x: n.cx + (dx < 0 ? -1 : 1) * (IC / 2 + 3), n: n };
    },
    cuerpos: function (n) {                         // lo que una flecha ajena no pisa
      if (!n.chip) return [{ x: n.x - 6, y: n.top - 4, w: n.x2 - n.x + 12, h: n.bot - n.top + 8 }];
      return [{ x: n.cx - 26, y: n.top - 4, w: 64, h: IC + 6 }, { x: n.cx - n.nw - 6, y: n.top + IC, w: 2 * n.nw + 12, h: n.bot - n.top - IC + 4 }];
    },
    enrutar: function () {
      var self = this, k = this.k, g = this.g, W = this.W, vs = this.flechasV;
      var todas = Object.keys(g).map(function (i) { return g[i]; });
      var sueltas = todas.filter(function (n) { return !n.zona; }), zonas = todas.filter(function (n) { return n.zona; });
      var xs = [];
      sueltas.forEach(function (n) {
        var l = Math.max(k.lado, n.nw ? n.nw + 10 : 0);
        xs.push(n.cx, n.cx - 12, n.cx + 12, n.cx - l, n.cx + l, n.cx - l - 14, n.cx + l + 14);
        if (!n.chip) xs.push(n.x - 22, n.x2 + 22, n.cx - Math.min(k.lado, n.x2 - n.cx - 14), n.cx + Math.min(k.lado, n.x2 - n.cx - 14));
      });
      zonas.forEach(function (z) { xs.push(z.x - MARGEN, z.x - 14, z.x2 + MARGEN, z.x2 + 14, z.x + 14, z.x2 - 14, z.x + 26, z.x2 - 26, z.cx); });
      if (!LATERAL_POR_DENTRO) xs.push(-FUERA, -FUERA - CARRIL, W + FUERA, W + FUERA + CARRIL);
      xs = unicos(xs.map(Math.round)).filter(function (x) { return LATERAL_POR_DENTRO ? x >= 10 && x <= W - 10 : true; }).sort(function (a, b) { return a - b; });
      function cajaEt(v, x, lado, y) {               // el sitio de una etiqueta junto al carril
        var an = Math.max.apply(null, v.t.li.map(function (s) { return s.length * 5.5; })) + (v.t.num.some(Boolean) ? 12 : 0), h = v.t.li.length * PASO_LINEA;
        return { x: lado > 0 ? x + 9 : x - 9 - an, y: y - h / 2 - 1, w: an, h: h + 2 };
      }
      function corte(a, b, r) {                     // un tramo contra un rectángulo
        return Math.max(a[0], b[0]) > r.x && Math.min(a[0], b[0]) < r.x + r.w && Math.max(a[1], b[1]) > r.y && Math.min(a[1], b[1]) < r.y + r.h;
      }
      function puntos(x, a, b) {
        var p = [];
        if (a.lado) p.push([a.x, a.y]);
        p.push([x, a.y], [x, b.y]);
        if (b.lado) p.push([b.x, b.y]);
        return p;
      }
      function rutas(v) {
        var A = g[v.de], B = g[v.a], out = [];
        if (Math.min(A.bot, B.bot) - Math.max(A.top, B.top) > 10) return alLado(A, B);
        var baja = A.top + A.bot < B.top + B.bot;
        xs.forEach(function (x) {
          var a = self.toca(A, x, baja), b = self.toca(B, x, !baja);
          if (!a || !b || (baja ? b.y - a.y : a.y - b.y) < 12) return;
          out.push({ x: x, a: a, b: b, pts: puntos(x, a, b) });
        });
        return out;
      }
      function arrimada(v) { return [[v.de, v.a], [v.a, v.de]].some(function (q) { return self.junto[q[0]] && self.visible(self.junto[q[0]]) === q[1]; }); }
      function alLado(A, B) {                       // en la misma fila: recta si se miran; si no, por debajo de las dos
        var d = A.cx < B.cx ? 1 : -1, e = function (n, s) { return n.chip ? n.cx + s * (IC / 2 + 3) : s > 0 ? n.x2 : n.x; };
        var y = B.chip ? B.top + IC / 2 : A.chip ? A.top + IC / 2 : (Math.max(A.top, B.top) + Math.min(A.bot, B.bot)) / 2;
        var l = [{ recta: true, x: (A.cx + B.cx) / 2, a: { lado: d, n: A, y: y, x: e(A, d) }, b: { lado: -d, n: B, y: y, x: e(B, -d) }, pts: [[e(A, d), y], [e(B, -d), y]] }];
        [16, 28].forEach(function (s) {
          var yy = Math.max(A.bot, B.bot) + s;
          l.push({ recta: true, x: A.cx, a: { lado: 0 }, b: { lado: 0 }, pts: [[A.cx, A.bot + 2], [A.cx, yy], [B.cx, yy], [B.cx, B.bot + 2]] });
        });
        return l;
      }
      // Lo que cuesta una ruta por sí sola: lo que se aparta, sus codos y lo que pisa.
      function solo(v, r) {
        var c = 0, P = r.pts, A = g[v.de], B = g[v.a];
        for (var i = 0; i + 1 < P.length; i++) {
          var p = P[i], q = P[i + 1], hor = p[1] === q[1];
          if (hor) c += Math.abs(p[0] - q[0]) * 0.35;
          sueltas.forEach(function (n) { if (n !== A && n !== B) self.cuerpos(n).forEach(function (o) { if (corte(p, q, o)) c += 20000; }); });
          zonas.forEach(function (z) {
            if (hor) { if (Math.min(Math.abs(p[1] - z.top), Math.abs(p[1] - z.bot)) < 8 && Math.max(p[0], q[0]) > z.x && Math.min(p[0], q[0]) < z.x2) c += 900; return; }
            var y0 = Math.max(Math.min(p[1], q[1]), z.top), y1 = Math.min(Math.max(p[1], q[1]), z.bot);
            if (y1 - y0 < 4) return;
            if (Math.min(Math.abs(p[0] - z.x), Math.abs(p[0] - z.x2)) < MARGEN) c += 4000;
            if (p[0] > z.x && p[0] < z.x2 && !self.dentro(v.de, z.id) && !self.dentro(v.a, z.id)) c += 1500;
            // la que entra por el techo de una carpeta deja sitio a su rótulo
            if (p[0] > z.x && p[0] < z.x2 && Math.min(p[1], q[1]) < z.top + 2 && Math.max(p[1], q[1]) > z.top + 12) {
              var pal = Math.max.apply(null, self.cajas[z.id].nombre.split(" ").map(function (s) { return s.length; })) * 5.75 + 48;
              if (Math.max(p[0] - z.x, z.x2 - p[0]) < pal) c += 900;
            }
            // por fuera de los contenedores (591), si se invierte la decisión
            if (!LATERAL_POR_DENTRO && r.a.lado && r.b.lado && p[0] > z.x - FUERA && p[0] < z.x2 + FUERA && !(self.dentro(v.de, z.id) && self.dentro(v.a, z.id))) c += 6000;
          });
        }
        c += (r.a.lado ? 22 : 0) + (r.b.lado ? 22 : 0);
        // entre una arrimada y la suya, recta; por debajo, solo si hay otra en medio
        if (r.recta && arrimada(v)) { if (P.length > 2) c += 400; else r.arrimada = true; }
        if (r.b.lado && !r.recta && Math.abs(r.x - r.b.x) < 22) c += 300;      // la punta, a la vista
        if (!r.recta) [[r.a, A], [r.b, B]].forEach(function (e) { if (!e[0].lado) c += Math.abs(r.x - e[1].cx) * (e[1].chip ? 2 : 0.3); });
        return c;
      }
      function estorba(m) {
        var c = 0;
        if (m.x < 3 || m.x + m.w > W - 3) c += 5000;
        sueltas.forEach(function (n) { self.cuerpos(n).forEach(function (o) { if (solapa(m, o)) c += 2500; }); });
        zonas.forEach(function (z) {
          if (m.y < z.bot + 2 && m.y + m.h > z.top - 2 && [z.x, z.x2].some(function (x) { return x > m.x - 3 && x < m.x + m.w + 3; })) c += 900;
          if (m.x < z.x2 && m.x + m.w > z.x && [z.top, z.bot].some(function (y) { return y > m.y - 2 && y < m.y + m.h + 2; })) c += 900;
        });
        return c;
      }
      function opciones(v) {
        var out = [];
        rutas(v).forEach(function (r) {
          var base = solo(v, r), P = r.pts, ys = P.map(function (q) { return q[1]; }), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
          var sitios = [], cs = [null], h = v.t.li.length * PASO_LINEA;
          if (!h) sitios.push(null);
          else if (r.recta) {
            var dos = P.length === 2, m = dos ? [(P[0][0] + P[1][0]) / 2, P[0][1]] : [(P[1][0] + P[2][0]) / 2, P[1][1]], an = cajaEt(v, 0, 1, 0).w;
            var largo = Math.abs(dos ? P[0][0] - P[1][0] : P[1][0] - P[2][0]);
            // la de una pieza arrimada, entre ella y el marco de la carpeta de la suya
            var s = !arrimada(v) ? null : self.junto[v.de] ? v.de : v.a, zs = s && zonas.filter(function (z) { return z.id !== s && self.dentro(self.junto[s], z.id) && !self.cajas[z.id].padre; })[0];
            if (zs) {
              var p = g[s].cx < zs.cx ? [Math.min(P[0][0], P[P.length - 1][0]), zs.x] : [zs.x2, Math.max(P[0][0], P[P.length - 1][0])];
              m = [(p[0] + p[1]) / 2, m[1]]; largo = p[1] - p[0] + 10;
            }
            sitios.push({ m: { x: m[0] - an / 2, y: dos ? m[1] - h - 8 : m[1] + 5, w: an, h: h + 2 }, lado: 1, c: an + 12 > largo ? 1500 : 0 });
          } else {
            var bs = self.bandas.filter(function (b) { return r.x >= b.x0 && r.x <= b.x1 && Math.min(b.y1, y1) - Math.max(b.y0, y0) > Math.min(b.y1 - b.y0, 36); });
            // la banda más cerca de su destino
            bs.sort(function (a, b) { return Math.abs(a.y0 + a.y1 - 2 * r.b.y) - Math.abs(b.y0 + b.y1 - 2 * r.b.y); });
            bs.slice(0, 3).forEach(function (b, i) { [1, -1].forEach(function (s) { sitios.push({ m: cajaEt(v, r.x, s, (b.y0 + b.y1) / 2), lado: s, c: 14 * i + (s < 0 ? 18 : 0) }); }); });
            if (!bs.length) [1, -1].forEach(function (s) { sitios.push({ m: cajaEt(v, r.x, s, (y0 + y1) / 2), lado: s, c: 60 }); });
          }
          var z = v.t.si && self.cond[self.cajas[v.a].padre];
          if (z && !r.recta) {
            var w = Math.max.apply(null, v.t.si.map(function (s) { return s.length * 5.5; })), hc = v.t.si.length * PASO_LINEA;
            cs = [1, -1].map(function (s) { return { m: { x: s > 0 ? r.x + 9 : r.x - 9 - w, y: (z[0] + z[1]) / 2 - hc / 2 - 1, w: w, h: hc + 2 }, lado: s, c: s < 0 ? 18 : 0 }; });
          }
          sitios.forEach(function (s) { cs.forEach(function (q) {
            out.push({ r: r, et: s, si: q, c: base + (s ? s.c + estorba(s.m) : 0) + (q ? q.c + estorba(q.m) : 0) });
          }); });
        });
        out.sort(function (a, b) { return a.c - b.c; });
        // variedad: cada carril, con sus mejores sitios para la etiqueta
        var por = {};
        return out.filter(function (o) { var q = o.r.x + "," + o.r.pts.length; por[q] = (por[q] || 0) + 1; return por[q] <= 4; }).slice(0, 72);
      }
      // Lo que cuestan dos juntas: cruces, carriles pegados y etiquetas pisadas.
      function juntas(o, q) {
        var c = 0, P = o.r.pts, Q = q.r.pts;
        var comun = [o.r.a, o.r.b].some(function (e) { return e.lado && [q.r.a, q.r.b].some(function (f) { return f.lado === e.lado && f.n === e.n; }); });
        if (comun && (o.r.arrimada || q.r.arrimada)) c += 900;       // por ese lado, solo ella: su etiqueta va encima
        for (var i = 0; i + 1 < P.length; i++) for (var j = 0; j + 1 < Q.length; j++) {
          var a = P[i], b = P[i + 1], s = Q[j], t = Q[j + 1], ha = a[1] === b[1], hs = s[1] === t[1];
          if (ha !== hs) {
            var H = ha ? [a, b] : [s, t], V = ha ? [s, t] : [a, b], x = V[0][0], y = H[0][1];
            var hx0 = Math.min(H[0][0], H[1][0]), hx1 = Math.max(H[0][0], H[1][0]), vy0 = Math.min(V[0][1], V[1][1]), vy1 = Math.max(V[0][1], V[1][1]);
            if (x > hx0 + 0.5 && x < hx1 - 0.5 && y > vy0 + 0.5 && y < vy1 - 0.5) c += 420;
            // un carril que acaba justo en el tramo de otra
            else if (!comun && x > hx0 - 8 && x < hx1 + 8 && y > vy0 - 8 && y < vy1 + 8) c += 420;
          } else if (!ha) {
            var sol = Math.min(Math.max(a[1], b[1]), Math.max(s[1], t[1])) - Math.max(Math.min(a[1], b[1]), Math.min(s[1], t[1])), dx = Math.abs(a[0] - s[0]);
            if (dx < 12 && sol > 1) c += 3000 + sol;
            else if (dx < 24 && sol > 1) c += SEPARA;      // dos caminos pegados se leen como uno: cada uno, por su lado
            else if (dx > 0.5 && dx < 12 && sol > -70) c += 90;
            else if (dx < 0.5 && sol > -6 && !comun) c += 500;
          } else if (Math.abs(a[1] - s[1]) < 9 && !comun && Math.min(Math.max(a[0], b[0]), Math.max(s[0], t[0])) - Math.max(Math.min(a[0], b[0]), Math.min(s[0], t[0])) > 4) c += 2500;
        }
        [[o, q], [q, o]].forEach(function (z) {
          [z[0].et, z[0].si].forEach(function (e) {
            if (!e) return;
            var m = inflar(e.m, 3), R = z[1].r.pts;
            for (var n = 0; n + 1 < R.length; n++) if (corte(R[n], R[n + 1], m)) c += 1200;
          });
        });
        [o.et, o.si].forEach(function (e) { [q.et, q.si].forEach(function (f) { if (e && f && solapa(inflar(e.m, 3), f.m)) c += 2000; }); });
        return c;
      }
      var ops = vs.map(opciones), memo = {};
      ops.forEach(function (l, i) { if (!l.length) throw new Error("no hay camino de «" + vs[i].de + "» a «" + vs[i].a + "»"); });
      function par(i, a, j, b) {
        if (i > j) return par(j, b, i, a);
        var q = i + "," + a + "," + j + "," + b;
        return memo[q] === undefined ? memo[q] = juntas(ops[i][a], ops[j][b]) : memo[q];
      }
      function columna(i, a, el) {                  // un carril más es una línea más que seguir: se comparte columna si se puede
        var r = ops[i][a].r;
        return r.recta || el.some(function (b, j) { return j !== i && ops[j][b].r.x === r.x; }) ? 0 : 60;
      }
      function coste(i, a, el) { var c = ops[i][a].c + columna(i, a, el); for (var j = 0; j < el.length; j++) if (j !== i) c += par(i, a, j, el[j]); return c; }
      function total(el) { return el.reduce(function (t, a, i) { t += ops[i][a].c + columna(i, a, el); for (var j = i + 1; j < el.length; j++) t += par(i, a, j, el[j]); return t; }, 0); }
      function bajar(el) {
        for (var v = 0, cambia = true; v < 12 && cambia; v++) {
          cambia = false;
          for (var i = 0; i < el.length; i++) {
            var m = el[i], cm = coste(i, m, el);
            for (var a = 0; a < ops[i].length && ops[i][a].c < cm; a++) { var c = coste(i, a, el); if (c < cm - 0.01) { m = a; cm = c; } }
            if (m !== el[i]) { el[i] = m; cambia = true; }
          }
        }
        return el;
      }
      var mejor = bajar(vs.map(function () { return 0; })), tm = total(mejor), semilla = 7;
      function azar(n) { semilla = (semilla * 16807) % 2147483647; return semilla % n; }
      // Salir de los apaños: se sueltan unas pocas, al azar pero siempre el mismo, y se vuelve a bajar.
      for (var v = 0; v < 40 && vs.length > 1; v++) {
        var el = mejor.slice();
        for (var n = 0; n < 3; n++) { var i = azar(vs.length); el[i] = azar(Math.min(ops[i].length, 24)); }
        bajar(el);
        var t = total(el);
        if (t < tm - 0.01) { mejor = el; tm = t; }
      }
      vs.forEach(function (f, i) { f.o = ops[i][mejor[i]]; });
      this.coste = tm;
      this.anclar();
    },
    // Varias por el mismo lado de una pieza: una debajo de otra, sin cruzarse, y por encima del «+».
    anclar: function () {
      var grupos = {};
      this.flechasV.forEach(function (v) {
        var r = v.o.r;
        v.pts = r.pts.map(function (p) { return p.slice(); });
        [[r.a, 0], [r.b, v.pts.length - 1]].forEach(function (e) {
          if (!e[0].lado) return;
          var P = v.pts, j = e[1], otro = r.recta ? P[0] : j ? P[j - 2] : P[2], q = e[0].n.id + "," + e[0].lado, dist = Math.abs(r.x - e[0].x);
          (grupos[q] = grupos[q] || []).push({ v: v, j: j, n: e[0].n, lado: e[0].lado, orden: r.recta ? 5000 : otro[1] < e[0].y ? dist : 10000 - dist });
        });
      });
      Object.keys(grupos).forEach(function (q) {
        var l = grupos[q], n = l[0].n, t = l.length;
        l.sort(function (a, b) { return a.orden - b.orden || a.v.i - b.v.i; });
        l.forEach(function (e, i) {
          var paso = n.chip ? t > 2 ? e.lado > 0 ? t > 3 ? 8 : 10 : Math.min(GROSOR, 33 / (t - 1)) : GROSOR : Math.min(GROSOR, (n.bot - n.top - 16) / Math.max(1, t - 1)), P = e.v.pts, rx = n.rx || 0;
          var y = n.chip ? n.top + IC / 2 + (e.lado > 0 ? i - t + 1 : i - (t - 1) / 2) * paso + (e.lado > 0 && t > 2 ? t > 4 ? 6 : 4 : 0) : (n.top + n.bot) / 2 + (i - (t - 1) / 2) * paso;
          if (e.v.o.r.recta) { P[0][1] = P[1][1] = y; return; }
          P[e.j][1] = y; P[e.j ? e.j - 1 : 1][1] = y;
          if (rx) { var d = Math.min(rx, Math.max(0, y < n.top + rx ? n.top + rx - y : y - n.bot + rx)), c = rx - Math.sqrt(rx * rx - d * d); P[e.j][0] = e.lado < 0 ? n.x + c : n.x2 - c; }
        });
      });
      // la punta queda a 2 de lo que toca
      this.flechasV.forEach(function (v) {
        var P = limpiar(v.pts), u = P.length - 1, s = function (n) { return n > 0 ? 1 : n < 0 ? -1 : 0; };
        P[u] = [P[u][0] - 2 * s(P[u][0] - P[u - 1][0]), P[u][1] - 2 * s(P[u][1] - P[u - 1][1])];
        v.pts = P;
      });
    },
    // El rótulo de cada carpeta, en el hueco entre carriles donde quepa en menos líneas; devuelve cuántas pide cada uno.
    rotulos: function () {
      var self = this, g = this.g, pide = {}, rot = this.rot = {};
      Object.keys(g).forEach(function (id) {
        var z = g[id];
        if (!z.zona) return;
        var c = self.cajas[id], yc = z.top + CAB + PASO_LINEA * ((self.lineasRot[id] || 1) - 1), xs = [z.x - 2, z.x2 + 2];
        self.flechasV.forEach(function (v) {
          for (var i = 0; i + 1 < v.pts.length; i++) {
            var a = v.pts[i], b = v.pts[i + 1];
            if (a[0] === b[0] && Math.max(a[1], b[1]) > z.top + 2 && Math.min(a[1], b[1]) < yc - 2 && a[0] > z.x && a[0] < z.x2) xs.push(a[0]);
          }
        });
        xs.sort(function (a, b) { return a - b; });
        var mejor = null, nom = c.nombre.toUpperCase(), det = self.detalle(c);
        // primero, con aire a los lados; si no cabe en ningún hueco, más justo
        for (var i = 0, justo = 0; i + 1 < xs.length || !mejor && !justo++ && !(i = 0); i++) {
          var x = xs[i] + (justo ? 10 : 14), w = xs[i + 1] - (justo ? 6 : 10) - x, ico = w > 128, ini = ico ? 20 : 0;
          var una = [nom + (det.length ? " · " + det.join(" ") : "")], ls;
          if (ini + una[0].length * 5.75 + 30 <= w) ls = una;
          else {
            var m1 = Math.floor((w - ini - (justo ? 20 : 24)) / 5.75), m2 = Math.floor(w / 5.75);
            if (m1 < 5) continue;
            var ln = partir(nom, m1);
            ls = ln.concat(partir(det.join(" "), m2));
            if (ls.some(function (s, j) { return s.length > (j < ln.length ? m1 : m2); })) continue;
          }
          if (!mejor || ls.length < mejor.ls.length) mejor = { x: x, w: w, ico: ico, ls: ls };
        }
        if (!mejor) mejor = { pisado: true, x: z.x + 14, w: z.x2 - z.x - 24, ico: false, ls: partir(nom, Math.max(6, Math.floor((z.x2 - z.x - 50) / 5.75))) };
        rot[id] = mejor; pide[id] = mejor.ls.length;
      });
      return pide;
    },
    pintar: function () {
      var self = this, k = this.k, g = this.g, d = this.d, id0 = d.id + "-" + k.p, m = [], f = [], c = [], e = [];
      var geo = { flechas: [], etiquetas: [], fronteras: [], cajas: [] }, x0 = 0, x1 = this.W;
      function n1(v) { return Math.round(v * 10) / 10; }
      function boton(cx, cy, mas) {
        var r = mas ? 3.5 : 3, q = mas ? "mas" : "menos";
        return '<circle class="esq-' + q + '" cx="' + cx + '" cy="' + cy + '" r="' + (mas ? 6.5 : 6) + '"/><path class="esq-' + q + '-s" d="M' + (cx - r) + "," + cy + "H" + (cx + r) + (mas ? "M" + cx + "," + (cy - r) + "V" + (cy + r) : "") + '"/>';
      }
      function control(id, plegada) { return 'data-esq-pliega="' + id + '" data-esq-id="' + id + '" tabindex="0" role="button" aria-expanded="' + !plegada + '" aria-label="' + (plegada ? "Desplegar " : "Plegar ") + escapar(self.cajas[id].nombre) + '"'; }
      function usa(ic, x, y, w) { return '<use class="esq-ico" href="#i-' + ic + '" x="' + n1(x) + '" y="' + n1(y) + '" width="' + w + '" height="' + w + '"/>'; }
      function nombres(nom, x, y, a) { return nom.map(function (t, i) { return '<text class="d-nn esq-nom" x="' + n1(x) + '" y="' + n1(y + 17.5 * i) + '" text-anchor="' + a + '">' + escapar(t) + "</text>"; }).join(""); }
      function clases(q) { return ({ foco: " foco", ext: " externo", prev: " previsto", func: " esq-func" })[q.estilo] || ""; }
      Object.keys(g).forEach(function (id) {
        var z = g[id], q = self.cajas[id], nom = self.nombre(q), ficha = q.tipo !== "zona" || !!(d.conFicha && d.conFicha[id]);
        geo.cajas.push({ id: id, tipo: q.tipo, plegada: !!z.chip, cuerpos: z.zona ? [] : self.cuerpos(z), r: z.chip ? { x: z.cx - IC / 2, y: z.top, w: IC, h: IC } : { x: z.x, y: z.top, w: z.x2 - z.x, h: z.bot - z.top } });
        if (z.zona) {
          m.push('<path class="esq-marco" d="M' + (z.x + 8) + "," + z.top + "H" + (z.x2 - 8) + "q8,0 8,8V" + (z.bot - 8) + "q0,8 -8,8H" + (z.x + 8) + "q-8,0 -8,-8V" + (z.top + 8) + 'q0,-8 8,-8Z"/>');
          var r = self.rot[id], anR = function (s, i) { return s.length * 5.75 + (!i && r.ico ? 20 : 0); }, w = Math.max.apply(null, r.ls.map(anR)), w1 = anR(r.ls[0], 0);
          var bx = Math.round(r.x + (r.ls.length === 1 && r.w > w1 + 46 ? w1 + 30 : Math.min(r.w - 4, w1 + 18)));
          c.push('<g class="esq-rotulo" ' + control(id, false) + '><rect class="esq-toque" x="' + n1(r.x - 4) + '" y="' + (z.top + 1) + '" width="' + n1(Math.max(w + 8, bx + 18 - r.x)) + '" height="' + (29 + PASO_LINEA * (r.ls.length - 1)) + '"/>' + (r.ico ? usa(q.icono, r.x, z.top + 9, 14) : "")
            + r.ls.map(function (t, i) { return '<text class="esq-rot" x="' + n1(r.x + (i || !r.ico ? 0 : 20)) + '" y="' + (z.top + 20 + i * PASO_LINEA) + '">' + escapar(t) + "</text>"; }).join("") + boton(bx, z.top + 16, false) + "</g>");
          return;
        }
        if (z.chip) {
          // Plegada, abre su ficha y se despliega con su «+»; la carpeta sin ficha propia se despliega entera.
          var mx = z.cx + IC / 2 + 8, my = z.top + IC - 6, mas = boton(mx, my, true), caja = function (a, b, p, o) { return "M" + n1(a) + "," + b + "H" + n1(p) + "V" + o + "H" + n1(a) + "Z"; };
          c.push('<g data-nodo="' + id + '" class="d-nodo esq-plegado' + clases(q) + (ficha ? '"' : '" ' + control(id, true)) + '><path class="d-caja d-toque" d="' + caja(z.cx - 23, z.top, z.cx + 23, z.top + IC + 4) + caja(z.cx - z.nw, z.top + IC + 4, z.cx + z.nw, z.bot) + '"/>'
            + usa(q.icono, z.cx - IC / 2, z.top, IC) + (ficha ? "" : mas) + nombres(nom, z.cx, z.top + IC + 17, "middle") + "</g>"
            + (ficha ? '<g class="esq-chip" ' + control(id, true) + '><rect class="esq-toque" x="' + (mx - 14) + '" y="' + (my - 14) + '" width="28" height="28"/>' + mas + "</g>" : ""));
          return;
        }
        var ancho = z.x2 - z.x, alto = z.bot - z.top, sub = self.detalle(q), rx = z.rx || 6, ti = 24;
        var an = Math.max.apply(null, nom.map(function (t) { return t.length * 7.5; }).concat(sub.map(function (s) { return s.length * (q.lineas ? 6 : 5.2); })));
        var conIc = ancho >= 180 && an + ti + 46 <= ancho;
        var xt = conIc ? z.x + (ancho - an - ti - 10) / 2 + ti + 10 : z.cx, a = conIc ? "start" : "middle", bx2 = z.x2 - (conIc ? 14 : 11), by = z.top + (conIc ? 14 : 11);
        if (z.rx) { bx2 = n1(z.x2 - rx * 0.293); by = n1(z.top + rx * 0.293); }
        var yt = z.top + (alto - 10.5 - 14 * sub.length - 17.5 * (nom.length - 1)) / 2 + 10.5;
        c.push('<g data-nodo="' + id + '" class="d-nodo' + clases(q) + '"><rect class="d-caja" x="' + z.x + '" y="' + n1(z.top) + '" width="' + ancho + '" height="' + n1(alto) + '" rx="' + n1(rx) + '"/>' + (conIc ? usa(q.icono, xt - ti - 10, z.top + alto / 2 - ti / 2, ti) : "") + nombres(nom, xt - (conIc ? 0 : 6), yt, a)
          + sub.map(function (s, i) { return '<text class="d-sb ' + (q.lineas || q.mono || /^(POST|GET|PUT) /.test(s) ? "esq-mono" : "esq-sub") + '" x="' + n1(xt) + '" y="' + n1(yt + 17.5 * (nom.length - 1) + 14.5 * (i + 1)) + '" text-anchor="' + a + '">' + escapar(s) + "</text>"; }).join("") + "</g>"
          + '<g class="esq-plega" ' + control(id, false) + '><rect class="esq-toque" x="' + n1(bx2 - 14.5) + '" y="' + n1(by - 14.5) + '" width="29" height="29"/>' + boton(bx2, by, false) + "</g>");
      });
      // Primero las de fondo: los flujos que cuentan la figura, encima.
      this.flechasV.slice().sort(function (a, b) { return (b.fondo ? 1 : 0) - (a.fondo ? 1 : 0) || a.i - b.i; }).forEach(function (v) {
        var dat = 'data-de="' + v.de + '" data-a="' + v.a + '"', col = v.color || "fondo";
        v.pts.forEach(function (p) { x0 = Math.min(x0, p[0] - 10); x1 = Math.max(x1, p[0] + 10); });
        f.push('<path class="d-fl esq-fl' + (v.color ? " d-l-" + col : " esq-fondo") + (v.disc ? " d-discontinua" : "") + '" ' + dat + ' marker-end="url(#' + id0 + "-" + col + ')" data-da="M' + v.pts.map(function (p) { return n1(p[0]) + "," + n1(p[1]); }).join("L") + '" d="' + trazado(v.pts) + '"/>');
        geo.flechas.push({ pts: v.pts, de: v.de, a: v.a, punta: true });
        [[v.o.et, v.t.li, v.t.num], [v.o.si, v.t.si, null]].forEach(function (t) {
          if (!t[0] || !t[1] || !t[1].length) return;
          var b = t[0].m, num = t[2] && t[2].some(Boolean) ? 12 : 0, cl = v.color ? " d-b-" + col : "";
          e.push('<g class="d-et esq-et' + (t[0].lado < 0 ? " esq-izq" : "") + '" ' + dat + ">" + t[1].map(function (s, i) {
            var y = n1(b.y + 9.5 + i * PASO_LINEA);
            return (num && t[2][i] ? '<text class="esq-n' + cl + '" x="' + n1(b.x) + '" y="' + y + '">' + t[2][i] + "</text>" : "") + (s ? '<text class="esq-tx' + cl + '" x="' + n1(b.x + num) + '" y="' + y + '">' + escapar(s) + "</text>" : "");
          }).join("") + "</g>");
          geo.etiquetas.push({ t: (t[2] ? t[2].join(" ").trim() + " " : "") + t[1].join(" "), m: b, pts: v.pts, si: !t[2], de: v.de, a: v.a });
        });
      });
      var marcas = unicos(this.flechasV.map(function (v) { return v.color || "fondo"; })).map(function (q) {
        return '<marker id="' + id0 + "-" + q + '" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" viewBox="0 0 10 10" refX="9" refY="5" orient="auto-start-reverse"><path class="d-punta d-pl" d="M0,0L10,5L0,10z"/><path class="d-punta d-pa" d="M0,0L10,5L0,10L0,7.6L5.5,5L0,2.4z"/></marker>';
      }).join("");
      geo.alto = this.alto; geo.forma = k.ancho ? "ancha" : "estrecha"; geo.niveles = true; geo.rotulos = this.rot;
      this.geo = geo;
      return '<svg class="esq-svg ' + k.clase + '" viewBox="' + n1(x0) + " 0 " + n1(x1 - x0) + " " + n1(this.alto) + '" role="group" aria-labelledby="' + id0 + "-t " + id0 + '-d"><title id="' + id0 + '-t">' + escapar(d.titulo) + '</title><desc id="' + id0 + '-d">' + escapar(d.descripcion) + "</desc><defs>" + marcas + "</defs>" + m.join("") + f.join("") + c.join("") + e.join("") + "</svg>";
    }
  };

  // Qué empieza plegado (decisión 597), en cualquier esquema: lo que no contiene nada y la carpeta con un solo elemento. El
  // autor lo cambia caja a caja, con «plegada» y «desplegada».
  function inicio(cajas, modo) {
    var pl = {};
    cajas.forEach(function (c) {
      var n = (c.contiene || []).length, carpeta = c.tipo === "zona" || c.tipo === "region";
      if (c.tipo === "nube" || c.tipo === "segmento" || c.tipo === "pieza" || c.tipo === "region" && !n) return;
      if (c.plegada || !c.desplegada && (modo === "plegado" || modo !== "desplegado" && (!carpeta || n < 2))) pl[c.id] = true;
    });
    return pl;
  }

  // La figura por niveles en la página: sus dos formas, el plegado y los ajustes que cambian el dibujo.
  function FiguraNiveles(fig) {
    var self = this, texto = fig.querySelector("script.esq-spec").textContent, con = {};
    this.fig = fig;
    this.datos = JSON.parse(texto);
    Array.prototype.forEach.call(fig.querySelectorAll("[data-ficha]"), function (f) { con[f.getAttribute("data-ficha")] = true; });
    this.lienzo = fig.querySelector(".esq-lienzo");
    this.formas = [ANCHA, ESTRECHA].map(function (k) { var f = new Niveles(JSON.parse(texto), k); f.d.conFicha = con; return f; });
    this.inicio = inicio(this.datos.cajas, this.datos.inicial);
    this.poner(this.modo() === "desplegadas" ? {} : self.inicio);
    this.escuchar();
  }
  FiguraNiveles.prototype = {
    modo: function () { return this.fig.getAttribute("data-d-cajas") || "plegadas"; },
    plegables: function () { return this.datos.cajas.map(function (c) { return c.id; }); },
    estado: function (ids) { var pl = {}; ids.forEach(function (i) { pl[i] = true; }); this.poner(pl); },
    poner: function (pl) {
      var croq = this.fig.getAttribute("data-d-forma") === "croqueta", r = {};
      Object.keys(pl).forEach(function (i) { if (pl[i]) r[i] = true; });
      this.plegadas = r;
      this.lienzo.innerHTML = this.formas.map(function (f) { return f.dibujar(r, croq); }).join("\n");
      if (this.fig._alDibujar) this.fig._alDibujar(this.lienzo);
    },
    geometrias: function () { return this.formas.map(function (f) { return f.geo; }); },
    geometria: function () { return this.formas[0].geo; },
    escuchar: function () {
      var self = this, fig = this.fig;
      if (typeof MutationObserver === "undefined") return;
      function cambia(b) {
        var id = b.getAttribute("data-esq-pliega"), pl = {}, abre = !!self.plegadas[id], y = b.getBoundingClientRect().top, hud = fig.querySelector(".d-hud:not([hidden]) .d-cerrar");
        if (hud) hud.click();
        Object.keys(self.plegadas).concat(abre && self.inicio[id] && self.modo() === "acordeon" ? Object.keys(self.inicio) : []).forEach(function (i) { pl[i] = true; });
        if (abre) delete pl[id]; else pl[id] = true;
        self.poner(pl);
        var n = [].slice.call(self.lienzo.querySelectorAll('[data-esq-pliega="' + id + '"]')).filter(function (x) { return x.getBoundingClientRect().width; })[0];
        if (n) { n.focus({ preventScroll: true }); raiz.scrollBy({ top: n.getBoundingClientRect().top - y, behavior: "instant" }); }
      }
      var boton = function (t) { return t.closest && t.closest("[data-esq-pliega]"); };
      fig.addEventListener("click", function (e) {
        var b = boton(e.target), t = e.target.closest && e.target.closest("[data-esq-accion]");
        if (b) { e.stopPropagation(); cambia(b); }
        else if (t) self.estado(t.getAttribute("data-esq-accion") === "plegar" ? self.plegables() : []);
      }, true);
      fig.addEventListener("keydown", function (e) {
        var b = boton(e.target);
        if (!b || e.key !== "Enter" && e.key !== " ") return;
        e.preventDefault(); e.stopPropagation(); cambia(b);
      }, true);
      var cajas = this.modo(), forma = fig.getAttribute("data-d-forma");
      new MutationObserver(function () {
        var c = self.modo(), f = fig.getAttribute("data-d-forma");
        if (c !== cajas) { cajas = c; forma = f; self.poner(c === "desplegadas" ? {} : self.inicio); }
        else if (f !== forma) { forma = f; self.poner(self.plegadas); }
      }).observe(fig, { attributes: true, attributeFilter: ["data-d-cajas", "data-d-forma"] });
    }
  };
  function crear(fig) {
    return JSON.parse(fig.querySelector("script.esq-spec").textContent).porNiveles ? new FiguraNiveles(fig) : new Figura(fig);
  }
  // Lo que se toca no baja de 24 × 24 px a ningún ancho: la figura encoge, así que la zona de los botones de plegar crece, desde su
  // centro, lo que haga falta (--esq-k, que usa esquemas.css); y sin tapar nada, porque es transparente y queda en su sitio.
  var TOQUE_MIN = 24, TOQUE_BASE = 28;
  function ajustarToques(fig) {
    function mide() {
      var svgs = fig.querySelectorAll("svg.esq-svg"), v = null, i;
      for (i = 0; i < svgs.length; i++) if (svgs[i].getBoundingClientRect().width) { v = svgs[i]; break; }
      if (!v || !v.viewBox || !v.viewBox.baseVal || !v.viewBox.baseVal.width) return;
      var esc = v.getBoundingClientRect().width / v.viewBox.baseVal.width;
      fig.style.setProperty("--esq-k", String(Math.max(1, Math.round(TOQUE_MIN / (TOQUE_BASE * esc) * 100) / 100)));
    }
    mide();
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(mide).observe(fig);
  }
  function iniciar() {
    Array.prototype.forEach.call(DOC.querySelectorAll("figure[data-esquema]"), function (f) {
      if (f._esq || f.hasAttribute("data-motor-error")) return;
      // Si no se puede dibujar, al lector no se le enseña nada: la figura se oculta con el motivo en data-motor-error,
      // como en motor.js; lo leen el generador, que entonces no deja la página, y comprobar_diagramas.py.
      try { f._esq = crear(f); ajustarToques(f); } catch (e) {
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
  var api = { iniciar: iniciar, colocar: colocar, Figura: Figura, crear: crear, usarDocumento: function (d) { DOC = d; } };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else {
    raiz.sfEsquemas = api;
    if (DOC.readyState === "loading") DOC.addEventListener("DOMContentLoaded", iniciar); else iniciar();
    // Una sección sustituida por su versión nueva trae sus figuras sin dibujar (tools/kit_documentos/actualizar.js).
    (raiz.sfAlActualizar = raiz.sfAlActualizar || []).push({ nombre: "esquemas", reiniciar: iniciar });
  }
})(this);
