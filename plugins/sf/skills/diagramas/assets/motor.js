/* Motor de los diagramas de la SF (skill diagramas, tarea 550; decisiones 572, 582, 583 y 584).
   La colocación, el trazado y el dibujo de la figura viven aquí; la página los ejecuta al cargar. Python valida la
   descripción al generar y solo incrusta su modelo ya validado (JSON, sin posiciones) en un contenedor:
     figure.diagrama.d-gen.d-motor (con su id y, si lo hay, data-d-tema) > script.d-modelo (type="application/json").
   Al cargar, cada contenedor se sustituye por la figura dibujada, antes de que diagramas.js la monte.
   Con carpetas, al cargar se dibuja lo que se ve y cada combinación de abiertas, la primera vez que se abre.
   Dibuja todos los tipos: arquitectura, piezas, estados, proceso, secuencia y fases, cada uno con su maquetación.
   Cada figura de referencia sale idéntica, carácter a carácter, mientras no se cambie a propósito (tests/test_motor_diagramas.py).
   Sin dependencias. En el navegador, window.sfMotor; en Node (pruebas), module.exports. */
(function (raiz) {
  'use strict';

  // ───────────────────────── constantes (los ajustes, los mismos que valida generar_diagrama.py) ─────────────────────────
  const CASILLAS = { tarjeta: true, color: true, notas: true, foco: true, resaltado: true, fichas: true, carriles: false,
    chips: false, recuento: false, regla: true, letra: false, estilos: true };
  const VARIANTES = { cajas: ['desplegadas', 'plegadas'], forma: ['redondeada', 'croqueta'] };
  const SELECTORES = ['cajas', 'forma', 'borde', 'fondo', 'orientacion', 'antetitulo', 'titulo', 'desc', 'pie', 'ayuda',
    'recorrido', 'lienzo', 'grosor', 'punta', 'esquinas', 'recuadro', 'fondo-nota', 'tamano-nota', 'lugar-nota',
    'cabecera-nota', 'detalle'];
  const TAM_NOTA = [['compacto', [7, 9, 8]], ['normal', [8, 10, 10]], ['amplio', [9, 11.5, 12]]];
  const ANCHO_LADO = 200;
  const LATERALES = new Set(['lado', 'izquierda']);
  const COLORES = ['acento', 'segundo', 'gris', 'verde', 'rojo', 'morado'];
  const ANCHO = { v: 400, h: 960 };
  const ANCHO_VA = 760;                  // la vertical ancha, por niveles (454)
  const ANCHO_H_SIN_SCROLL = 1104;
  const ANCHO_MAX_H = 4000;              // la horizontal con scroll, hasta este ancho; más, no se ofrece (431)
  const MAX_TODAS = 5;                   // hasta 5 carpetas, una vista por cada combinación de abiertas; con más, cada una sola y todas
  const LETRA = { h: 1, v: 7 / 6 };
  const K_SANS = .52, K_NEGRITA = .58, K_MONO = .6, K_CURSIVA = .46;
  const T_SUB = 20;
  // Las flechas, en todas las maquetaciones (570; decisión 591): por el lateral de un contenedor, por fuera, a FUERA de su
  // borde, y cada carril a CARRIL del otro; el último tramo recto, de PUNTA como poco (8 de la curva, 14 a la vista y 8 de
  // la punta) y el de salida, de SALIDA; y cada una, con su punto en el borde de la caja, a ANCLA del de otra.
  const FUERA = 20, CARRIL = 12, PUNTA = 30, SALIDA = 18, ANCLA = 12;
  const EN_REJILLA = new Set(['arquitectura', 'piezas']), CON_CAMINO = new Set(['estados', 'proceso']);

  class Error_ extends Error {}

  // ───────────────────────── Python en JS: formatos, redondeo, texto ─────────────────────────
  // round() de Python: al par en los empates exactos.
  function pyRound(x) {
    const f = Math.floor(x), d = x - f;
    if (d === .5) return f % 2 === 0 ? f : f + 1;
    return Math.round(x);
  }
  // El valor exacto de un número (toPrecision(100) da todas sus cifras: un double tiene una expansión decimal finita),
  // redondeado a q decimales al par en los empates, como hace Python: [negativo, n] con el valor n / 10^q.
  function exacto(x) {
    const s = Math.abs(x).toPrecision(100);
    const [ent, fra = ''] = s.split('.');
    return { neg: x < 0, ent, fra: fra.replace(/0+$/, '') };
  }
  function redondear(d, q) {
    const cifras = d.ent + d.fra, F = d.fra.length;
    if (q >= F) return BigInt(cifras) * 10n ** BigInt(q - F);
    const corte = cifras.length - (F - q);
    const base = corte > 0 ? BigInt(cifras.slice(0, corte)) : 0n;
    const resto = corte >= 0 ? cifras.slice(corte) : '0'.repeat(-corte) + cifras;
    const r0 = resto[0], sigue = /[1-9]/.test(resto.slice(1));
    if (r0 > '5' || (r0 === '5' && sigue) || (r0 === '5' && !sigue && base % 2n === 1n)) return base + 1n;
    return base;
  }
  function conDecimales(n, q) {
    let s = n.toString();
    if (q <= 0) return s + '0'.repeat(-q);
    s = s.padStart(q + 1, '0');
    return s.slice(0, s.length - q) + '.' + s.slice(s.length - q);
  }
  // f'{x:.Nf}'
  function fixed(x, n) {
    // toFixed redondea el valor exacto; solo difiere de Python en un empate, y un empate tiene justo n + 1 decimales
    const s = String(x), punto = s.indexOf('.');
    if (s.indexOf('e') < 0 && (punto < 0 ? 0 : s.length - punto - 1) !== n + 1) return x.toFixed(n);
    const d = exacto(x), v = redondear(d, n);
    return (d.neg ? '-' : '') + conDecimales(v, n);
  }
  const f1 = x => fixed(x, 1), f0 = x => fixed(x, 0);
  // f'{x:g}': 6 cifras significativas, sin ceros al final; notación científica fuera de 1e-4 .. 1e6.
  function fg(x) {
    if (x === 0) return '0';
    if (!isFinite(x)) return x > 0 ? 'inf' : x < 0 ? '-inf' : 'nan';
    const a = Math.abs(x);
    if (a >= 1e-4 && a < 999999) {           // lo mismo: un empate tiene justo 7 cifras; con 6 o menos, ya está
      const s = String(x), cifras = s.replace(/^-?0?\.?0*/, '').replace('.', '').length;
      if (cifras <= 6 && a < 1e5) return s;
      if (cifras > 7) { const p = x.toPrecision(6); return p.indexOf('.') < 0 ? p : p.replace(/\.?0+$/, ''); }
    }
    const d = exacto(x);
    let ex = d.ent !== '0' ? d.ent.length - 1 : -(d.fra.match(/^0*/)[0].length + 1);
    let n = redondear(d, 5 - ex);
    if (n.toString().length > 6) { ex += 1; n = redondear(d, 5 - ex); }
    const sg = d.neg ? '-' : '';
    const limpia = s => (s.indexOf('.') >= 0 ? s.replace(/0+$/, '').replace(/\.$/, '') : s);
    if (ex >= -4 && ex < 6) return sg + limpia(conDecimales(n, 5 - ex));
    const t = n.toString();
    return sg + limpia(t[0] + '.' + t.slice(1)) + 'e' + (ex < 0 ? '-' : '+') + String(Math.abs(ex)).padStart(2, '0');
  }
  // str() de un float de Python (los valores que en Python son siempre float: la letra, por ejemplo).
  const pf = x => (Number.isInteger(x) ? x.toFixed(1) : String(x));
  // html.escape
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
  const len = s => (/[\ud800-\udbff]/.test(s) ? [...s].length : s.length);
  const split = s => { const t = s.trim(); return t ? t.split(/\s+/) : []; };
  const rango = (a, b, paso = 1) => { const o = []; for (let i = a; paso > 0 ? i < b : i > b; i += paso) o.push(i); return o; };
  // sum() de Python: desde la 3.12, los decimales, con la compensación de Neumaier (el último decimal cambia frente a
  // sumar sin más); los enteros (un ancho o un hueco fijos) y el primer decimal, sin ella. sumaF: todos, decimales.
  function suma(xs, entero = Number.isInteger) {
    let s = 0, c = 0, decimales = false;
    for (const x of xs) {
      const t = s + x;
      const e = entero(x);
      if (!e && decimales) c += Math.abs(s) >= Math.abs(x) ? (s - t) + x : (x - t) + s;
      decimales = decimales || !e;
      s = t;
    }
    return s + c;
  }
  const sumaF = xs => suma(xs, () => false);
  const maxL = xs => { let m = xs[0]; for (const x of xs) if (x > m) m = x; return m; };
  const minL = xs => { let m = xs[0]; for (const x of xs) if (x < m) m = x; return m; };
  // min/max con key: el primero de los empatados; las claves pueden ser tuplas (arrays), comparadas como en Python.
  function cmp(a, b) {
    if (Array.isArray(a)) {
      for (let i = 0; i < Math.min(a.length, b.length); i++) { const c = cmp(a[i], b[i]); if (c) return c; }
      return a.length - b.length;
    }
    if (typeof a === 'boolean') { a = +a; b = +b; }
    return a < b ? -1 : a > b ? 1 : 0;
  }
  function minKey(xs, key) { let m, km, prim = true; for (const x of xs) { const k = key(x); if (prim || cmp(k, km) < 0) { m = x; km = k; prim = false; } } return m; }
  function maxKey(xs, key) { let m, km, prim = true; for (const x of xs) { const k = key(x); if (prim || cmp(k, km) > 0) { m = x; km = k; prim = false; } } return m; }
  function sortedKey(xs, key) {
    const t = xs.map((x, i) => [key(x), i, x]);
    const num = t.every(x => typeof x[0] === 'number');      // (solo números, lo más repetido: lo mismo, sin pasar por cmp)
    return t.sort(num ? (a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] - b[1]) : (a, b) => cmp(a[0], b[0]) || a[1] - b[1]).map(x => x[2]);
  }
  const zip = (a, b) => { const o = []; for (let i = 0; i < Math.min(a.length, b.length); i++) o.push([a[i], b[i]]); return o; };
  const pares = p => { const o = []; for (let i = 0; i + 1 < p.length; i++) o.push([p[i], p[i + 1]]); return o; };
  const reemplazaTodo = (s, a, b) => s.split(a).join(b);
  const reemplazaUno = (s, a, b) => { const i = s.indexOf(a); return i < 0 ? s : s.slice(0, i) + b + s.slice(i + a.length); };
  // json.dumps(x, ensure_ascii=False)
  function pyJson(x) {
    if (x instanceof Map) return '{' + [...x].map(([k, v]) => JSON.stringify(k) + ': ' + pyJson(v)).join(', ') + '}';
    if (Array.isArray(x)) return '[' + x.map(pyJson).join(', ') + ']';
    if (x && typeof x === 'object') return '{' + Object.keys(x).map(k => JSON.stringify(k) + ': ' + pyJson(x[k])).join(', ') + '}';
    return JSON.stringify(x);
  }
  function permutaciones(n) {
    const out = [], usado = new Array(n).fill(false), cur = [];
    (function ir() {
      if (cur.length === n) { out.push(cur.slice()); return; }
      for (let i = 0; i < n; i++) if (!usado[i]) { usado[i] = true; cur.push(i); ir(); cur.pop(); usado[i] = false; }
    })();
    return out;
  }
  function producto(listas) {
    let out = [[]];
    for (const l of listas) { const n = []; for (const a of out) for (const x of l) n.push(a.concat([x])); out = n; }
    return out;
  }

  const anchoTexto = (t, fs, k = K_SANS) => len(t) * fs * k;

  // una línea que empieza por un separador (o vacía)
  const empiezaMal = t => { const p = t.slice(0, 1); return p === '' || '·/→|-'.indexOf(p) >= 0; };

  function envolver(t, w, fs, k = K_SANS) {
    const lineas = [];
    for (const pal of split(t)) {
      if (lineas.length && anchoTexto(lineas[lineas.length - 1] + ' ' + pal, fs, k) <= w) lineas[lineas.length - 1] += ' ' + pal;
      else if (anchoTexto(pal, fs, k) <= w) lineas.push(pal);
      else throw new Error_(`«${pal}» no cabe en ${f0(w)} de ancho: acórtalo`);
    }
    return lineas.length ? lineas : [''];
  }

  const cabeceraNota = t => (t.toUpperCase() === t ? t.slice(0, 1) + t.slice(1).toLowerCase() : t);

  function notasSvg(m, o, w, x = 8, y = 8) {
    const e = LETRA[o], grupos = {}, altos = {};
    for (const [tam, [fe0, fx0, pad0]] of TAM_NOTA) {
      const fe = pyRound(fe0 * e * 2) / 2, fx = pyRound(fx0 * e * 2) / 2, pad = pyRound(pad0 * e);
      let yy = y;
      const o_ = [];
      for (const [cab, txt] of m.notas) {
        const cabs = envolver(cab, w - 24, fe, K_MONO), lineas = envolver(txt, w - 24, fx);
        const pc = pyRound(fe * 1.5), pt = pyRound(fx * 1.45);
        const y1 = pad + fe;
        const yt = y1 + pc * (cabs.length - 1) + fx + pad * .8;
        const h = yt + pt * (lineas.length - 1) + pad;
        let g = `<g class="d-nota"><rect class="d-nota-c" x="${fg(x)}" y="${fg(yy)}" width="${fg(w)}" height="${fg(h)}" rx="4"/>`
          + `<rect class="d-nota-b" x="${fg(x)}" y="${fg(yy)}" width="3" height="${fg(h)}"/>`;
        cabs.forEach((t, i) => { g += `<text class="d-nota-t d-etiqueta" x="${fg(x + 12)}" y="${fg(yy + y1 + pc * i)}" font-size="${pf(fe)}">${esc(cabeceraNota(t))}</text>`; });
        lineas.forEach((t, i) => { g += `<text class="d-nota-x" x="${fg(x + 12)}" y="${fg(yy + yt + pt * i)}" font-size="${pf(fx)}">${esc(t)}</text>`; });
        o_.push(g + '</g>');
        yy += h + 8;
      }
      grupos[tam] = o_.join('');
      altos[tam] = yy - 8 - y;
    }
    return [grupos, altos];
  }

  // ───────────────────────── geometría ─────────────────────────
  class R {
    constructor(x, y, w, h) { this.x = x; this.y = y; this.w = w; this.h = h; }
    get r() { return this.x + this.w; }
    get b() { return this.y + this.h; }
    get cx() { return this.x + this.w / 2; }
    get cy() { return this.y + this.h / 2; }
    mas(m) { return new R(this.x - m, this.y - m, this.w + 2 * m, this.h + 2 * m); }
    corta(o) { return Math.min(this.r, o.r) > Math.max(this.x, o.x) && Math.min(this.b, o.b) > Math.max(this.y, o.y); }
  }

  function segRect(a, b, m = 0) {
    const [x1, y1] = a, [x2, y2] = b;
    return new R(Math.min(x1, x2) - m, Math.min(y1, y2) - m, Math.abs(x2 - x1) + 2 * m, Math.abs(y2 - y1) + 2 * m);
  }

  const T_ETQ = [.5, .3, .7, .2, .8, .4, .6, .1, .9, .15, .85, .25, .75, .35, .65, .45, .55];
  function sitiosEtiqueta(puntos, w, h) {
    const out = [];
    for (const [a, b] of pares(puntos)) {
      const vertical = a[0] === b[0];
      const largo = vertical ? Math.abs(b[1] - a[1]) : Math.abs(b[0] - a[0]);
      for (const t_ of T_ETQ) {
        const px = a[0] + (b[0] - a[0]) * t_, py = a[1] + (b[1] - a[1]) * t_;
        if (vertical) {
          if (largo < h + 16) continue;
          out.push(new R(px + 8, py - h / 2, w, h), new R(px - 8 - w, py - h / 2, w, h));
        } else {
          const x1 = Math.min(a[0], b[0]), x2 = Math.max(a[0], b[0]);
          if (largo >= w + 16) out.push(new R(px - w / 2, py - 8 - h, w, h), new R(px - w / 2, py + 8, w, h));
          out.push(new R(x1 + 8, py + 8, w, h), new R(x1 + 8, py - 8 - h, w, h), new R(x2 - 8 - w, py + 8, w, h), new R(x2 - 8 - w, py - 8 - h, w, h));
        }
      }
    }
    return out;
  }

  function lineaDeZona(m, ids) {
    ids = new Set(ids);
    const cuenta = new Map();
    for (const f of m.flechas) if (ids.has(f.de) && ids.has(f.a) && f.linea) cuenta.set(f.linea, (cuenta.get(f.linea) || 0) + 1);
    return cuenta.size ? maxKey([...cuenta.keys()], k => [cuenta.get(k), k === 'acento']) : '';
  }

  function carpetaD(x, y, w, h, tx, wt, T, r = 8, derecha = false) {
    const b = y + h, d = x + w;
    if (derecha && wt > w - r) {
      return `M${fg(x)},${fg(b - r)} V${fg(y + 4)} Q${fg(x)},${fg(y)} ${fg(x + 4)},${fg(y)} H${fg(x + wt - 8)} L${fg(x + wt)},${fg(y + T)} H${fg(d)} `
        + `V${fg(b - r)} Q${fg(d)},${fg(b)} ${fg(d - r)},${fg(b)} H${fg(x + r)} Q${fg(x)},${fg(b)} ${fg(x)},${fg(b - r)} Z`;
    }
    tx = Math.min(Math.max(tx, x), x + w - r - wt);
    const fin = `H${fg(d - r)} Q${fg(d)},${fg(y + T)} ${fg(d)},${fg(y + T + r)} V${fg(b - r)} Q${fg(d)},${fg(b)} ${fg(d - r)},${fg(b)} `
      + `H${fg(x + r)} Q${fg(x)},${fg(b)} ${fg(x)},${fg(b - r)} Z`;
    const pest = `V${fg(y + 4)} Q${fg(tx)},${fg(y)} ${fg(tx + 4)},${fg(y)} H${fg(tx + wt - 8)} L${fg(tx + wt)},${fg(y + T)} `;
    if (tx <= x + 1) return `M${fg(x)},${fg(b - r)} ` + pest + fin;
    return `M${fg(x)},${fg(b - r)} V${fg(y + T + r)} Q${fg(x)},${fg(y + T)} ${fg(x + r)},${fg(y + T)} H${fg(tx)} ` + pest + fin;
  }

  const signo = (a, b) => (b > a) - (b < a);
  function codo(p, r = 8) {
    const d = [`M${fg(p[0][0])},${fg(p[0][1])}`];
    for (let i = 1; i < p.length - 1; i++) {
      const [xa, ya] = p[i - 1], [xb, yb] = p[i], [xc, yc] = p[i + 1];
      const s1 = [signo(xa, xb), signo(ya, yb)], s2 = [signo(xb, xc), signo(yb, yc)];
      const q = Math.min(r, Math.abs(xb - xa) / 2 + Math.abs(yb - ya) / 2, Math.abs(xc - xb) / 2 + Math.abs(yc - yb) / 2);
      d.push(`L${fg(xb - s1[0] * q)},${fg(yb - s1[1] * q)} Q${fg(xb)},${fg(yb)} ${fg(xb + s2[0] * q)},${fg(yb + s2[1] * q)}`);
    }
    d.push(`L${fg(p[p.length - 1][0])},${fg(p[p.length - 1][1])}`);
    return d.join(' ');
  }

  const mismoPunto = (a, b) => a[0] === b[0] && a[1] === b[1];
  const mismoTramo = (s, t) => mismoPunto(s[0], t[0]) && mismoPunto(s[1], t[1]);
  // sumaF de lo que mide cada tramo, con las mismas operaciones y sin crear listas: se mide cada ruta candidata
  function largoCamino(p) {
    let s = 0, c = 0;
    for (let i = 0; i + 1 < p.length; i++) {
      const a = p[i], b = p[i + 1], x = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]), t = s + x;
      if (i) c += Math.abs(s) >= Math.abs(x) ? (s - t) + x : (x - t) + s;
      s = t;
    }
    return s + c;
  }

  // ───────────────────────── lienzo ─────────────────────────
  // los cuatro lados de un marco (con T, el de arriba bajo la pestaña), en el orden de Lienzo.zona y carpeta_dentro
  function bordes(rc, T) {
    return [[[rc.x, rc.y + T], [rc.r, rc.y + T]], [[rc.r, rc.y + T], [rc.r, rc.b]], [[rc.x, rc.b], [rc.r, rc.b]], [[rc.x, rc.y], [rc.x, rc.b]]];
  }

  class Lienzo {
    constructor(m, o, cajas = 'desplegadas', forma = 'redondeada') {
      this.m = m; this.o = o;
      this.W = o === 'h' ? (m._ancho_h || ANCHO[o]) : (m._ancho_v || ANCHO[o]);
      this.toque = m._carriles ? Math.floor(30 * Math.max(1, this.W / ANCHO.v)) + 1 : 30;      // lo que se pulsa, 24 px o más en el móvil también con carriles
      this.scroll = o === 'h' && this.W > (EN_REJILLA.has(m.tipo) ? ANCHO_H_SIN_SCROLL : ANCHO[o]);
      const e = this.escala = LETRA[o];
      const medio = v => pyRound(v * e * 2) / 2;
      this.fn = medio(12); this.fs = medio(9); this.fe = medio(8); this.fc = medio(12); this.fx = medio(10);
      this.fz = medio(13); this.fsz = medio(10);
      this.ft = medio(10);
      this.tope = 0;
      this.pestanas = new Map();
      this.dentro_pend = [];
      this.dentro_alt = new Map();
      this.abiertas = []; this.bloque_zona = new Map(); this.fijas = new Set(); this.centradas = new Set(); this.subzonas = new Set();
      this.ordenNodos = m.orden.slice();    // el orden en que se emiten las cajas
      this.hechos = [];                     // lo que deja en el lienzo cada colocación (medirDentro lo repite)
      this.color_zona = new Map();
      for (const [nombre, ids] of m.zonas.concat(m.subzonas || [])) this.color_zona.set(nombre, lineaDeZona(m, ids));
      this.pn = pyRound(15 * e); this.ps = pyRound(13 * e);
      this.pnn = pyRound(this.fn * 1.35 * 2) / 2;
      this.partir_nombres = false;
      this.variante = [cajas, forma];
      this.plegadas = cajas === 'plegadas'; this.croqueta = forma === 'croqueta';
      this.chips = m.orden.some(n => m.nodos[n].chip);
      const extra = this.chips ? 16 : 0;
      this.alto0 = pyRound(((extra ? 48 : 40) + extra) * e); this.alto1 = pyRound((56 + extra) * e);
      this.alto = this.plegadas ? this.alto0 : this.alto1;
      this.pad = this.croqueta ? 44 : 32;
      const sufijo = (this.plegadas ? '-p' : '') + (this.croqueta ? '-c' : '');
      this.pref = `${m.id}-${o}${sufijo}`;
      this.fondo = []; this.flechas = []; this.etiquetas = []; this.nodos = [];
      this.plano = new Map();               // 'clase\0clave' → valor; las flechas, por su objeto, en planoF
      this.planoF = new Map();
      this.zid_de = new Map(Object.entries(m.zona_nombre || {}).map(([k, v]) => [v, k]));
      this.capa_zonas = new Map(); this.nodos_de = new Map();
      this.marcos = new Map();
      this.plegar = []; this.tapas = []; this.nombres_zona = []; this.zonas_rc = [];
      this.nuevos = new Set(m.orden.filter(k => m.nodos[k].clases.has('nuevo')));
      this.cajas = new Map();
      this.radio = new Map();
      this.obst = []; this.segs = [];
      this.caminos = []; this.rotulos = [];
      this.H = 0;
      this.hueco = true;
      this.notas_dentro = false;
      this.pendientes = [];
    }

    poner(clase, clave, valor, nombre) {
      const doble = () => new Error_(`fallo de la skill: ${clase} «${nombre || clave}» se dibuja dos veces (cada elemento, una vez: decisión 428)`);
      if (clase === 'flecha') {
        if (this.planoF.has(clave)) throw doble();
        this.planoF.set(clave, valor);
        return;
      }
      const k = clase + '\u0000' + clave;
      if (this.plano.has(k)) throw doble();
      if (clase === 'nodo' && !(clave in this.m.nodos)) throw new Error_(`fallo de la skill: se dibuja «${clave}», que no es ningún nodo de los datos`);
      this.plano.set(k, valor);
    }

    zid(nombre) { return this.zid_de.has(nombre) ? this.zid_de.get(nombre) : nombre; }

    radioDe(nid, d) { return this.radio.has(nid) ? this.radio.get(nid) : d; }

    nodo(nid, rc) {
      const n = this.m.nodos[nid];
      this.poner('nodo', nid, rc);
      this.cajas.set(nid, rc);
      this.obst.push(rc);
      if (n.clases.has('fuera')) {
        this.radio.set(nid, rc.w / 2);
        const cx = rc.cx, cy = rc.cy, r = rc.w / 2 - 1;
        const o = [`<g data-fuera="${nid}" class="d-fuera${n.clases.has('persona') ? ' d-persona' : ''}">`];
        if (n.clases.has('persona')) {
          o.push(`<g class="d-icono-persona"><circle cx="${fg(cx)}" cy="${fg(rc.y + 4)}" r="4"/>`
            + `<path d="M${fg(rc.x)},${fg(rc.b + 1)} q0,-7.5 ${fg(rc.w / 2)},-7.5 q${fg(rc.w / 2)},0 ${fg(rc.w / 2)},7.5 z"/></g>`);
        } else o.push(`<circle class="d-bola" cx="${fg(cx)}" cy="${fg(cy)}" r="${fg(r)}"/>`);
        if (n.nombre) {
          const fz = this.fe + 1;
          const [lin, wt] = this.nombreFuera(n);
          const paso = pyRound(fz * 1.3), ht = pyRound(fz * 1.3) * (lin.length - 1) + fz;
          let x, y;
          if (n.lado_nombre === 'a') { x = rc.x; y = rc.y - 4 - ht; }
          else if (n.lado_nombre === 'ai') { x = rc.r - wt; y = rc.y - 4 - ht; }
          else if (this.o === 'v' && n.lado_nombre !== 'd') { x = rc.x - 8 - wt; y = cy - ht / 2 - 2; }
          else { x = rc.r + 8; y = cy - ht / 2 - 2; }
          lin.forEach((t, i) => {
            o.push(`<text class="d-fuera-n" x="${fg(x)}" y="${f1(y + fz * .86 + paso * i)}" font-size="${pf(fz)}">${esc(t)}</text>`);
          });
          this.obst.push(new R(x - 2, y - 2, wt + 4, ht + 6));
        }
        this.nodos_de.set(nid, o.join('') + '</g>');
        return;
      }
      if (n.clases.has('final')) {
        const cx = rc.cx, cy = rc.y + 10;
        const o = [`<g data-nodo="${nid}" class="d-nodo d-final"><rect class="d-caja d-toque" x="${fg(rc.x)}" y="${fg(rc.y)}" width="${fg(rc.w)}" height="${fg(rc.h)}"/>`
          + `<circle class="d-fin-a" cx="${fg(cx)}" cy="${fg(cy)}" r="8"/><circle class="d-fin" cx="${fg(cx)}" cy="${fg(cy)}" r="4"/>`];
        this.partir(n.nombre, rc.w, this.fc, K_CURSIVA).forEach((t, i) => {
          o.push(`<text class="d-cl" x="${fg(cx)}" y="${fg(cy + 12 + this.fc + pyRound(this.fc * 1.4) * i)}" font-size="${pf(this.fc)}" text-anchor="middle">${esc(t)}</text>`);
        });
        this.nodos_de.set(nid, o.join('') + '</g>');
        return;
      }
      if (n.clases.has('bloque')) { this.bloque(nid, n, rc); return; }
      const clases = [...n.clases].filter(c => ['foco', 'salida', 'externo', 'fin', 'dec', 'accion', 'previsto', 'nuevo'].includes(c)).sort().join(' ');
      let forma;
      if (n.clases.has('dec')) {
        forma = `<polygon class="d-caja" points="${fg(rc.x)},${fg(rc.cy)} ${fg(rc.x + 18)},${fg(rc.y)} ${fg(rc.r - 18)},${fg(rc.y)} `
          + `${fg(rc.r)},${fg(rc.cy)} ${fg(rc.r - 18)},${fg(rc.b)} ${fg(rc.x + 18)},${fg(rc.b)}"/>`;
      } else {
        const rx = this.croqueta || n.clases.has('accion') ? Math.min(rc.h, rc.w) / 2 : 6;
        this.radio.set(nid, rx);
        forma = `<rect class="d-caja" x="${fg(rc.x)}" y="${fg(rc.y)}" width="${fg(rc.w)}" height="${fg(rc.h)}" rx="${fg(rx)}"/>`;
      }
      const margen = 16 + (this.croqueta ? 12 : 0);
      const ech = this.m._carriles ? this.W / ANCHO.v : 1, fch = pyRound(7 * this.escala * ech * 2) / 2, mch = 6 * ech;
      const chip = n.chip ? [rc.x + 8 + (this.radioDe(nid, 6) - 6) * .45, rc.y + 8, anchoTexto(n.chip, fch, K_MONO + .1) + 2 * mch, fch + 8 * ech] : null;
      // con la marca de final y alto para dos líneas, el nombre se parte antes que pisarla
      const marca = n.clases.has('fin') && rc.h >= this.alto + this.pnn - .5 ? 28 : 0;
      let nombres = anchoTexto(n.nombre, this.fn, K_NEGRITA) <= rc.w - margen - marca ? [n.nombre] : null;
      if (nombres === null) {
        try {
          if (!this.partir_nombres) throw new Error_('');
          nombres = this.partir(n.nombre, rc.w - margen, this.fn, K_NEGRITA);
        } catch (err) {
          if (!(err instanceof Error_)) throw err;
          throw new Error_(`el nombre «${n.nombre}» no cabe en su caja: acórtalo`);
        }
      }
      const extra = this.pnn * (nombres.length - 1);
      const subs = n.sub ? this.partir(n.sub, rc.w - margen - 8, this.fs, K_MONO) : [];
      const alto = this.fn + extra + (subs.length && !this.plegadas ? this.pn + this.ps * (subs.length - 1) : 0);
      const y = rc.cy - alto / 2 + this.fn * .8;
      if (subs.length && !n.clases.has('dec')) {
        const hd = !this.plegadas ? rc.h : this.alto1 + extra + this.ps * (subs.length - 1);
        const hp = !this.plegadas ? this.alto0 + extra : rc.h;
        const pnn = extra ? ` data-pnn="${fg(this.pnn)}"` : '';
        forma = reemplazaUno(forma, '<rect class="d-caja" ', `<rect class="d-caja" data-hd="${fg(hd)}" data-hp="${fg(hp)}" data-pn="${this.pn}" data-ps="${this.ps}"${pnn} `);
        const k = 11 + (this.radioDe(nid, 6) - 6) * .2;
        const px = rc.x + k, py = rc.y + k;
        const mov = n.chip ? ` style="--dx:${f1(chip[0] + chip[2] + 10 - px)}px; --dy:${f1(chip[1] + chip[3] / 2 - py)}px"` : '';
        this.plegar.push(`<g class="d-plegar" data-plegar="${nid}"${mov}><circle class="d-plegar-t" cx="${fg(px)}" cy="${fg(py)}" r="${fg(this.toque / 2)}"/>`
          + `<circle class="d-plegar-p" cx="${fg(px)}" cy="${fg(py)}" r="3.5"/></g>`);
      }
      const ks = (this.m.subzonas || []).findIndex(([, ids]) => ids.includes(nid));
      const sub = ks >= 0 ? ` data-sub="${ks}"` : '';
      const o = [`<g data-nodo="${nid}"${sub} class="d-nodo ${clases}${n.chip ? ' d-con-chip' : ''}">${forma}`];
      if (n.chip) {
        o.push(`<g class="d-chip-g"><rect class="d-chip-c" x="${fg(chip[0])}" y="${fg(chip[1])}" width="${f1(chip[2])}" height="${fg(chip[3])}" rx="2"/>`
          + `<text class="d-chip" x="${fg(chip[0] + mch)}" y="${f1(chip[1] + chip[3] / 2 + fch * .36)}" font-size="${pf(fch)}">${esc(n.chip)}</text></g>`);
      }
      nombres.forEach((t, i) => {
        o.push(`<text class="d-nn" x="${fg(rc.cx)}" y="${f1(y + this.pnn * i)}" font-size="${pf(this.fn)}" text-anchor="middle">${esc(t)}</text>`);
      });
      subs.forEach((s, i) => {
        const oculto = this.plegadas ? ' d-plegado' : '';
        o.push(`<text class="d-sb${oculto}" x="${fg(rc.cx)}" y="${f1(y + extra + this.pn + this.ps * i)}" font-size="${pf(this.fs)}" text-anchor="middle">${esc(s)}</text>`);
      });
      if (n.clases.has('fin')) {
        o.push(`<circle class="d-fin-a" cx="${fg(rc.r - 14)}" cy="${fg(rc.y + 14)}" r="6"/><circle class="d-fin" cx="${fg(rc.r - 14)}" cy="${fg(rc.y + 14)}" r="3"/>`);
      }
      this.nodos_de.set(nid, o.join('') + '</g>');
    }

    tabBloque(nombre) {
      return [anchoTexto(nombre, this.ft, K_MONO) + len(nombre) * this.ft * .06 + 20, this.ft + 9];
    }

    // Un bloque cerrado (decisión 415): una carpeta, la misma que su zona abierta, con su nombre en la pestaña y, en el
    // cuerpo, qué hace y cuántos pasos tiene. rc la abarca entera; si no trae el alto de la pestaña, va encima.
    bloque(nid, n, rc) {
      this.radio.set(nid, 6);
      const [wt, T] = this.tabBloque(n.nombre);
      if (rc.h < (this.alto_b || this.alto) + T - 1) {     // la carpeta no lleva chip: su alto, el de una caja sin él
        rc = new R(rc.x, rc.y - T, rc.w, rc.h + T);
        this.cajas.set(nid, rc);
        this.tope = Math.min(this.tope, rc.y - 4);
      }
      // una pestaña más ancha que su carpeta que saldría del dibujo por la izquierda: sobresale por la derecha
      const d = carpetaD(rc.x, rc.y, rc.w, rc.h, rc.x, wt, T, 6, rc.r - 6 - wt < 4 && rc.x + wt <= this.W - 4);
      this.pestanas.set(nid, [rc.x, rc.x + wt, T]);
      const tinte = n.linea ? ` d-tinte-${n.linea}` : '';
      const cy = rc.y + T + (rc.h - T) / 2;
      const lineas = lineasBloque(n.sub, rc.w - 24, this.fn), paso = pyRound(this.fn * 1.35);
      this.nodos_de.set(nid, `<g data-nodo="${nid}" class="d-nodo bloque">`
        + `<path class="d-carpeta-base" d="${d}"/><path class="d-carpeta${tinte}" d="${d}"/><path class="d-caja d-toque" d="${d}"/>`
        + `<text class="d-bloque-n" x="${fg(rc.x + 10)}" y="${f1(rc.y + T / 2 + this.ft * .36)}" font-size="${pf(this.ft)}">${esc(n.nombre)}</text>`
        + lineas.map((t, i) => `<text class="d-bloque-s" x="${fg(rc.cx)}" y="${f1(cy + this.fn * .36 + paso * (i - (lineas.length - 1) / 2))}" `
          + `font-size="${pf(this.fn)}" text-anchor="middle">${esc(t)}</text>`).join('') + '</g>');
    }

    // Lo que una colocación deja en el lienzo aunque solo mida: se hace y se apunta, para repetirlo si la medida se guarda.
    hace(f) { f(this); this.hechos.push(f); }

    agregaNodos(nodos) {
      for (const [n, v] of nodos) {
        if (!(n in this.m.nodos)) this.ordenNodos.push(n);
        this.m.nodos[n] = v;
      }
    }

    nombreFuera(n) {
      const fz = this.fe + 1, ic = 0;
      let lin = this.partir(n.nombre, 96, fz, K_MONO);
      if (!lin.length) lin = [n.nombre];
      return [lin, maxL(lin.map(t => anchoTexto(t, fz, K_MONO))) + ic];
    }

    partir(t, w, fs, k = K_SANS) {
      if (anchoTexto(t, fs, k) <= w) return [t];
      let pal = split(t), cortes = [];
      if (pal.length === 1 && t.indexOf('/') >= 0) {
        pal = t.match(/[^/]*\/|[^/]+$/g) || [];
        for (let i = 1; i < pal.length; i++) cortes.push([pal.slice(0, i).join(''), pal.slice(i).join('')]);
      } else {
        for (let i = 1; i < pal.length; i++) cortes.push([pal.slice(0, i).join(' '), pal.slice(i).join(' ')]);
      }
      cortes = cortes.filter(c => c.every(x => anchoTexto(x, fs, k) <= w));
      const lineas = cortes.length ? minKey(cortes, c => [empiezaMal(c[1]), Math.abs(len(c[0]) - len(c[1]))]).slice() : [];
      if (!lineas.length) throw new Error_(`«${t}» no cabe en ${f0(w)} de ancho: acórtalo`);
      return lineas;
    }

    medidaNodo(nid, minimo = 0, sub = true) {
      const n = this.m.nodos[nid];
      if (n.clases.has('bloque')) return Math.max(minimo, 2 * this.tabBloque(n.nombre)[0] + 8, anchoTexto(n.sub, this.fn, K_SANS) + this.pad);
      const fin = n.clases.has('fin') ? 24 : 0;
      return Math.max(minimo, anchoTexto(n.nombre, this.fn, K_NEGRITA) + this.pad + fin,
        n.sub && sub ? anchoTexto(n.sub, this.fs, K_MONO) + this.pad : 0);
    }

    lineasSub(nid, w) {
      const n = this.m.nodos[nid];
      return n.sub ? this.partir(n.sub, w - this.pad + 8, this.fs, K_MONO).length : 1;
    }

    contacto(nid, p, q, hueco) {
      const c = this.cajas.get(nid), r = this.radioDe(nid, 0);
      const [x, y] = p;
      if (this.pestanas.has(nid) && q[0] === x && q[1] < y && Math.abs(y - (c.y - hueco)) <= 1) {
        const [x0, x1, T] = this.pestanas.get(nid);
        if (!(x0 <= x && x <= x1)) return [x, c.y + T - hueco];
        if (x > x1 - 8) return [x, c.y + T * (x - (x1 - 8)) / 8 - hueco];
      }
      if (this.pestanas.has(nid) && q[0] === x && q[1] < y) {
        const [x0, x1, T] = this.pestanas.get(nid);
        if (x0 <= x && x <= x1 && Math.abs(y - (c.y + T - hueco)) <= 1) return [x, c.y + (x > x1 - 8 ? T * (x - (x1 - 8)) / 8 : 0) - hueco];
      }
      const nn = this.m.nodos[nid];
      if (c && nn && nn.clases.has('dec') && q[1] === y && q[0] !== x) {
        const k = 18 * Math.min(1, Math.abs(y - c.cy) / (c.h / 2));
        if (q[0] < x && x >= c.x - hueco - 1 && x <= c.x + 1) return [c.x + k - hueco, y];      // (puede venir ya en el borde)
        if (q[0] > x && x <= c.r + hueco + 1 && x >= c.r - 1) return [c.r - k + hueco, y];
        return p;
      }
      if (!c || r <= 0) return p;
      const dentro = (v, a, b) => {
        let d = v < a + r ? (a + r - v) : v > b - r ? (v - (b - r)) : 0;
        d = Math.min(Math.max(d, 0), r);
        return r - (r * r - d * d) ** .5;
      };
      if (q[0] === x && q[1] !== y) {
        if (q[1] < y && Math.abs(y - (c.y - hueco)) <= 1) return [x, c.y + dentro(x, c.x, c.r) - hueco];
        if (q[1] > y && Math.abs(y - (c.b + hueco)) <= 1) return [x, c.b - dentro(x, c.x, c.r) + hueco];
      } else if (q[1] === y) {
        if (q[0] < x && Math.abs(x - (c.x - hueco)) <= 1) return [c.x + dentro(y, c.y, c.b) - hueco, y];
        if (q[0] > x && Math.abs(x - (c.r + hueco)) <= 1) return [c.r - dentro(y, c.y, c.b) + hueco, y];
      }
      return p;
    }

    apartar(fl, pts) {
      const tramos = q => pares(q).map(([a, b], i) => [i, a, b]).filter(([, a, b]) => Math.abs(a[0] - b[0]) < 1 || Math.abs(a[1] - b[1]) < 1);
      const comun = (a, b, otros, tol = 2) => {
        const v = Math.abs(a[0] - b[0]) < 1;
        const [k, j] = v ? [0, 1] : [1, 0];
        const lo = Math.min(a[j], b[j]), hi = Math.max(a[j], b[j]);
        for (const [c, d] of otros) {
          if ((Math.abs(c[0] - d[0]) < 1) !== v || Math.abs(c[k] - a[k]) >= tol) continue;
          if (Math.min(hi, Math.max(c[j], d[j])) - Math.max(lo, Math.min(c[j], d[j])) > 2) return true;
        }
        return false;
      };
      const enBorde = (n, q, v) => {
        const r = this.cajas.get(n);
        if (r === undefined) return n === 'inicio';
        if (r.w <= 16 && r.h <= 16) return false;
        return v ? r.x + 6 <= q[0] && q[0] <= r.r - 6 : r.y + 6 <= q[1] && q[1] <= r.b - 6;
      };
      const otros = [];
      for (const [, q] of this.caminos) for (const s of pares(q)) otros.push(s);
      if (!otros.length || pts.length < 2) return pts;
      for (let it = 0; it < pts.length + 2; it++) {
        const mal = tramos(pts).find(([, a, b]) => comun(a, b, otros));
        if (mal === undefined) return pts;
        const [i, a, b] = mal;
        const v = Math.abs(a[0] - b[0]) < 1;
        let hecho = null;
        for (const d of [14, -14, 20, -20, 8, -8]) {
          const q = pts.slice();
          const mueve = t => (v ? [t[0] + d, t[1]] : [t[0], t[1] + d]);
          q[i] = mueve(q[i]); q[i + 1] = mueve(q[i + 1]);
          if (i === 0 && !enBorde(fl.de, q[0], v)) continue;
          if (i + 1 === q.length - 1 && !enBorde(fl.a, q[q.length - 1], v)) continue;
          if (Math.min(minL(q.map(t => t[0])), minL(q.map(t => t[1]))) < 0) continue;
          const nuevos = [i - 1, i, i + 1].filter(j => j >= 0 && j < q.length - 1).map(j => [q[j], q[j + 1]]);
          if (nuevos.some(([c, e]) => comun(c, e, otros, 4))) continue;
          let pisa = false;
          for (const [c, e] of nuevos) {
            for (const [n, r] of this.cajas) {
              if (n !== fl.de && n !== fl.a && r.w > 16 && !n.startsWith('_b') && segRect(c, e, 1).corta(new R(r.x + 2, r.y + 2, r.w - 4, r.h - 4))) { pisa = true; break; }
            }
            if (pisa) break;
          }
          if (pisa) continue;
          hecho = q;
          break;
        }
        if (hecho === null) return pts;
        pts = hecho;
      }
      return pts;
    }

    flecha(fl, puntos, etiqueta = true) {
      this.poner('flecha', fl, fl, `${fl.de} > ${fl.a}`);
      let clases = ['d-fl'];
      if (fl.linea) clases.push(`d-l-${fl.linea}`);
      if (['discontinua', 'previsto', 'vuelta'].some(c => fl.clases.has(c))) clases.push('d-discontinua');
      if (['vuelta', 'claude'].some(c => fl.clases.has(c))) clases.push('d-vuelta');
      if (fl.clases.has('principal')) clases.push('d-principal');
      if (fl.clases.has('flujo')) clases.push('d-principal d-flujo');
      if (fl.clases.has('nuevo') || this.nuevos.has(fl.de) || this.nuevos.has(fl.a)) clases.push('d-nuevo');
      puntos = this.apartar(fl, puntos.slice());
      if (fl.zona_rc) {
        puntos = recortar(puntos, fl.zona_rc);
        fl = Object.assign({}, fl, { a: fl.zona });
      }
      if (fl.de !== 'inicio') puntos[0] = this.contacto(fl.de, puntos[0], puntos[1], 0);
      puntos[puntos.length - 1] = this.contacto(fl.a, puntos[puntos.length - 1], puntos[puntos.length - 2], 2);
      let punta = fl.clases.has('sin-punta') ? '' : ` marker-end="url(#${this.pref}-m)"`;
      let cabeza = '';
      const [x1, y1] = puntos[puntos.length - 2], [x2, y2] = puntos[puntos.length - 1];
      const lg = Math.max(Math.abs(x2 - x1), Math.abs(y2 - y1));
      if (fl.de.startsWith('_b') && fl.a.startsWith('_b') && lg >= 18) {
        clases = clases.filter(c => c !== 'd-discontinua').concat(['d-fl-bloque']);
        for (const [a, b] of pares(puntos)) this.obst.push(segRect(a, b, 3));
        if (!fl.clases.has('sin-punta')) {
          const ux = (x2 - x1) / lg, uy = (y2 - y1) / lg;
          const L_ = Math.min(14, lg - 2);
          const bx = x2 - ux * L_, by = y2 - uy * L_;
          cabeza = `<polygon class="d-cabeza d-l-${fl.linea || 'gris'}" points="${fg(x2)},${fg(y2)} ${fg(bx - uy * 11)},${fg(by + ux * 11)} `
            + `${fg(bx + uy * 11)},${fg(by - ux * 11)}"/>`;
          puntos = puntos.slice(0, -1).concat([[bx, by]]);
        }
        punta = '';
      }
      const de = fl.de !== 'inicio' ? ` data-de="${fl.de}" data-a="${fl.a}"` : '';
      const recto = 'M' + puntos.map(([x, y]) => `${fg(x)},${fg(y)}`).join(' L');
      const da = puntos.length > 2 ? ` data-da="${recto}"` : '';
      this.flechas.push(`<path class="${clases.join(' ')}"${de} d="${codo(puntos)}"${da} fill="none"${punta}/>` + cabeza);
      for (const s of pares(puntos)) this.segs.push(s);
      this.caminos.push([fl, puntos]);
      if (etiqueta && fl.etiqueta) this.pendientes.push([fl, puntos]);
    }

    etiqueta(fl, puntos) {
      const t = fl.etiqueta;
      const claude = fl.clases.has('cursiva');
      const w = this.anchoEtq(fl), h = this.fe + 8;
      // junto a su flecha y, si puede ser, sin tapar el borde de una zona (decisión 591)
      // (si no hay otro sitio, más cerca de un borde: los de las flechas ya son obstáculos)
      let todos = sitiosEtiqueta(puntos, w, h);
      // la de una salida larga de una decisión, lo más cerca de la decisión: en medio de una vuelta no se sabe de quién es (446)
      const origen = this.m.nodos[fl.de];
      if (origen && origen.clases.has('dec') && largoCamino(puntos) > 240) todos = sortedKey(todos, c => Math.floor(aLoLargo(puntos, c) / 40));
      const holgados = todos.filter(c => this.libre(c));
      const junto = holgados.length ? holgados : todos.filter(c => this.libre(c, 2)), sitio_ = junto.find(c => !this.tapaBorde(c)) || junto[0];
      if (sitio_) { this.tapados = (this.tapados || 0) + (this.tapaBorde(sitio_) ? 1 : 0); this.ponEtiqueta(fl, t, sitio_, claude); return; }
      const cerca = [];
      for (const [a, b] of pares(puntos)) {
        const n = Math.max(1, Math.floor((Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1])) / 8));
        for (let i = 0; i <= n; i++) {
          const px = a[0] + (b[0] - a[0]) * i / n, py = a[1] + (b[1] - a[1]) * i / n;
          for (let d = 12; d < 80; d += 4) {
            cerca.push([d, new R(px + d, py - h / 2, w, h)], [d, new R(px - d - w, py - h / 2, w, h)],
              [d, new R(px - w / 2, py + d, w, h)], [d, new R(px - w / 2, py - d - h, w, h)]);
          }
        }
      }
      const sitio = sortedKey(cerca, x => x[0]).find(x => this.libre(x[1]));
      if (sitio) {
        if (sitio[0] > 16) this.lejos = true;      // (570) no cabe junto a su flecha: la colocación puede probar con más aire
        this.ponEtiqueta(fl, t, sitio[1], claude);
        return;
      }
      throw new Error_(`fallo de la skill: no hay sitio para la etiqueta «${t}» (${fl.de} > ${fl.a}) en la `
        + `${this.o === 'v' ? 'vertical' : 'horizontal'}`);
    }

    // ¿c queda sobre el borde de arriba de una zona? El suyo se pinta bajo la pestaña (los otros tres ya son obstáculos).
    tapaBorde(c) {
      return this.zonas_rc.some(z => c.x < z.r && c.r > z.x && c.y - 2 < z.y + 22 && c.b + 2 > z.y + 22);
    }

    anchoEtq(fl) {
      if (!fl.etiqueta) return 0;
      const claude = fl.clases.has('cursiva');
      return anchoTexto(fl.etiqueta, claude ? this.fc : this.fe, claude ? K_SANS : K_MONO) + 8;
    }

    libre(c, aire = 5.5) {
      if (c.x < 4 || c.r > this.W - 4 || c.y < 4 || c.b > this.H - 4) return false;
      for (const o of this.obst) if (c.corta(o.mas(4))) return false;
      for (const [a, b] of this.segs) if (c.corta(segRect(a, b, aire))) return false;
      return true;
    }

    ponEtiqueta(fl, t, c, claude) {
      this.obst.push(c.mas(6));
      this.rotulos.push([fl, c]);
      const color = fl.color || '';
      const cl = (claude ? 'd-cl' : 'd-etiqueta') + (color ? ` d-b-${color}` : '');
      const de = fl.de !== 'inicio' ? ` data-de="${fl.de}" data-a="${fl.a}"` : '';
      const fs = claude ? this.fc : this.fe;
      this.etiquetas.push(`<g class="d-et"${de}><rect class="d-mascara" x="${fg(c.x)}" y="${fg(c.y)}" width="${fg(c.w)}" height="${fg(c.h)}" rx="2"/>`
        + `<text class="${cl}" x="${fg(c.x + 4)}" y="${f1(c.cy + fs * .36)}" font-size="${pf(fs)}">${esc(t)}</text></g>`);
    }

    notas(y, x = null, w = null) {
      if (x === null || !this.m.notas.length) return y - 16;
      const [grupos, altos] = notasSvg(this.m, this.o, w, x, y);
      for (const [t] of TAM_NOTA) this.fondo.push(`<g class="d-notas-g" data-tam="${t}">${grupos[t]}</g>`);
      this.obst.push(new R(x, y, w, altos.amplio));
      this.notas_dentro = true;
      return y + altos.amplio + 8;
    }

    carril(x, y, w, nombre) {
      if (this.m.opciones.carriles) {
        this.fondo.push(`<g class="d-carril-g"><text class="d-carril d-etiqueta" x="${fg(x)}" y="${fg(y)}" font-size="${pf(this.fe)}">${esc(nombre)}</text>`
          + `<line class="d-regla" x1="${fg(x)}" y1="${fg(y + 6)}" x2="${fg(x + w)}" y2="${fg(y + 6)}"/></g>`);
        this.obst.push(new R(x, y - this.fe, w, this.fe + 8));
      }
    }

    zona(rc, nombre, derecha = false, x = null) {
      const fz = this.fz;
      const w = anchoTexto(nombre, fz, K_MONO) + 8;
      if (x === null) x = derecha ? rc.r - 8 - w : rc.x + 8;
      const k = this.tapas.length;
      const zid = this.zid(nombre);
      this.poner('zona', zid, rc, nombre);
      this.marcos.set(zid, rc);
      this.zonas_rc.push(rc);
      this.capa_zonas.set(zid, `<rect class="d-zona" x="${fg(rc.x)}" y="${fg(rc.y)}" width="${fg(rc.w)}" height="${fg(rc.h)}" rx="8"/>`);
      this.fondo.push('');
      this.nombres_zona.push([this.fondo.length - 1, rc, nombre, x, w, k, zid]);
      this.tapas.push(this.tapa(k, rc, nombre));
      for (const s of bordes(rc, 0)) this.segs.push(s);
    }

    tapa(k, rc, nombre) {
      return `<g class="d-tapa" data-zona="${k}"><rect x="${fg(rc.x)}" y="${fg(rc.y)}" width="${fg(rc.w)}" height="${fg(rc.h)}" rx="8"/>`
        + `<text class="d-tapa-n" x="${fg(rc.cx)}" y="${f1(rc.cy + this.fn * .36)}" font-size="${pf(this.fn)}" text-anchor="middle">${esc(nombre)}</text></g>`;
    }

    carpetaDentro(r, nombre, T, alt = null) {
      this.poner('zona', this.zid(nombre), r, nombre);
      this.marcos.set(this.zid(nombre), r);
      this.fondo.push('');
      this.dentro_pend.push([this.fondo.length - 1, r, nombre, T]);
      this.dentro_alt.set(this.fondo.length - 1, [alt, this.segs.length]);
      this.zonas_rc.push(r);
      const wt = anchoTexto(nombre, this.fsz, K_MONO) + len(nombre) * this.fsz * .06 + 22;
      this.tab_fin = r.x + wt + 10;
      for (const s of bordes(r, T)) this.segs.push(s);
    }

    svg(clase, aria) {
      if (this.nombres_zona.length || this.dentro_pend.length) this.nombres();
      const p = this.pref;
      const defs = `<defs><marker id="${p}-m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8.4" markerHeight="8.4" markerUnits="userSpaceOnUse" orient="auto-start-reverse">`
        + `<path d="M0,1 L10,5 L0,9 z" class="d-punta d-pl"/><path d="M0,0.5 L10,5 L0,9.5 L0,7.6 L6.2,5 L0,2.4 z" class="d-punta d-pa"/></marker>`
        + `<marker id="${p}-m-on" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8.4" markerHeight="8.4" markerUnits="userSpaceOnUse" orient="auto-start-reverse">`
        + `<path d="M0,1 L10,5 L0,9 z" class="d-punta-on d-pl"/><path d="M0,0.5 L10,5 L0,9.5 L0,7.6 L6.2,5 L0,2.4 z" class="d-punta-on d-pa"/></marker></defs>`;
      let cuerpo = this.emitirZonas().concat(this.fondo, this.flechas, this.etiquetas, this.emitirNodos(), this.nodos, this.plegar, this.tapas).join('');
      let alto = this.H;
      if (this.tope < 0) {
        cuerpo = `<g transform="translate(0 ${fg(-this.tope)})">${cuerpo}</g>`;
        alto -= this.tope;
      }
      const W = this.decimalW ? pf(this.W) : this.W;
      const ancho = this.scroll ? `;width:${W}px` : '';
      return `<svg class="${clase}" viewBox="0 0 ${W} ${fg(alto)}" style="--d-fe:${pf(this.fe)}px${ancho}" role="img" aria-labelledby="${p}-t ${p}-d">`
        + `<title id="${p}-t">${esc(this.m.titulo || this.m.tipo)}</title><desc id="${p}-d">${esc(aria)}</desc>${defs}${cuerpo}</svg>`;
    }

    emitirZonas() {
      const madre = this.m.zona_madre || {}, orden = this.m.zona_ids_todas || [];
      const hondo = z => { let k = 0; while (Object.prototype.hasOwnProperty.call(madre, z)) { z = madre[z]; k += 1; } return k; };
      const zs = sortedKey([...this.capa_zonas.keys()], z => [hondo(z), orden.includes(z) ? orden.indexOf(z) : orden.length]);
      return zs.map(z => this.capa_zonas.get(z));
    }

    emitirNodos() {
      const ids = this.ordenNodos.concat([...this.nodos_de.keys()].filter(n => !(n in this.m.nodos)));
      return ids.filter(n => this.nodos_de.has(n)).map(n => this.nodos_de.get(n));
    }

    cabecera(c, nombre, puesta = false) {
      const w = anchoTexto(nombre, this.fsz, K_MONO) + 4;
      const y0 = c.y - 8 - this.fsz;
      if (!puesta) this.poner('zona', this.zid(nombre), new R(c.x, y0, w, this.fsz + 4), nombre);
      const zs = this.zonas_rc.filter(z => z.x <= c.cx && c.cx <= z.r && z.y <= c.cy && c.cy <= z.b);
      const zona = zs.length ? minKey(zs, z => z.w * z.h) : null;
      const vale = x0 => {
        const r = new R(x0, y0, w, this.fsz + 4);
        if (zona !== null && (x0 < zona.x + 4 || x0 + w > zona.r - 4)) return false;
        return ![...this.cajas.values()].concat(this.obst).some(o => r.corta(o));
      };
      let x = c.x + 2, ancla = '';
      if (w > c.w / 2 - 8) {
        if (vale(c.cx - 6 - w)) { x = c.cx - 6; ancla = ' text-anchor="end"'; }
        else if (vale(c.cx + 6)) x = c.cx + 6;
      }
      this.fondo.push(`<text class="d-carril d-etiqueta d-subzona" x="${fg(x)}" y="${fg(c.y - 8)}" font-size="${pf(this.fsz)}"${ancla}>${esc(nombre)}</text>`);
      this.obst.push(new R(ancla ? x - w : x - 2, y0, w, this.fsz + 4));
    }

    anchoPestana(nombre, fz) { return anchoTexto(nombre, fz, K_MONO) + len(nombre) * fz * .06 + 26; }

    nombres() {
      const tramos = [];
      for (const [, p] of this.caminos) for (const [a, b] of pares(p)) tramos.push(segRect(a, b, 3));
      for (const [i, r, nombre, T_] of this.dentro_pend) {
        let puesto = null;
        for (const fz of [this.fsz, this.fe]) {
          const wt = anchoTexto(nombre, fz, K_MONO) + len(nombre) * fz * .06 + 22;
          for (const x_ of rango(Math.trunc(r.x), Math.trunc(r.r - wt - 8) + 1, 4)) {
            const t0 = new R(x_, r.y, wt, T_ + 2);
            if (!tramos.some(t => t0.corta(t))) { puesto = [fz, wt, x_]; break; }
          }
          if (puesto) break;
        }
        const [alt, k] = this.dentro_alt.has(i) ? this.dentro_alt.get(i) : [null, 0];
        if (puesto === null && alt !== null) {
          this.segs.splice(k, 4);
          this.zonas_rc.splice(this.zonas_rc.indexOf(r), 1);
          this.cabecera(alt, nombre, true);
          continue;
        }
        if (puesto === null) throw new Error_(`no hay sitio para la pestaña de «${nombre}» sin que la cruce una flecha: un nombre más corto`);
        const [fz, wt, x] = puesto;
        const linea = this.color_zona.get(nombre) || '';
        const tinte = linea ? ` d-tinte-${linea}` : '';
        this.fondo[i] = `<path class="d-carpeta d-carpeta-zona d-carpeta-dentro${tinte}" d="${carpetaD(r.x, r.y, r.w, r.h, x, wt, T_)}"/>`
          + `<text class="d-carril d-etiqueta d-zona-n" x="${fg(x + 9)}" y="${f1(r.y + T_ / 2 + fz * .36)}" font-size="${pf(fz)}">${esc(nombre)}</text>`;
        this.obst.push(new R(x - 4, r.y - 2, wt + 8, T_ + 4));
      }
      this.dentro_pend = [];
      this.dentro_alt = new Map();
      const T = 22;
      const bloqueDe = zid => (this.bloque_zona.has(zid) ? ` data-bloque="${this.bloque_zona.get(zid)}"` : '');
      for (const [i, rc, nombre, x0, , k, zid] of this.nombres_zona) {
        let puesto = null;
        for (const fz of [this.fz, pyRound(this.fz * .85 * 2) / 2, this.fe]) {
          const wt = anchoTexto(nombre, fz, K_MONO) + len(nombre) * fz * .06 + 26;
          if (wt > rc.w - 16) continue;
          const pref = Math.min(Math.max(x0 - 10, rc.x), rc.r - 8 - wt);
          if (this.fijas.has(zid)) { puesto = [fz, wt, pref]; break; }
          for (const x_ of [pref].concat(rango(Math.trunc(rc.x), Math.trunc(rc.r - wt - 8) + 1, 4))) {
            const t0 = new R(x_, rc.y, wt, T + 2);
            if (!tramos.some(t => t0.corta(t))) { puesto = [fz, wt, x_]; break; }
          }
          if (puesto) break;
        }
        const w_fe = anchoTexto(nombre, this.fe, K_MONO);
        if (puesto === null && tramos.some(t => new R(rc.x + 8, rc.y + 3, w_fe + 4, T - 6).corta(t))) {
          const otras = [...this.cajas.values()].filter(c => !(rc.x <= c.cx && c.cx <= rc.r && rc.y <= c.cy && c.cy <= rc.b))
            .concat(this.zonas_rc.filter(z => z !== rc));
          const cruzan = tramos.filter(t => t.corta(new R(rc.x, rc.y, rc.w, T + 2)));
          for (const fz of [this.fz, pyRound(this.fz * .85 * 2) / 2, this.fe]) {
            const wt = anchoTexto(nombre, fz, K_MONO) + len(nombre) * fz * .06 + 26;
            const ops = cruzan.length ? [maxL(cruzan.map(t => t.r)) + 2, minL(cruzan.map(t => t.x)) - wt - 2] : [];
            for (const x_ of ops) {
              const x1 = Math.min(rc.x, x_), x2 = Math.max(rc.r, x_ + wt + 8);
              const ext = new R(x1, rc.y, x2 - x1, rc.h);
              const viejo = new R(rc.x, rc.y, rc.w, rc.h);
              if (x1 < 4 || x2 > this.W - 4 || otras.some(o => ext.corta(o) && !viejo.corta(o))
                || tramos.some(t => new R(x_, rc.y, wt, T + 2).corta(t))) continue;
              const viejos = bordes(rc, 0);
              rc.x = x1; rc.w = x2 - x1;
              const nuevos = bordes(rc, 0);
              this.segs = this.segs.map(sg => { const j = viejos.findIndex(v => mismoTramo(v, sg)); return j >= 0 ? nuevos[j] : sg; });
              this.capa_zonas.set(zid, `<rect class="d-zona" x="${fg(rc.x)}" y="${fg(rc.y)}" width="${fg(rc.w)}" height="${fg(rc.h)}" rx="8"/>`);
              this.tapas[k] = this.tapa(k, rc, nombre);
              puesto = [fz, wt, x_];
              break;
            }
            if (puesto) break;
          }
        }
        const [fz, wt, x] = puesto || [this.fe, anchoTexto(nombre, this.fe, K_MONO) + 26, rc.x];
        if (puesto === null && tramos.some(t => new R(x, rc.y, wt, T + 2).corta(t))) (this.pestanasCruzadas = this.pestanasCruzadas || []).push(nombre);     // (570)
        this.obst.push(new R(x - 6, rc.y - 4, wt + 12, T + 8));
        const linea = this.color_zona.get(nombre) || '';
        const tinte = linea ? ` d-tinte-${linea}` : '';
        const dentro = this.subzonas.has(nombre) ? ' d-carpeta-dentro' : '';
        this.fondo[i] = `<path class="d-carpeta d-carpeta-zona${dentro}${tinte}" d="${carpetaD(rc.x, rc.y, rc.w, rc.h, x, wt, T)}"/>`
          + `<g class="d-zona-g" data-zona="${k}"${bloqueDe(zid)} data-nombre="${esc(nombre)}" tabindex="0" role="button" aria-expanded="true" `
          + `aria-label="Plegar la zona ${esc(nombre)}"><rect class="d-zona-t" x="${fg(x)}" y="${fg(rc.y)}" width="${fg(wt)}" height="${fg(this.toque)}" rx="4"/>`
          + `<text class="d-carril d-etiqueta d-zona-n" x="${fg(x + 10)}" y="${f1(rc.y + T / 2 + fz * .36)}" font-size="${pf(fz)}">${esc(nombre)}</text></g>`;
      }
      this.nombres_zona = [];
    }

    acabar() {
      this.nombres();
      for (const [fl, puntos] of sortedKey(this.pendientes, x => largoCamino(x[1]))) this.etiqueta(fl, puntos);
    }
  }

  // ───────────────────────── maquetaciones: arquitectura y piezas ─────────────────────────
  // Una caja suelta (sin zona) va al lado de la caja con la que se une, a su altura y fuera del marco de su carpeta (tarea
  // 491). Aquí, las colocaciones que se prueban: cada una, m._junto, dice de cada suelta su ancla (la caja con la que se une,
  // antes la de más flechas; con varias, cada una es una colocación; si solo se une con otra suelta, esa) y, en la horizontal,
  // su lado. La que no se une con nada se queda donde iba, y en la vertical también la que abre el diagrama, encima de todo.
  const MAX_JUNTOS = 24;
  function juntos(m, o) {
    const zona = zonaDeCada(m), sueltas = m.orden.filter(n => !zona.has(n));
    if (!zona.size || !sueltas.length) return [];
    const primera = minL([...zona.keys()].map(n => m.orden.indexOf(n))), abre = n => m.orden.indexOf(n) < primera;
    const real = x => (m.corchetes && Object.prototype.hasOwnProperty.call(m.corchetes, x) ? m.corchetes[x][1][Math.floor(m.corchetes[x][1].length / 2)] : x);
    const uniones = new Map(sueltas.map(n => [n, new Map()]));
    for (const f of m.flechas) {
      const a = f.de, b = real(f.a);
      if (a === b || !(a in m.nodos) || !(b in m.nodos)) continue;
      for (const [x, y] of [[a, b], [b, a]]) if (uniones.has(x)) uniones.get(x).set(y, (uniones.get(x).get(y) || 0) + 1);
    }
    const opciones = new Map();              // suelta → [ancla, lado]…, de mejor a peor
    const lados = n => (o === 'v' ? ['d'] : abre(n) ? ['i', 'd'] : ['d', 'i']);
    const mover = sueltas.filter(n => !(o === 'v' && abre(n)));
    for (const n of mover) {
      const anclas = sortedKey([...uniones.get(n)].filter(([x]) => zona.has(x)), ([x, k]) => [-k, m.orden.indexOf(x)]).map(([x]) => x);
      if (anclas.length) opciones.set(n, anclas.flatMap(a => lados(n).map(l => [a, l])));
    }
    for (let hay = true; hay;) {             // la que solo se une con otra suelta, con ella
      hay = false;
      for (const n of mover) {
        const otra = opciones.has(n) ? null : [...uniones.get(n).keys()].find(x => opciones.has(x));
        if (otra) { opciones.set(n, [[otra, null]]); hay = true; }
      }
    }
    if (!opciones.size) return [];
    const ids = [...opciones.keys()], total = ids.reduce((t, n) => t * opciones.get(n).length, 1);
    const listas = ids.map(n => (total <= MAX_JUNTOS ? opciones.get(n) : opciones.get(n).slice(0, 1)));
    return producto(listas).map(ops => new Map(ids.map((n, i) => [n, ops[i]])));
  }

  // Las columnas de sueltas de una colocación: [{ zona, lado, ids }], con la zona de su ancla y, en ids, cada ancla antes que lo suyo.
  function columnasJuntas(m) {
    const zona = zonaDeCada(m), raiz = n => { const [a, l] = m._junto.get(n); return m._junto.has(a) ? raiz(a) : [a, l]; };
    const cols = new Map(), hondo = n => (m._junto.has(n) ? 1 + hondo(m._junto.get(n)[0]) : 0);
    for (const n of sortedKey([...m._junto.keys()], x => [hondo(x), m.orden.indexOf(x)])) {
      const [a, lado] = raiz(n), z = zona.get(a), k = `${z}|${lado}`;
      if (!cols.has(k)) cols.set(k, { zona: m.zonas[z][0], lado, ids: [] });
      cols.get(k).ids.push(n);
    }
    return [...cols.values()];
  }

  // A qué altura va cada suelta de una columna: la de su ancla o, si está cogida, la libre más cerca (antes, debajo).
  function alturasJuntas(m, ids, filas, yDe) {
    const libres = filas.slice(), out = new Map();
    for (const n of ids) {
      const a = m._junto.get(n)[0], y = out.has(a) ? out.get(a) : yDe(a);
      const mejor = minKey(libres, v => [Math.abs(v - y), -v]);
      out.set(n, mejor);
      libres.splice(libres.indexOf(mejor), 1);
    }
    return out;
  }
  // Lo que pide la etiqueta más larga de las flechas entre unas cajas y otras.
  const etqEntre = (m, L, as, bs) => maxL(m.flechas.filter(f => (as.includes(f.de) && bs.includes(f.a)) || (as.includes(f.a) && bs.includes(f.de))).map(f => L.anchoEtq(f)).concat([0]));

  function gruposZonas(m) {
    const zonaDe = new Map();
    m.zonas.forEach(([, ids], z) => ids.forEach(n => zonaDe.set(n, z)));
    let grupos = m.zonas.map(([nombre, ids], z) => [nombre, ids.filter(n => zonaDe.get(n) === z)]);
    const sueltos = m.orden.filter(n => !zonaDe.has(n) && !(m._junto && m._junto.has(n)));
    if (sueltos.length) {
      const idx = [...zonaDe.keys()].map(n => m.orden.indexOf(n));
      const delante = m.orden.indexOf(sueltos[0]) < (idx.length ? minL(idx) : 0);
      grupos = delante ? [['', sueltos]].concat(grupos) : grupos.concat([['', sueltos]]);
    }
    return grupos.filter(g => g[1].length);
  }

  // Las rutas posibles de ca a cb en la vertical, de mejor a peor, y lo que cuesta cada una. con (570): { lados: las x de los
  // carriles de fuera de los contenedores, si la flecha va de uno a otro; reservas: los nombres de zona con su sitio guardado;
  // pena: lo que se suma a una ruta por lo que tiene de malo }. definitivo: la última vez, con más puntos de salida y llegada.
  function rutasV(ca, cb, W, calles, margen, con = {}, definitivo = false) {
    const cands = [], porFuera = [];       // porFuera: el último recurso, por un carril a la derecha de las cajas
    const sx = [Math.max(ca.x, cb.x), Math.min(ca.r, cb.r)];
    const sy = [Math.max(ca.y, cb.y), Math.min(ca.b, cb.b)];
    const mas = (xs, c) => (definitivo ? [...new Set(xs.concat([c - ANCLA - 2, c + ANCLA + 2]))] : xs);
    if (sx[1] - sx[0] >= 24) {
      for (const x of mas([(sx[0] + sx[1]) / 2, sx[0] + 16, sx[1] - 16], (sx[0] + sx[1]) / 2)) if (sx[0] + 8 <= x && x <= sx[1] - 8) cands.push(cb.y > ca.b ? [[x, ca.b], [x, cb.y - 2]] : [[x, ca.y], [x, cb.b + 2]]);
    }
    if (sy[1] - sy[0] >= 24) {
      for (const yy of mas([(sy[0] + sy[1]) / 2, sy[0] + 14, sy[1] - 14], (sy[0] + sy[1]) / 2)) if (sy[0] + 8 <= yy && yy <= sy[1] - 8) cands.push(cb.x > ca.r ? [[ca.r, yy], [cb.x - 2, yy]] : [[ca.x, yy], [cb.r + 2, yy]]);
    }
    const baja = cb.cy > ca.cy;
    const [sale, entra] = baja ? [ca.b, cb.y - 2] : [ca.y, cb.b + 2];
    const xsA = mas([ca.cx, ca.x + 24, ca.r - 24], ca.cx);
    const xsB = mas([cb.cx, cb.x + 24, cb.r - 24], cb.cx);
    const ysDe = c => (definitivo ? [c.cy, c.cy - ANCLA, c.cy + ANCLA] : [c.cy]);
    if (Math.abs(cb.cy - ca.cy) > 8) {
      const yms = baja ? [cb.y - 2 - PUNTA, cb.y - 2 - PUNTA - 10, ca.b + SALIDA, ca.b + SALIDA + 10] : [cb.b + 2 + PUNTA, cb.b + 12 + PUNTA, ca.y - SALIDA, ca.y - SALIDA - 10];
      for (const ym of yms.concat([20, 12, 28].flatMap(d => (baja ? [ca.b + d, cb.y - d] : [ca.y - d, cb.b + d])))) {
        if (baja ? ym < ca.b + 8 || ym > cb.y - 10 : ym > ca.y - 8 || ym < cb.b + 10) continue;
        for (const xa of xsA) for (const xb of xsB) if (Math.abs(xa - xb) > 2) cands.push([[xa, sale], [xa, ym], [xb, ym], [xb, entra]]);
      }
      const derecha = cb.cx > ca.cx;
      const ladoA = derecha ? ca.r : ca.x;
      for (const ya of ysDe(ca)) for (const xb of xsB) if ((xb > ladoA) === derecha) cands.push([[ladoA, ya], [xb, ya], [xb, entra]]);
      const ladoB = derecha ? cb.x - 2 : cb.r + 2;
      for (const yb of ysDe(cb)) for (const xa of xsA) if ((xa < ladoB) === derecha) cands.push([[xa, sale], [xa, yb], [ladoB, yb]]);
      const [y1, y2] = baja ? [ca.b + 20, cb.y - 2 - PUNTA] : [ca.y - 20, cb.b + 2 + PUNTA];
      for (const dx of [0, -10, 10, -6, 6]) {
        for (const xs of calles) {
          const medio = calles.medio.has(xs) ? calles.medio.get(xs) : 99;
          if (Math.abs(dx) > medio - 6 || (Math.abs(dx) === 6 && medio - 10 >= 6)) continue;
          for (const y2_ of [y2, baja ? cb.y - 20 : cb.b + 20]) for (const xa of xsA) for (const xb of xsB) cands.push([[xa, sale], [xa, y1], [xs + dx, y1], [xs + dx, y2_], [xb, y2_], [xb, entra]]);
        }
      }
      // al lado del nombre de una zona, que guarda su sitio, y por debajo de él hasta la caja
      for (const n of con.reservas || []) for (const xc of [n.x - 12, n.r + 12, n.x - 24, n.r + 24]) {
        for (const y2_ of [y2, y2 - 8]) for (const xa of xsA) for (const xb of xsB) cands.push([[xa, sale], [xa, y1], [xc, y1], [xc, y2_], [xb, y2_], [xb, entra]]);
      }
      // por fuera de los contenedores: de lado o, si de lado hay otra caja, por el hueco entre filas
      for (const [lado, xs] of Object.entries(con.lados || {})) for (const x of xs) {
        const [pa, pb] = lado === 'i' ? [ca.x, cb.x - 2] : [ca.r, cb.r + 2];
        for (const ya of [ca.cy, ca.cy - ANCLA, ca.cy + ANCLA]) for (const yb of [cb.cy, cb.cy - ANCLA, cb.cy + ANCLA]) cands.push([[pa, ya], [x, ya], [x, yb], [pb, yb]]);
        for (const yb of [cb.cy, cb.cy - ANCLA, cb.cy + ANCLA]) for (const xa of xsA) cands.push([[xa, sale], [xa, y1], [x, y1], [x, yb], [pb, yb]]);
        for (const ya of [ca.cy, ca.cy - ANCLA, ca.cy + ANCLA]) for (const xb of xsB) cands.push([[pa, ya], [x, ya], [x, y2], [xb, y2], [xb, entra]]);
        if (definitivo) for (const xa of xsA) for (const xb of xsB) cands.push([[xa, sale], [xa, y1], [x, y1], [x, y2], [xb, y2], [xb, entra]]);
      }
      for (let j = 0; definitivo && j < 8; j++) {       // los carriles, desde el borde de la derecha hacia las cajas
        const xm = W - 16 - 12 * j;
        if (xm < margen + 16) break;
        for (const d of [0, -8, 8]) for (const e of [0, -8, 8]) {       // (cada una, por su altura en el hueco entre filas)
          const [u1, u2] = baja ? [y1 + d, cb.y - 20 + e] : [y1 - d, cb.b + 20 - e];
          for (const xa of xsA) for (const xb of xsB) porFuera.push([[xa, sale], [xa, u1], [xm, u1], [xm, u2], [xb, u2], [xb, entra]]);
        }
      }
    }
    for (const d of [2 + PUNTA, 16]) for (let j = 0; j < 8; j++) {
      const xm = margen + d + CARRIL * j;
      if (xm > W - 14) break;
      for (const ya of [ca.cy, ca.cy - 12, ca.cy + 12]) {
        for (const yb of [cb.cy, cb.cy - 12, cb.cy + 12]) if (xm > Math.max(ca.r, cb.r) + 8) cands.push([[ca.r, ya], [xm, ya], [xm, yb], [cb.r + 2, yb]]);
      }
    }
    const costes = new Map();
    const largo = p => {
      if (!costes.has(p)) costes.set(p, largoCamino(p) + 48 * (p.length - 2) + gira(p) + (con.pena ? con.pena(p) : 0));
      return costes.get(p);
    };
    return [sortedKey(cands, largo), largo, porFuera];       // porFuera, en su orden: del carril más a la derecha al más cerca de las cajas
  }

  // Lo que pesa girar cerca de la punta o de la caja de la que sale (570).
  const largoT = (a, b) => Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]);
  const cortaPunta = p => p.length > 2 && largoT(p[p.length - 2], p[p.length - 1]) < PUNTA - .5;
  const cortaSalida = p => p.length > 2 && largoT(p[0], p[1]) < SALIDA - .5;
  const gira = p => (cortaPunta(p) ? 260 + 4 * (PUNTA - largoT(p[p.length - 2], p[p.length - 1])) : 0) + (cortaSalida(p) ? 160 : 0);
  // Los dos puntos de una flecha en sus cajas: [caja|lado, a qué altura o en qué x].
  const anclasDe = (f, p) => [[f.de, p[0], p[1]], [f.a, p[p.length - 1], p[p.length - 2]]].map(([n, a, b]) => {
    const v = Math.abs(a[0] - b[0]) < 1;
    return [`${n}|${v ? (b[1] < a[1] ? 'a' : 'b') : b[0] < a[0] ? 'i' : 'd'}`, v ? a[0] : a[1]];
  });
  // Varias flechas de una caja, o a una caja, con la misma etiqueta y la misma línea: un flujo que se reparte o se junta.
  const mismoFlujo = (f, g) => (f.de === g.de) !== (f.a === g.a) && (f.etiqueta || '') === (g.etiqueta || '') && (f.linea || '') === (g.linea || '')
    && ['discontinua', 'previsto', 'vuelta', 'principal', 'flujo'].every(c => f.clases.has(c) === g.clases.has(c));
  const juntas = (f, p, hechas) => {       // cuántas de sus anclas quedan a menos de ANCLA de la de otra que no es su mismo flujo
    let n = 0;
    anclasDe(f, p).forEach(([k, v]) => { for (const [g, k2, v2] of hechas) if (k === k2 && Math.abs(v - v2) < ANCLA - .5 && !mismoFlujo(f, g)) n++; });
    return n;
  };

  // segRect(a, b, m) como [x, y, r, b], con las mismas operaciones (el mismo resultado, bit a bit), sin crear un R:
  // rutaLibre es lo que más se repite al colocar (cada candidata de cada flecha de cada colocación probada).
  function caja4(a, b, m) {
    const x = Math.min(a[0], b[0]) - m, y = Math.min(a[1], b[1]) - m;
    return [x, y, x + (Math.abs(b[0] - a[0]) + 2 * m), y + (Math.abs(b[1] - a[1]) + 2 * m)];
  }
  const corta4 = (A, B) => Math.min(A[2], B[2]) > Math.max(A[0], B[0]) && Math.min(A[3], B[3]) > Math.max(A[1], B[1]);
  // la de un tramo ya puesto (con .5), guardada en el propio tramo
  const cajaUsado = s => s._c || (s._c = caja4(s[0], s[1], .5));

  // otros: las cajas que no son las suyas, como [x, y, r, b] (otrasCajas)
  const otrasCajas = (cajas, propias) => { const o = []; for (const [n, c] of cajas) if (!propias.includes(n)) o.push([c.x, c.y, c.r, c.b]); return o; };
  function rutaLibre(p, otros, usados, cruzar = false) {
    for (let i = 0; i + 1 < p.length; i++) {
      const a = p[i], b = p[i + 1];
      const x = Math.min(a[0], b[0]) - 4, y = Math.min(a[1], b[1]) - 4;
      const r = x + (Math.abs(b[0] - a[0]) + 8), d = y + (Math.abs(b[1] - a[1]) + 8);
      for (const o of otros) if (o[0] < r && o[2] > x && o[1] < d && o[3] > y) return false;
    }
    for (let i = 0; i + 1 < p.length; i++) {
      const a = p[i], b = p[i + 1];
      const s6 = caja4(a, b, 6);
      for (const u of usados) {
        if (!corta4(s6, cajaUsado(u))) continue;
        const [c, d] = u;
        if (cruzar && (a[0] === b[0]) !== (c[0] === d[0]) && !corta4(s6, caja4(c, c, .5)) && !corta4(s6, caja4(d, d, .5))) continue;
        return false;
      }
    }
    return true;
  }

  function callesDe(cajas) {
    const v = [...cajas.values()];
    const huecos = [];
    for (const c of v) for (const d of v) {
      if (c.y === d.y && d.x > c.r && !v.some(e => e.y === c.y && c.r < e.x && e.x < d.x)) huecos.push([(c.r + d.x) / 2, (d.x - c.r) / 2]);
    }
    const out = [...new Set(huecos.map(h => h[0]))].sort((a, b) => a - b);
    out.medio = new Map(out.map(x => [x, minL(huecos.filter(h => h[0] === x).map(h => h[1]))]));
    return out;
  }

  function enrutarV(flechas, cajas, W, etq, usados0 = [], bordesZ = [], fuera = () => false, con = null, definitivo = false, tope = null) {
    const usados = usados0.slice(), caminos = [];
    const hechas = [];                 // los puntos ya puestos en las cajas: [flecha, caja|lado, dónde]
    const reservas = con ? con.reservas : [], reservadas = reservas.map(n => [n.x, n.y, n.r, n.b]);
    const cruzan = [];
    let coste = 0, forzadas = 0;       // (570) forzadas: las que no tienen ruta sin cruzar una caja
    const calles = callesDe(cajas), clCalles = tope ? [...calles.medio].join() : '';
    const cajasL = [...cajas.values()];
    const sitio = (f, p, segs) => {
      const [w, h] = etq(f);
      return sitiosEtiqueta(p, w, h).some(c => c.x >= 4 && c.r <= W - 4 && !cajasL.some(o => c.corta(o.mas(4)))
        && !segs.some(([a, b]) => c.corta(segRect(a, b, 5.5))));
    };
    const cabe = (f, p) => {
      const segs = usados.concat(pares(p));
      const cs = caminos.concat([p]);
      for (let i = 0; i < Math.min(flechas.length, cs.length); i++) if (flechas[i].etiqueta && !sitio(flechas[i], cs[i], segs)) return false;
      return true;
    };
    for (const f of flechas) {
      const ca = cajas.get(f.de), cb = cajas.get(f.a);
      const y0 = Math.min(ca.y, cb.y), y1 = Math.max(ca.b, cb.b);
      const derecha = maxL(cajasL.filter(c => c.b >= y0 && c.y <= y1).map(c => c.r).concat(bordesZ.filter(z => z.b >= y0 && z.y <= y1).map(z => z.r)));
      const pena = definitivo ? p => (con ? con.pena(f, p) : 0) + (hechas.length ? 220 * juntas(f, p, hechas) : 0) : null;
      const rutas = () => rutasV(ca, cb, W, calles, derecha, { lados: con ? con.lados(f) : null, reservas, pena }, definitivo);
      let hecha = null;
      if (tope) {                      // al buscar el orden, las mismas dos cajas en los mismos sitios se repiten mucho: se guardan
        const clave = [ca.x, ca.y, ca.w, ca.h, cb.x, cb.y, cb.w, cb.h, derecha, clCalles].join();
        hecha = tope.guardadas.get(clave);
        if (!hecha) tope.guardadas.set(clave, hecha = rutas());
      } else hecha = rutas();
      let [cands, largo, porFuera] = hecha;
      if (fuera(f)) cands = cands.filter(p => p.length === 4 && p[1][0] >= derecha);
      const otros = otrasCajas(cajas, [f.de, f.a]).concat(reservadas);
      // (como en Python, la primera libre en la que cabe su etiqueta o, sin ninguna, la primera libre; se miran en
      // orden y solo hasta encontrarla: el resultado es el mismo y no hace falta comprobarlas todas)
      let primera = null, pts = null;
      for (const p of cands) {
        if (!rutaLibre(p, otros, usados)) continue;
        if (primera === null) primera = p;
        if (!etq || cabe(f, p)) { pts = p; break; }
      }
      let k = pts ? largo(pts) : 0;
      if (pts === null && primera !== null) { pts = primera; k = largo(primera) + 150; }
      if (pts === null) {
        pts = cands.find(p => rutaLibre(p, otros, usados, true)) || null;
        k = pts ? largo(pts) + 300 : 0;
      }
      if (pts === null && definitivo && !fuera(f)) {          // (570) sin ninguna, por un carril a la derecha de las cajas, entre filas
        pts = porFuera.find(p => rutaLibre(p, otros, usados)) || porFuera.find(p => rutaLibre(p, otros, usados, true)) || null;
        k = pts ? largo(pts) + 300 : 0;
      }
      if (pts === null) { pts = cands.length ? cands[cands.length - 1] : [[ca.cx, ca.b], [cb.cx, cb.y - 2]]; k = 2000; forzadas++; cruzan.push(f); }
      for (const s of pares(pts)) usados.push(s);
      if (definitivo) for (const [c, v] of anclasDe(f, pts)) hechas.push([f, c, v]);
      caminos.push(pts);
      coste += k;
      if (tope && coste + tope.mas > tope.max) return [caminos, Infinity, forzadas];      // ya es peor que las que hay
    }
    return [caminos, coste, forzadas, cruzan];
  }

  function trozos(m, ids) {
    const subz = sortedKey(m.subzonas || [], z => -z[1].length);
    const out = [];
    let i = 0;
    const igual = (a, b) => a.length === b.length && a.every((x, j) => x === b[j]);
    while (i < ids.length) {
      const sz = subz.find(([, s]) => s.length && igual(ids.slice(i, i + s.length), s) && s.length < ids.length);
      if (sz) { out.push([sz[0], sz[1]]); i += sz[1].length; continue; }
      if (out.length && !out[out.length - 1][0]) out[out.length - 1][1].push(ids[i]);
      else out.push(['', [ids[i]]]);
      i += 1;
    }
    return out;
  }

  function aCarpeta(m, L, flechas, marcos = []) {
    const rcs = new Map();
    for (const [, r, nombre, T] of L.dentro_pend) rcs.set(nombre, new R(r.x, r.y + T, r.w, r.h - T));
    const extra = new Map();
    for (const [nombre, r] of marcos) if (!rcs.has(nombre)) extra.set(nombre, r);
    for (const [k, v] of extra) rcs.set(k, v);
    const corchetes = m.corchetes || {};
    return flechas.map(f => {
      if (Object.prototype.hasOwnProperty.call(corchetes, f.a)) {
        const [nombre, ids] = corchetes[f.a];
        const medio = ids[Math.floor(ids.length / 2)];
        return rcs.has(nombre) ? Object.assign({}, f, { a: medio, zona: f.a, zona_rc: rcs.get(nombre) }) : Object.assign({}, f, { a: medio });
      }
      return f;
    });
  }

  function recortar(pts, r) {
    const fuera = p => !(r.x < p[0] && p[0] < r.r && r.y < p[1] && p[1] < r.b);
    for (let i = 0; i + 1 < pts.length; i++) {
      const a = pts[i], b = pts[i + 1];
      if (!fuera(a)) continue;
      if (a[0] === b[0] && r.x < a[0] && a[0] < r.r) {
        for (const yb of [r.y, r.b]) {
          if (Math.min(a[1], b[1]) <= yb && yb <= Math.max(a[1], b[1]) && a[1] !== yb) return pts.slice(0, i + 1).concat([[a[0], b[1] > a[1] ? yb - 2 : yb + 2]]);
        }
      }
      if (a[1] === b[1] && r.y < a[1] && a[1] < r.b) {
        for (const xb of [r.x, r.r]) {
          if (Math.min(a[0], b[0]) <= xb && xb <= Math.max(a[0], b[0]) && a[0] !== xb) return pts.slice(0, i + 1).concat([[b[0] > a[0] ? xb - 2 : xb + 2, a[1]]]);
        }
      }
    }
    return pts;
  }

  function rejillaV(m, L) {
    L.pendientes = [];
    L.partir_nombres = true;
    let flechas = m.flechas.filter(f => f.de !== 'inicio');
    const etq = f => [L.anchoEtq(f), L.fe + 8];
    const zonas = m.zonas.length > 0;
    // (570) a cada lado de los contenedores, sitio para los carriles de lo que sale por ahí hacia otro
    const carriles = m._carriles || { i: 0, d: 0 }, margenDe = n => (n ? FUERA + CARRIL * (n - 1) + 6 : 8);
    const bx = zonas ? margenDe(carriles.i) : 0, br = zonas ? L.W - margenDe(carriles.d) : L.W;
    const xi = bx + 16, calleD = m._calle_dcha || 0, reserva = m._reserva || {};      // calleD: a la derecha, un carril junto a las cajas, si una flecha no tiene otro
    const ancho_ = br - bx - 32;
    // (491) la columna de sueltas junto a una zona: lo que miden, el sitio de sus etiquetas y, a su izquierda, la zona más estrecha
    const juntas_ = new Map((m._junto ? columnasJuntas(m) : []).map(c => {
      const ids = m.zonas.find(z => z[0] === c.zona)[1], margen = 16 + (L.croqueta ? 12 : 0), tope = Math.min(150, maxL(c.ids.map(n => L.medidaNodo(n, 100))));
      const lineasDe = w => {
        try {
          return [maxL(c.ids.map(n => (L.medidaNodo(n, 0, false) <= w ? 1 : L.partir(m.nodos[n].nombre, w - margen, L.fn, K_NEGRITA).length))), maxL(c.ids.map(n => L.lineasSub(n, w)))];
        } catch (e) { if (!(e instanceof Error_)) throw e; return [9, 9]; }
      };
      let w = m._junto_ancha ? tope : Math.min(tope, maxL(c.ids.map(n => L.medidaNodo(n, 88, false))) + 12);      // la más estrecha con el nombre en una línea y el detalle en dos, si cabe
      while (w < tope && lineasDe(w)[1] > 2) w = Math.min(tope, w + 4);
      const [nombres, lineas] = lineasDe(w);
      if (nombres > 3 || lineas > 3) throw new Error_(`no cabe «${m.nodos[c.ids[0]].nombre}» junto a su carpeta`);
      const sitio = Math.max(36, etqEntre(m, L, c.ids, ids) + 20);
      return [c.zona, { ids: c.ids, w, h: L.alto + L.pnn * (nombres - 1) + (L.plegadas ? 0 : L.ps * (lineas - 1)), quita: w + sitio, filas: [] }];
    }));

    const reparto = (ids, k, partir, quita = 0) => {
      const dentro = ancho_ - calleD - quita;
      let gx = 24;
      if (k > 1) gx = maxL([gx].concat(flechas.filter(f => f.etiqueta && ids.includes(f.de) && ids.includes(f.a)).map(f => L.anchoEtq(f) + 24)));
      let w = (dentro - gx * (k - 1)) / k;
      if (k === 1) w = Math.min(dentro, maxL(ids.map(n => L.medidaNodo(n)).concat([quita ? 100 : 160])));
      let nombres, lineas;
      try {
        const margen = 16 + (L.croqueta ? 12 : 0);
        nombres = maxL(ids.map(n => (L.medidaNodo(n, 0, false) <= w ? 1 : partir ? L.partir(L.m.nodos[n].nombre, w - margen, L.fn, K_NEGRITA).length : 9)));
        lineas = maxL(ids.map(n => L.lineasSub(n, w)));
      } catch (err) {
        if (err instanceof Error_) return null;
        throw err;
      }
      return lineas <= (quita ? 3 : 2) && nombres <= 2 ? [gx, w, nombres, lineas] : null;
    };

    const gruposZ = gruposZonas(m);
    let y = 16;
    const huecoFila = m._hueco_fila || 40, bandas = [], huecos = [], cadenas = [], grupos = [], subs = [];
    gruposZ.forEach(([nombre, idsZ], gi) => {
      const y0 = y, col = juntas_.get(nombre), quita = col ? col.quita : 0;
      y += nombre ? (reserva[nombre] ? 66 : 32) : gi ? 24 : 0;
      const partes = nombre ? trozos(m, idsZ) : [['', idsZ]];
      partes.forEach(([sub, ids], pi) => {
        if (pi) y += huecoFila;
        if (sub) y += T_SUB + 6;
        const intentos = [[3, false], [3, L.plegadas], [2, false], [2, true], [1, false]].filter(([k]) => k <= Math.min(ids.length, m._columnas || 3, quita ? m._columnas_junto || 3 : 3));
        let k = 0, r = null;
        for (const [kk, p] of intentos) { const x = reparto(ids, kk, p, quita); if (x) { k = kk; r = x; break; } }
        if (r === null) throw new Error_(`fallo de la skill: los nodos de «${sub || nombre || 'fuera de las zonas'}» no caben en la vertical`);
        const [gx, w, nombres, lineas] = r;
        const h = L.alto + L.pnn * (nombres - 1) + (L.plegadas ? 0 : L.ps * (lineas - 1));
        const cadena = k > 1 && pares(ids).every(([a, b]) => flechas.some(f => f.de === a && f.a === b));
        const colDe = i => (cadena && Math.floor(i / k) % 2 ? k - 1 - i % k : i % k);
        huecos.push(ids.map((_, i) => new R(xi + colDe(i) * (w + gx), y + Math.floor(i / k) * (h + huecoFila), w, h)));
        cadenas.push(cadena);
        grupos.push([sub || nombre, ids]);
        const y1 = y;
        if (col) for (let i = 0; i < ids.length; i += k) col.filas.push(y + Math.floor(i / k) * (h + huecoFila) + h / 2);
        y += Math.floor((ids.length + k - 1) / k) * (h + huecoFila) - huecoFila;
        if (sub) {
          subs.push([sub, new R(xi - 8, y1 - T_SUB - 6, ancho_ - quita + 16, y + 8 - (y1 - T_SUB - 6))]);
          y += 8;
        }
      });
      if (nombre) bandas.push([nombre, new R(bx, y0, br - quita - bx, y + 16 - y0)]);
      if (col) {
        while (col.filas.length < col.ids.length) col.filas.push(col.filas[col.filas.length - 1] + col.h + huecoFila);
        y = Math.max(y, col.filas[col.filas.length - 1] + col.h / 2 - 16);
      }
      y += (nombre ? 16 : 8) + (gi < gruposZ.length - 1 ? (m._hueco_bandas || 24) : 0);
    });
    const yFin = y - 8;

    const zonaDe = new Map();
    for (const [nombre, ids] of gruposZ) for (const n of ids) zonaDe.set(n, nombre || `\u0000${n}`);
    const reservas = bandas.filter(([nombre]) => reserva[nombre]).map(([nombre, rc]) => {
      const medio = L.anchoPestana(nombre, pyRound(L.fz * .85 * 2) / 2), wt = medio > rc.w - 16 ? L.anchoPestana(nombre, L.fe) : medio;
      return new R(reserva[nombre] === 'i' ? rc.x : rc.r - 8 - wt, rc.y, wt, 24);
    });
    // lo que hay a lo ancho en cada contenedor, de su primera caja a la última
    const cajasDe = new Map();
    grupos.forEach(([, ids], k) => ids.forEach((n, i) => {
      const z = zonaDe.get(n), q = huecos[k][i], a = cajasDe.get(z) || [1e9, -1e9];
      cajasDe.set(z, [Math.min(a[0], q.x), Math.max(a[1], q.r)]);
    }));
    // una que va a otro contenedor y corre entre el borde de uno de los suyos y sus cajas, o por dentro de uno que no es suyo, o
    // pegada a su borde por fuera
    const porDentro = (f, p) => {
      const za = zonaDe.get(f.de), zb = zonaDe.get(f.a);
      if (za === zb) return false;
      for (let i = 0; i + 1 < p.length; i++) {
        const a = p[i], b = p[i + 1];
        if (a[0] !== b[0]) continue;
        for (const [nombre, rc] of bandas) {
          if (a[0] < rc.x - FUERA + 1 || a[0] > rc.r + FUERA - 1 || Math.min(rc.b, Math.max(a[1], b[1])) - Math.max(rc.y, Math.min(a[1], b[1])) < 12) continue;
          const [x0, x1] = cajasDe.get(nombre);
          if ((nombre !== za && nombre !== zb) || a[0] < x0 || a[0] > x1) return true;
        }
      }
      return false;
    };
    const lanes = { i: rango(0, carriles.i).map(j => bx - FUERA - CARRIL * j), d: rango(0, carriles.d).map(j => br + FUERA + CARRIL * j) };
    const con = {
      reservas,
      lados: f => (zonaDe.get(f.de) !== zonaDe.get(f.a) && bandas.length ? lanes : {}),
      pena: (f, p) => (porDentro(f, p) ? 500 : 0),
    };

    const guardadas = new Map();
    const coste = (puestas, perms, rapido, max) => {
      const fs = flechas.filter(f => puestas.has(f.de) && puestas.has(f.a));
      let s = 0;
      for (const p of perms) for (let i = 0; i < p.length; i++) s += Math.abs(p[i] - i);
      return enrutarV(fs, puestas, L.W, rapido ? null : etq, [], [], () => false, null, false, { mas: 4 * s, max, guardadas })[1] + 4 * s;
    };
    const mejor = (cands, perms) => {
      // (cada una se deja a medias en cuanto pasa de la duodécima o, al final, de la mejor: el resultado es el mismo)
      const bajos = [];
      const doce = sortedKey(cands, c => {
        const k = coste(c, perms(c), true, bajos.length < 12 ? Infinity : bajos[11]);
        if (bajos.length < 12 || k < bajos[11]) { bajos.push(k); bajos.sort((a, b) => a - b); bajos.length = Math.min(12, bajos.length); }
        return k;
      }).slice(0, 12);
      let min = Infinity;
      return minKey(doce, c => { const k = coste(c, perms(c), false, min); min = Math.min(min, k); return k; });
    };
    const colocar = (base, gs, perms) => {
      const out = new Map(base);
      zip(gs, perms).forEach(([[[, ids], sitios], perm]) => ids.forEach((n, i) => out.set(n, sitios[perm[i]])));
      for (const c of juntas_.values()) {
        const puestas = c.ids.filter(function lista(n) { const a = m._junto.get(n)[0]; return out.has(a) || (c.ids.includes(a) && lista(a)); });
        for (const n of c.ids) if (!base.has(n)) out.delete(n);
        for (const [n, yy] of alturasJuntas(m, puestas, c.filas, a => out.get(a).cy)) out.set(n, new R(br - c.w, yy - c.h / 2, c.w, c.h));
      }
      return out;
    };
    const ordenDe = (pu, ids) => sortedKey(rango(0, ids.length), i => pu.get(ids[i]).y * 1000 + pu.get(ids[i]).x);

    const gs = zip(grupos, huecos);
    const opciones = zip(grupos.map(g => g[1]), cadenas).map(([ids, cad]) => (cad || ids.length > 7 ? [rango(0, ids.length)] : permutaciones(ids.length)));
    let total = 1;
    for (const o of opciones) total *= o.length;
    let puestas;
    if (m._orden) puestas = colocar(new Map(), gs, m._orden);      // (570) al probar con más sitio, el orden ya elegido
    else if (total <= 150 && grupos.length > 1) {
      const orden = pu => grupos.map(([, ids]) => ordenDe(pu, ids));
      puestas = mejor(producto(opciones).map(perms => colocar(new Map(), gs, perms)), orden);
    } else {
      puestas = new Map();
      zip(gs, opciones).forEach(([g, ops]) => {
        const ids = g[0][1];
        puestas = mejor(ops.map(perm => colocar(puestas, [g], [perm])), pu => [ordenDe(pu, ids)]);
      });
    }
    L.ordenPuesto = m._orden || gs.map(([[, ids], sitios]) => ids.map(n => sitios.findIndex(q => q.x === puestas.get(n).x && q.y === puestas.get(n).y)));
    for (const n of m.orden) L.nodo(n, puestas.get(n));
    L.H = L.notas(yFin + 32) + 8;
    const primero = new Map(grupos);
    for (const [sub, rc] of subs) L.carpetaDentro(rc, sub, T_SUB, minKey(primero.get(sub).map(n => L.cajas.get(n)), c => [c.y, c.x]));
    flechas = aCarpeta(m, L, flechas, bandas);
    const rutas = enrutarV(flechas, L.cajas, L.W, etq, [], [], () => false, con, true);
    L.cruzan = rutas[3];
    if (rutas[2]) L.cruza = rutas[2];
    zip(flechas, rutas[0]).forEach(([f, pts]) => L.flecha(f, pts));
    // lo que queda por mejorar con más sitio (dibujarUno)
    L.porDentro = zip(flechas, rutas[0]).filter(([f, p]) => porDentro(f, p)).length;
    L.usan = { i: 0, d: 0 };
    for (const [, p] of L.caminos) for (const [x] of p) {
      if (x < bx - 1) L.usan.i = Math.max(L.usan.i, 1 + pyRound((bx - FUERA - x) / CARRIL));
      if (x > br + 1) L.usan.d = Math.max(L.usan.d, 1 + pyRound((x - br - FUERA) / CARRIL));
    }
    for (const [nombre, rc] of bandas) L.zona(rc, nombre, reserva[nombre] !== 'i');
    L.acabar();
  }

  // La horizontal con sueltas junto a su carpeta (491): una columna por carpeta y, a su lado, la de sus sueltas, cada una a la
  // altura de su ancla; entre dos columnas, el hueco que piden las flechas que lo cruzan. Con una sola carpeta de más de tres
  // cajas, en filas de tres. Si así no cabe ni creciendo, con el detalle de las cajas en dos líneas.
  function rejillaJunta(m, L, estrecha = false) {
    const cols = columnasJuntas(m), zonaDe = zonaDeCada(m), alto = L.alto + (estrecha && !L.plegadas ? L.ps : 0), paso = alto + 60;
    const medida = (n, minimo) => {
      const entera = L.medidaNodo(n, minimo);
      if (!estrecha) return entera;
      for (let w = L.medidaNodo(n, minimo, false); w < entera; w += 4) {
        try { if (L.lineasSub(n, w) <= 2) return w; } catch (e) { if (!(e instanceof Error_)) throw e; }
      }
      return entera;
    };
    const bloques = m.zonas.map(([nombre, ids]) => {
      const n = m.zonas.length === 1 && ids.length > 3 ? 3 : 1, de = lado => cols.find(c => c.zona === nombre && c.lado === lado);
      const w = maxL(ids.map(x => medida(x, 160))), entre = n > 1 ? Math.max(80, etqEntre(m, L, ids, ids) + 32) : 0;
      const lado = c => c && { ids: c.ids, w: maxL(c.ids.map(x => medida(x, 120))), sitio: Math.max(40, etqEntre(m, L, c.ids, ids) + 24) };
      return { nombre, ids, n, w, entre, marco: w * n + entre * (n - 1) + 48, i: lado(de('i')), d: lado(de('d')) };
    });
    const resto = m.orden.filter(n => !zonaDe.has(n) && !m._junto.has(n));
    if (resto.length) bloques.push({ nombre: '', ids: resto, n: 1, w: maxL(resto.map(x => medida(x, 160))), entre: 0 });
    for (const b of bloques) {
      if (!b.nombre) b.marco = b.w;
      b.todos = b.ids.concat(b.i ? b.i.ids : [], b.d ? b.d.ids : []);
      b.ancho = b.marco + suma([b.i, b.d].map(c => (c ? c.w + c.sitio : 0)));
    }
    const huecos = bloques.slice(1).map((_, k) => {
      const antes = bloques.slice(0, k + 1).flatMap(b => b.todos), despues = bloques.slice(k + 1).flatMap(b => b.todos);
      return Math.max(80, etqEntre(m, L, antes, despues) + 32);
    });
    const total = 32 + suma(bloques.map(b => b.ancho)) + suma(huecos);
    if (total > ANCHO_H_SIN_SCROLL && !estrecha) { rejillaJunta(m, L, true); return; }
    if (total > L.W) throw new Error_(`no cabe en horizontal (${f0(total)} > ${L.W})`);
    let x = 16, fondo = 0, pie = 0;
    const marcos = [], puestos = [];
    bloques.forEach((b, k) => {
      const xz = x + (b.i ? b.i.w + b.i.sitio : 0), filas = [], ys = new Map(), subs = [];
      let yy = 56;
      const partes = b.nombre ? trozos(m, b.ids) : [['', b.ids]];
      if (b.n > 1) {                         // en filas, la zona de dentro que cabe en una, con su carpeta
        const fila = n => Math.floor(b.ids.indexOf(n) / b.n);
        subs.push(...partes.filter(([sub, tr]) => sub && tr.every(n => fila(n) === fila(tr[0]))));
        if (subs.some(([, tr]) => !fila(tr[0]))) yy += T_SUB + 4;
        b.ids.forEach((n, i) => ys.set(n, [yy + fila(n) * paso, i % b.n]));
        for (let i = 0; i < b.ids.length; i += b.n, yy += paso) filas.push(yy);
      } else {
        for (const [sub, tr] of partes) {
          if (sub && yy === 56) yy += T_SUB + 4;
          for (const n of tr) { ys.set(n, [yy, 0]); filas.push(yy); yy += paso; }
          if (sub) { subs.push([sub, tr]); yy += 8; }
        }
      }
      fondo = Math.max(fondo, yy - paso + alto);
      puestos.push(() => {
        if (b.nombre) {
          marcos.push([b.nombre, new R(xz, 16, b.marco, fondo + 24 - 16)]);
          L.zona(marcos[marcos.length - 1][1], b.nombre);
        }
        for (const n of b.ids) L.nodo(n, new R(xz + (b.nombre ? 24 : 0) + ys.get(n)[1] * (b.w + b.entre), ys.get(n)[0], b.w, alto));
        for (const [sub, tr] of subs) {
          const cs = tr.map(n => L.cajas.get(n)), y1 = cs[0].y - T_SUB - 6, x1 = minL(cs.map(c => c.x)) - 8;
          L.carpetaDentro(new R(x1, y1, maxL(cs.map(c => c.r)) + 8 - x1, maxL(cs.map(c => c.b)) + 8 - y1), sub, T_SUB, cs[0]);
        }
      });
      for (const [c, xc] of [[b.i, x], [b.d, xz + b.marco + (b.d ? b.d.sitio : 0)]]) {
        if (!c) continue;
        const sitios = filas.slice();
        while (sitios.length < c.ids.length) sitios.push(sitios[sitios.length - 1] + paso);
        const alturas = alturasJuntas(m, c.ids, sitios, a => ys.get(a)[0]);
        pie = Math.max(pie, maxL([...alturas.values()]) + alto);
        puestos.push(() => { for (const [n, y] of alturas) L.nodo(n, new R(xc, y, c.w, alto)); });
      }
      x += b.ancho + (huecos[k] || 0);
    });
    for (const poner of puestos) poner();
    L.H = L.notas(Math.max(fondo + 32, pie + 16) + 16) + 8;
    enrutar(Object.assign({}, m, { flechas: aCarpeta(m, L, m.flechas, marcos) }), L);
    L.acabar();
  }

  function rejilla(m, L) {
    L.pendientes = [];
    if (m._junto) { rejillaJunta(m, L); return; }
    const grupos = m.zonas.map(([nombre, ids]) => [nombre, ids]);
    const sueltos = m.orden.filter(n => !grupos.some(([, ids]) => ids.includes(n)));
    if (sueltos.length) grupos.push(['', sueltos]);
    if (m.zonas.length <= 1 && grupos[0][1].length > 3) {
      const ids = grupos[0][1];
      const gr = [];
      for (let i = 0; i < ids.length; i += 3) gr.push([i === 0 ? grupos[0][0] : '', ids.slice(i, i + 3)]);
      return rejillaFilas(m, L, gr);
    }
    const etq = maxL(m.flechas.map(f => L.anchoEtq(f)).concat([40]));
    const hueco = Math.max(80, etq + 32);
    const anchos = grupos.map(([, ids]) => maxL(ids.map(n => L.medidaNodo(n, 160))));
    const total = 16 + suma(anchos.map(w => w + 48), v => v === 208) + hueco * (grupos.length - 1) + 16;
    if (total > L.W) throw new Error_(`no cabe en horizontal (${f0(total)} > ${L.W})`);
    let x = 16;
    const alto = L.alto, paso = alto + 60;
    const cols = [];
    zip(grupos, anchos).forEach(([[nombre, ids]]) => {
      const ys = new Map(), subs = [];
      let yy = 56;
      for (const [sub, tr] of (nombre ? trozos(m, ids) : [['', ids]])) {
        if (sub && yy === 56) yy += T_SUB + 4;
        for (const n of tr) { ys.set(n, yy); yy += paso; }
        if (sub) { subs.push([sub, tr]); yy += 8; }
      }
      cols.push([ys, subs, yy - paso + alto]);
    });
    const fondo = maxL(cols.map(c => c[2]));
    const marcos = [];
    grupos.forEach(([nombre, ids], gi) => {
      const w = anchos[gi], [ys, subs] = cols[gi];
      if (nombre) {
        marcos.push([nombre, new R(x, 16, w + 48, fondo + 24 - 16)]);
        L.zona(marcos[marcos.length - 1][1], nombre);
      }
      for (const n of ids) L.nodo(n, new R(x + 24, ys.get(n), w, alto));
      for (const [sub, tr] of subs) {
        const y1 = ys.get(tr[0]) - T_SUB - 6;
        L.carpetaDentro(new R(x + 16, y1, w + 16, ys.get(tr[tr.length - 1]) + alto + 8 - y1), sub, T_SUB, L.cajas.get(tr[0]));
      }
      x += w + 48 + hueco;
    });
    const yFin = fondo + 32;
    L.H = L.notas(yFin + 16) + 8;
    enrutar(Object.assign({}, m, { flechas: aCarpeta(m, L, m.flechas, marcos) }), L);
    L.acabar();
  }

  function rejillaFilas(m, L, grupos) {
    const anchos = maxL(grupos.flatMap(([, ids]) => ids.map(n => L.medidaNodo(n, 200))));
    const etq = maxL(m.flechas.map(f => L.anchoEtq(f)).concat([40]));
    const hueco = Math.max(80, etq + 32);
    const w = Math.min(anchos, (L.W - 64 - 2 * hueco) / 3);
    const alto = L.alto, paso = alto + 60;
    const filaDe = new Map();
    grupos.forEach(([, ids], k) => ids.forEach(n => filaDe.set(n, k)));
    const subs = trozos(m, grupos.flatMap(([, ids]) => ids)).filter(([sub]) => sub)
      .filter(([, tr]) => new Set(tr.map(n => filaDe.get(n))).size === 1);
    let y = 64 + (subs.some(([, tr]) => filaDe.get(tr[0]) === 0) ? T_SUB + 4 : 0);
    for (const [, ids] of grupos) {
      ids.forEach((n, i) => L.nodo(n, new R(40 + i * (w + hueco), y, w, alto)));
      y += paso;
    }
    for (const [sub, tr] of subs) {
      const a = L.cajas.get(tr[0]), b = L.cajas.get(tr[tr.length - 1]);
      L.carpetaDentro(new R(a.x - 8, a.y - T_SUB - 6, b.r - a.x + 16, alto + T_SUB + 14), sub, T_SUB, a);
    }
    const marcos = [];
    if (m.zonas.length) {
      marcos.push([m.zonas[0][0], new R(16, 16, L.W - 32, y - paso + alto + 24)]);
      L.zona(marcos[0][1], m.zonas[0][0]);
    }
    let yFin = y - paso + alto + 40;
    const fuera = m.orden.filter(n => !L.cajas.has(n));
    for (const n of fuera) {
      const wf = L.medidaNodo(n, 200);
      L.nodo(n, new R(L.W / 2 - wf / 2, yFin + 32, wf, alto));
      yFin += 32 + alto;
    }
    L.H = L.notas(yFin + 24) + 8;
    enrutar(Object.assign({}, m, { flechas: aCarpeta(m, L, m.flechas, marcos) }), L);
    L.acabar();
  }

  function enrutar(m, L) {
    for (const f of m.flechas) {
      if (f.de === 'inicio') continue;
      const ca = L.cajas.get(f.de), cb = L.cajas.get(f.a);
      const otros = [];
      for (const [n, c] of L.cajas) if (n !== f.de && n !== f.a) otros.push(c);
      const limpia = p => !pares(p).some(([a, b]) => { const s = segRect(a, b, 4); return otros.some(o => s.corta(o)); });
      const sx = [Math.max(ca.x, cb.x), Math.min(ca.r, cb.r)];
      const sy = [Math.max(ca.y, cb.y), Math.min(ca.b, cb.b)];
      let pts, ida;
      if (sx[1] - sx[0] >= 24) {
        const x = (sx[0] + sx[1]) / 2;
        pts = cb.y > ca.b ? [[x, ca.b], [x, cb.y - 2]] : [[x, ca.y], [x, cb.b + 2]];
      } else if (sy[1] - sy[0] >= 24) {
        const y = (sy[0] + sy[1]) / 2;
        pts = cb.x > ca.r ? [[ca.r, y], [cb.x - 2, y]] : [[ca.x, y], [cb.r + 2, y]];
      } else {
        ida = [[cb.cx > ca.cx ? ca.r : ca.x, ca.cy], [cb.cx, ca.cy], [cb.cx, cb.y > ca.cy ? cb.y - 2 : cb.b + 2]];
        const vuelta = [[ca.cx, cb.cy > ca.cy ? ca.b : ca.y], [ca.cx, cb.cy], [cb.x > ca.cx ? cb.x - 2 : cb.r + 2, cb.cy]];
        pts = limpia(ida) ? ida : limpia(vuelta) ? vuelta : null;
      }
      if (pts === null || !limpia(pts)) pts = rodeos(ca, cb, [...L.cajas.values()], L.W).find(p => limpia(p)) || pts || ida;
      L.flecha(f, pts);
    }
  }

  function huecosEje(cs, a, b, eje) {
    const lo = Math.min(a, b), hi = Math.max(a, b);
    const tramos = sortedKey(cs.map(c => (eje === 'x' ? [c.x, c.r] : [c.y, c.b])), t => t);
    const out = [];
    let ini = lo;
    for (const [t0, t1] of tramos) {
      if (t1 <= ini) continue;
      if (t0 > ini && t0 - ini >= 16) out.push((ini + Math.min(t0, hi)) / 2);
      ini = Math.max(ini, t1);
      if (ini >= hi) break;
    }
    if (ini < hi && hi - ini >= 16) out.push((ini + hi) / 2);
    return out.filter(v => lo < v && v < hi);
  }

  function rodeos(ca, cb, cs, W = null) {
    const out = [];
    if (Math.max(ca.x, cb.x) < Math.min(ca.r, cb.r)) {
      const r_ = Math.max(ca.r, cb.r), x_ = Math.min(ca.x, cb.x);
      const y0 = Math.min(ca.y, cb.y), y1 = Math.max(ca.b, cb.b);
      const fila = cs.filter(c => c.b > y0 && c.y < y1);
      const ds = fila.filter(c => c.x >= r_).map(c => c.x), is = fila.filter(c => c.r <= x_).map(c => c.r);
      const der = ds.length ? minL(ds) : (W || r_ + 48) - 8;
      const izq = is.length ? maxL(is) : 8;
      const yb = cb.cy;
      if (der - r_ >= 16) {
        const xm = der - r_ < 32 ? (r_ + der) / 2 : r_ + Math.min(2 + PUNTA, der - r_ - 14);
        out.push([[ca.r, ca.cy], [xm, ca.cy], [xm, yb], [cb.r + 2, yb]]);
      }
      if (x_ - izq >= 16) {
        const xm = x_ - izq < 32 ? (x_ + izq) / 2 : x_ - Math.min(2 + PUNTA, x_ - izq - 14);
        out.push([[ca.x, ca.cy], [xm, ca.cy], [xm, yb], [cb.x - 2, yb]]);
      }
    }
    const der = cb.cx > ca.cx;
    const [xa, xb] = der ? [ca.r, cb.x - 2] : [ca.x, cb.r + 2];
    for (const xm of huecosEje(cs, der ? ca.r : cb.r, der ? cb.x : ca.x, 'x')) out.push([[xa, ca.cy], [xm, ca.cy], [xm, cb.cy], [xb, cb.cy]]);
    const baja = cb.cy > ca.cy;
    const [ya, yb] = baja ? [ca.b, cb.y - 2] : [ca.y, cb.b + 2];
    for (const ym of huecosEje(cs, baja ? ca.b : cb.b, baja ? cb.y : ca.y, 'y')) out.push([[ca.cx, ya], [ca.cx, ym], [cb.cx, ym], [cb.cx, yb]]);
    return sortedKey(out, largoCamino);
  }

  // ───────────────────────── maquetaciones: estados y proceso sin carpetas ─────────────────────────
  // (con carpetas o con puntos de fuera se dibujan por niveles, más abajo: aquí no hay zonas que colocar)
  const FUERA_DEL_EJE = ['salida', 'final', 'accion', 'lado', 'izquierda'];
  const principales = m => m.orden.filter(n => !FUERA_DEL_EJE.some(c => m.nodos[n].clases.has(c)));
  const esVuelta = f => f.clases.has('vuelta') || f.clases.has('claude');
  const apunta = (mapa, k, v) => { if (!mapa.has(k)) mapa.set(k, []); mapa.get(k).push(v); };
  // dos flechas con los mismos datos cuentan como la misma al repartir carriles
  const CAMPOS_FLECHA = ['de', 'a', 'etiqueta', 'estado', 'cauce', 'color', 'linea'];
  const mismaFlecha = (f, g) => f === g || (CAMPOS_FLECHA.every(k => f[k] === g[k]) && f.clases.size === g.clases.size && [...f.clases].every(c => g.clases.has(c)));
  const indiceFlecha = (fs, f) => fs.findIndex(g => mismaFlecha(f, g));
  const hayPar = (fs, a, b) => fs.some(f => f.de === a && f.a === b);

  // El camino en una columna; las vueltas largas, por carriles a la derecha; las salidas, en una segunda columna.
  function columna(m, L) {
    const nod = m.nodos;
    const prin = principales(m), lados = m.orden.filter(n => !prin.includes(n));
    const pos = new Map(prin.map((n, i) => [n, i]));
    const enCamino = f => pos.has(f.de) && pos.has(f.a);
    const salto = f => Math.abs(pos.get(f.a) - pos.get(f.de));
    const vecinas = m.flechas.filter(f => enCamino(f) && salto(f) === 1);
    const largas = m.flechas.filter(f => enCamino(f) && salto(f) > 1);
    const x0 = 16;
    let wcol = Math.max(160, maxL(prin.map(n => L.medidaNodo(n))));
    if (!lados.length && !largas.length) wcol = Math.max(wcol, 240);
    const dobles = new Set();
    for (const f of vecinas) {
      if (hayPar(m.flechas, f.a, f.de) && f.etiqueta) {
        wcol = Math.max(wcol, L.anchoEtq(f) + 64);
        dobles.add(Math.min(pos.get(f.de), pos.get(f.a)));
      }
    }
    wcol = Math.min(wcol, L.W - 2 * x0 - (largas.length ? 16 * largas.length + 8 : 0));
    const pideNombre = ns => maxL(ns.map(n => anchoTexto(nod[n].nombre, L.fn, K_NEGRITA) + (L.croqueta ? 32 : 20)).concat([100]));
    const pideCol = pideNombre(prin);
    if (wcol < pideCol) throw new Error_(`fallo de la skill: ${largas.length} vueltas largas no caben a la derecha de la columna (${f0(wcol)} < ${f0(pideCol)})`);
    // (570) los carriles, a 2 + PUNTA de las cajas, estrechando la columna si sus nombres caben; si no, más cerca
    const sep = largas.length ? Math.max(16, Math.min(2 + PUNTA, L.W - x0 - 10 - CARRIL * (largas.length - 1) - pideCol)) : 0;
    if (sep > 16) wcol = Math.min(wcol, L.W - x0 - 10 - CARRIL * (largas.length - 1) - sep);
    const paso = sep > 16 ? CARRIL : 16;
    const carrilesX = largas.map((_, k) => x0 + wcol + sep + paso * k);
    const pide = pideNombre(lados.filter(n => !nod[n].clases.has('final')));
    let xl = carrilesX.length ? carrilesX[carrilesX.length - 1] + 24 : x0 + wcol + 32;
    if (!carrilesX.length && L.W - 24 - xl >= pide) xl += 8;
    const wl = L.W - 16 - xl;
    if (lados.length && wl < pide) throw new Error_(`fallo de la skill: las salidas no caben al lado del camino en la vertical (${f0(wl)} < ${f0(pide)})`);
    let y = 16;
    if (m.opciones.carriles) {
      L.carril(x0, 28, wcol, 'CAMINO');
      if (lados.length) L.carril(xl, 28, wl, 'SALIDAS');
      y = 44;
    }
    if (m.flechas.some(f => f.de === 'inicio')) y += 44;
    const alto = L.alto;
    prin.forEach((n, i) => {
      L.nodo(n, new R(x0, y, wcol, alto));
      y += alto + (dobles.has(i) ? 104 : 60);
    });
    let yFin = y - 60;
    // salidas: 52 por debajo de su origen (o de la siguiente que quede libre)
    let libreDesde = 0;
    const origenDe = n => {
      const f = m.flechas.find(f_ => f_.a === n && pos.has(f_.de));
      if (f) return f.de;
      const g = m.flechas.find(f_ => f_.de === n && pos.has(f_.a));
      return g ? g.a : prin[0];
    };
    for (const n of sortedKey(lados, n_ => pos.get(origenDe(n_)))) {
      const final = nod[n].clases.has('final');
      const h = final ? 72 : alto + (L.plegadas ? 0 : L.ps * (L.lineasSub(n, wl) - 1));
      const yy = Math.max(L.cajas.get(origenDe(n)).y + 52, libreDesde);
      L.nodo(n, new R(xl, yy, wl, h));
      libreDesde = yy + h + 32;
      yFin = Math.max(yFin, yy + h);
    }
    L.H = L.notas(yFin + 32) + 8;
    const puertos_ = new Map();
    for (const f of largas) { apunta(puertos_, f.de, f); apunta(puertos_, f.a, f); }
    const yPuerto = (n, f) => { const lista = puertos_.get(n), c = L.cajas.get(n); return c.y + c.h * (lista.indexOf(f) + 1) / (lista.length + 1); };
    for (const f of m.flechas) {
      const a = f.de, b = f.a;
      const ca = L.cajas.get(a), cb = L.cajas.get(b);
      if (a === 'inicio') {
        const cx = dobles.has(0) ? cb.x + 24 : cb.cx;
        L.fondo.push(`<circle class="d-ini" cx="${fg(cx)}" cy="${fg(cb.y - 38)}" r="6"/>`);
        L.flecha(f, [[cx, cb.y - 32], [cx, cb.y - 2]]);
      } else if (vecinas.includes(f)) {
        const baja = pos.get(b) > pos.get(a);
        const w = f.etiqueta ? L.anchoEtq(f) + 8 : 0;
        const x = hayPar(m.flechas, b, a) ? (baja ? ca.x + 24 : ca.r - 24) : w <= ca.w / 2 - 4 ? ca.cx : ca.x + 24;
        L.flecha(f, baja ? [[x, ca.b], [x, cb.y - 2]] : [[x, ca.y], [x, cb.b + 2]]);
      } else if (largas.includes(f)) {
        const xc = carrilesX[indiceFlecha(largas, f)];
        const ya = yPuerto(a, f), yb = yPuerto(b, f);
        L.flecha(f, [[ca.r, ya], [xc, ya], [xc, yb], [cb.r + 2, yb]]);
      } else if (pos.has(a)) {
        const xb = nod[b].clases.has('final') ? cb.cx : cb.r - 24;
        const ya = ca.y + 14;
        L.flecha(f, [[ca.r, ya], [xb, ya], [xb, cb.y - 2]]);
      } else {
        const yb = cb.b - 14;
        if (ca.b + 20 < yb) L.flecha(f, [[ca.cx, ca.b], [ca.cx, ca.b + 20], [cb.r + Math.min(32, ca.x - cb.r - 8), ca.b + 20], [cb.r + Math.min(32, ca.x - cb.r - 8), yb], [cb.r + 2, yb]]);
        else if (cb.y + 8 <= ca.cy && ca.cy <= cb.b - 8) L.flecha(f, [[ca.x, ca.cy], [cb.r + 2, ca.cy]]);
        else if (cb.cy < ca.y - 18 && !lados.some(n => n !== a && L.cajas.get(n).y < ca.y && L.cajas.get(n).b > cb.cy - 8)) {
          L.flecha(f, [[ca.cx, ca.y], [ca.cx, cb.cy], [cb.r + 2, cb.cy]]);
        } else {
          const xm = (ca.x + cb.r) / 2;
          L.flecha(f, [[ca.x, ca.cy], [xm, ca.cy], [xm, cb.cy], [cb.r + 2, cb.cy]]);
        }
      }
    }
    L.acabar();
  }

  // El camino en una columna y cada nodo de al lado en la suya, a la altura del nodo al que se une (su ancla).
  function eje(m, L) {
    L.partir_nombres = true;
    const nod = m.nodos, prin = principales(m);
    const flechas = m.flechas.filter(f => f.de !== 'inicio');
    const toca = (f, n) => f.de === n || f.a === n;
    // cada columna de al lado, en el orden de lo que tiene a su lado en el eje (sin cruzarse)
    const porAncla = c => {
      const clave = new Map();
      let ant = -1;
      for (const n of c) {
        const ks = [];
        for (const f of flechas) if (f.de !== f.a && toca(f, n)) for (const x of [f.de, f.a]) if (prin.includes(x)) ks.push(prin.indexOf(x));
        if (ks.length) ant = minL(ks);
        clave.set(n, ant);
      }
      return sortedKey(c, n => clave.get(n));
    };
    const aIzq = n => nod[n].clases.has('izquierda') || (nod[n].clases.has('accion') && !nod[n].clases.has('lado'));
    const izq = porAncla(m.orden.filter(aIzq)), der = porAncla(m.orden.filter(n => !prin.includes(n) && !aIzq(n)));
    const columnas = [izq, prin, der];
    const colDe = new Map();
    columnas.forEach((c, k) => c.forEach(n => colDe.set(n, k)));
    const indice = n => columnas[colDe.get(n)].indexOf(n);
    const vecinos = n => flechas.filter(f => toca(f, n) && f.de !== f.a).map(f => (f.de === n ? f.a : f.de));
    // anclas: la primera unión con el eje; si no, con la otra columna. Sin cruzarse (si no puede, va apilado)
    const ancla = new Map();
    for (const c of [izq, der]) {
      const ultimo = new Map();
      for (const n of c) {
        const vs = vecinos(n);
        let a = vs.find(x => colDe.get(x) === 1);
        if (a === undefined) a = vs.find(x => colDe.get(x) !== 1 && colDe.get(x) !== colDe.get(n));
        if (a === undefined) continue;
        const k = indice(a), ka = colDe.get(a);
        if (k < (ultimo.has(ka) ? ultimo.get(ka) : -1)) continue;
        ultimo.set(ka, k);
        ancla.set(n, a);
      }
    }
    const seAnclan = f => ancla.get(f.de) === f.a || ancla.get(f.a) === f.de;
    // reparto en bus: un origen con tres flechas o más a nodos de una misma columna de al lado que no son sus anclas
    const grupos = new Map();
    for (const f of flechas) {
      const cd = colDe.get(f.a);
      if (cd !== 1 && !seAnclan(f)) apunta(grupos, f.de + '\u0000' + cd, f);
    }
    const bus = [...grupos.values()].filter(fs => fs.length >= 3).map(fs => [fs[0].de, colDe.get(fs[0].a), fs]);
    const ladoBus = new Set(bus.map(([, cd]) => cd));
    // la marca de final va en la esquina: su sitio, a los dos lados del nombre, que va centrado
    const margenTxt = nd => 16 + (L.croqueta ? 12 : 0) + (nd.clases.has('fin') ? 28 : 0);
    const cabe = (n, w) => {
      const nd = nod[n];
      if (nd.clases.has('final')) return w >= 100;
      try {
        L.partir(nd.nombre, w - margenTxt(nd), L.fn, K_NEGRITA);
        if (nd.sub) L.partir(nd.sub, w - L.pad + 8, L.fs, K_MONO);
        return true;
      } catch (e) {
        if (!(e instanceof Error_)) throw e;
        return false;
      }
    };
    // anchos: el cómodo (nombre en una línea) y el mínimo (nombre y detalle en dos líneas como mucho)
    const anchos = c => {
      if (!c.length) return [0, 0];
      const comodo = maxL(c.filter(n => !nod[n].clases.has('final')).map(n => L.medidaNodo(n)).concat([120]));
      const minimo = rango(72, 400, 4).find(w => c.every(n => cabe(n, w)));
      if (minimo === undefined) throw new Error_(`«${maxKey(c, n => len(nod[n].nombre))}» no cabe en una columna de la vertical: acórtalo`);
      return [Math.max(minimo, Math.min(comodo, c === prin ? 200 : 160)), minimo];
    };
    const ws2 = columnas.map(anchos);
    const wCom = ws2.map(w => w[0]), wMin = ws2.map(w => w[1]);
    const usadas = [0, 1, 2].filter(k => columnas[k].length);
    // entre dos columnas, 24 como poco, para la punta, y el sitio de la etiqueta de la flecha que las une
    const unen = (f, k1, k2) => (colDe.get(f.de) === k1 && colDe.get(f.a) === k2) || (colDe.get(f.de) === k2 && colDe.get(f.a) === k1);
    const huecos = pares(usadas).map(([k1, k2]) => Math.max(24, maxL(flechas.filter(f => f.etiqueta && unen(f, k1, k2)).map(f => L.anchoEtq(f) + 24).concat([0]))));
    const enBus = new Set(bus.flatMap(b => b[2]));
    const carriles = Math.min(3, flechas.filter(f => !enBus.has(f) && !seAnclan(f)
      && (esVuelta(f) || (colDe.get(f.de) === colDe.get(f.a) && Math.abs(indice(f.de) - indice(f.a)) > 1))).length);
    const saltaEje = f => !esVuelta(f) && colDe.get(f.de) === 1 && colDe.get(f.a) === 1 && prin.indexOf(f.a) > prin.indexOf(f.de) + 1;
    // la etiqueta de una vuelta, junto a su carril, por fuera: si cabe, se le deja sitio
    const etqVuelta = carriles ? maxL(flechas.filter(f => f.etiqueta && esVuelta(f)).map(f => L.anchoEtq(f) + 4).concat([0])) : 0;
    // (570) los carriles de los lados, a 2 + PUNTA de las cajas si las columnas y esa etiqueta caben; si no, más cerca
    const margenes = ([bus_, salto, carril]) => [8 + (ladoBus.has(0) ? bus_ : 0) + (flechas.some(saltaEje) && der.length && !izq.length ? salto + 2 : 0),
      (carriles ? 14 + carril + 12 * (carriles - 1) : 8) + (ladoBus.has(2) ? bus_ : 0)];
    const anchos_ = [2 + PUNTA, 2 + PUNTA, 2 + PUNTA], holgado = suma(wMin) <= L.W - suma(margenes(anchos_)) - etqVuelta - suma(huecos);
    const dBus = holgado ? 2 + PUNTA : 12;
    let [mIzq, mDer] = margenes(holgado ? anchos_ : [12, 14, 16]);
    if (etqVuelta && suma(wMin) <= L.W - mIzq - mDer - etqVuelta - suma(huecos)) mDer += etqVuelta;
    const libre = L.W - mIzq - mDer - suma(huecos);
    if (suma(wMin) > libre) throw new Error_(`fallo de la skill: las columnas no caben en la vertical (${f0(suma(wMin) + L.W - libre)} > ${L.W})`);
    const ws = wMin.slice();
    for (const k of [1, 2, 0]) ws[k] = columnas[k].length ? Math.min(wCom[k], ws[k] + Math.max(0, libre - suma(ws))) : 0;
    let x = mIzq + Math.max(0, libre - suma(ws)) / 2;
    const xs = [0, 0, 0];
    zip(usadas, huecos.concat([0])).forEach(([k, hc]) => { xs[k] = x; x += ws[k] + hc; });
    const altoDe = n => {
      const nd = nod[n];
      if (nd.clases.has('final')) return 72;
      const w = ws[colDe.get(n)];
      const lineas = L.partir(nd.nombre, w - margenTxt(nd), L.fn, K_NEGRITA).length;
      const subs = nd.sub ? L.partir(nd.sub, w - L.pad + 8, L.fs, K_MONO).length : 1;
      return L.alto + L.pnn * (lineas - 1) + (L.plegadas ? 0 : L.ps * (subs - 1));
    };
    const h = new Map([...colDe.keys()].map(n => [n, altoDe(n)]));
    // entre dos nodos seguidos de una columna: 16 sin flecha, 28 con flecha y 60 con etiqueta
    // y, si la flecha entre una caja de al lado de una de las dos filas y la otra tiene que girar ahí, 32 desde esa caja, aunque sobresalga (576)
    const deLado = (a, b) => maxL(flechas.flatMap(f => [[f.de, f.a], [f.a, f.de]]).map(([l, n]) => {
      const suya = ancla.get(l);
      return (suya === a && n === b) || (suya === b && n === a) ? 32 + Math.max(0, (h.get(l) - h.get(suya)) / 2) : 0;
    }).concat([0]));
    const hueco = (a, b) => {
      const fs = flechas.filter(f => (f.de === a && f.a === b) || (f.de === b && f.a === a));
      return Math.max(fs.some(f => f.etiqueta) ? 60 : fs.length ? 28 : 16, deLado(a, b));
    };
    const y = new Map();
    const y0 = 16 + (m.flechas.some(f => f.de === 'inicio') ? 44 : 0);
    for (const c of columnas) c.forEach((n, i) => y.set(n, i === 0 ? y0 : 0));
    const resolver = () => {
      for (let it = 0; it < 400; it++) {
        let cambia = false;
        for (const c of columnas) for (const [a, b] of pares(c)) {
          const v = y.get(a) + h.get(a) + hueco(a, b);
          if (y.get(b) < v - .01) { y.set(b, v); cambia = true; }
        }
        for (const [n, a] of ancla) {
          const d = y.get(a) + h.get(a) / 2 - (y.get(n) + h.get(n) / 2);
          if (d > .01) { y.set(n, y.get(n) + d); cambia = true; }
          else if (d < -.01) { y.set(a, y.get(a) - d); cambia = true; }
        }
        if (!cambia) return;
      }
      throw new Error_('fallo de la skill: no sabe poner los nodos de al lado a la altura de su ancla');
    };
    resolver();
    for (const n of m.orden) L.nodo(n, new R(xs[colDe.get(n)], y.get(n), ws[colDe.get(n)], h.get(n)));
    const yFin = maxL([...L.cajas.values()].map(c => c.b));
    L.H = L.notas(yFin + 32) + 8;
    const hechas = new Set(), usados = [];
    const pon = (f, pts) => { L.flecha(f, pts); for (const s of pares(pts)) usados.push(s); hechas.add(f); };
    for (const f of m.flechas) {
      if (f.de !== 'inicio') continue;
      const c = L.cajas.get(f.a);
      L.fondo.push(`<circle class="d-ini" cx="${fg(c.cx)}" cy="${fg(c.y - 38)}" r="6"/>`);
      L.flecha(f, [[c.cx, c.y - 32], [c.cx, c.y - 2]]);
    }
    for (const f of flechas) {                       // vecinas de una misma columna: rectas
      const a = f.de, b = f.a, c = columnas[colDe.get(a)];
      if (colDe.get(a) !== colDe.get(b) || Math.abs(c.indexOf(a) - c.indexOf(b)) !== 1) continue;
      const ca = L.cajas.get(a), cb = L.cajas.get(b);
      const baja = c.indexOf(b) > c.indexOf(a);
      const w = f.etiqueta ? L.anchoEtq(f) + 8 : 0;
      const dx = hayPar(flechas, b, a) ? (baja ? -12 : 12) : 0;
      const [p1, p2] = baja ? [ca.b, cb.y] : [cb.b, ca.y];
      const y1 = Math.min(p1, p2), y2 = Math.max(p1, p2);
      const tope = minL([...L.cajas.values()].filter(q => q.x > ca.cx && q.y < y2 && q.b > y1).map(q => q.x).concat([L.W - 8]));
      const x_ = w <= tope - ca.cx - 12 || dx ? ca.cx + dx : ca.x + 24;
      pon(f, baja ? [[x_, ca.b], [x_, cb.y - 2]] : [[x_, ca.y], [x_, cb.b + 2]]);
    }
    for (const f of flechas) {                       // un nodo y su ancla: recta, a su altura
      const a = f.de, b = f.a;
      if (hechas.has(f) || !seAnclan(f)) continue;
      const ca = L.cajas.get(a), cb = L.cajas.get(b);
      const yy = ca.cy + (hayPar(flechas, b, a) ? (a < b ? -8 : 8) : 0);
      pon(f, cb.x > ca.r ? [[ca.r, yy], [cb.x - 2, yy]] : [[ca.x, yy], [cb.r + 2, yy]]);
    }
    for (const [o, cd, todas] of bus) {              // reparto en bus: un tronco por fuera de la columna y ramas cortas
      const fs = todas.filter(f => !hechas.has(f));
      if (!fs.length) continue;
      const co = L.cajas.get(o);
      const cajasD = fs.map(f => L.cajas.get(f.a));
      const derecha = cd === 2 || (cd === 1 && co.cx < cajasD[0].cx);
      const xt = derecha ? maxL(cajasD.map(c => c.r)) + dBus : minL(cajasD.map(c => c.x)) - dBus;
      for (const f of fs) {
        const cb = L.cajas.get(f.a);
        pon(f, [[derecha ? co.r : co.x, co.cy], [xt, co.cy], [xt, cb.cy], [derecha ? cb.r + 2 : cb.x - 2, cb.cy]]);
      }
    }
    for (const f of flechas) {                       // un salto en el eje, hacia abajo: por el lado sin nodos a esa altura
      if (hechas.has(f) || !saltaEje(f)) continue;
      const a = f.de, b = f.a, ca = L.cajas.get(a), cb = L.cajas.get(b);
      const entre = prin.slice(prin.indexOf(a), prin.indexOf(b) + 1).map(n => L.cajas.get(n));
      for (const [derecha, d] of [[true, 2 + PUNTA], [false, 2 + PUNTA], [true, 14], [false, 14]]) {
        const xr = derecha ? maxL(entre.map(c => c.r)) + d : minL(entre.map(c => c.x)) - d;
        const tramo = segRect([xr, ca.cy], [xr, cb.cy], 6);
        const ocupado = [...L.cajas].some(([n, c]) => c.x < xr + 8 && c.r > xr - 8 && colDe.get(n) !== 1 && c.y < cb.cy && c.b > ca.cy)
          || usados.some(([p, q]) => tramo.corta(segRect(p, q, .5)));
        if (!ocupado && 8 <= xr && xr <= L.W - 8) {
          const [ladoA, ladoB] = derecha ? [ca.r, cb.r + 2] : [ca.x, cb.x - 2];
          pon(f, [[ladoA, ca.cy], [xr, ca.cy], [xr, cb.cy], [ladoB, cb.cy]]);
          break;
        }
      }
    }
    const resto = flechas.filter(f => !hechas.has(f));
    if (resto.length) {
      const etq = f => [L.anchoEtq(f), L.fe + 8];
      const [rutas, , , cruzan] = enrutarV(resto, L.cajas, L.W, etq, usados, [], esVuelta);
      L.cruzan = cruzan;
      resto.forEach((f, i) => L.flecha(f, rutas[i]));
    }
    L.acabar();
  }

  // La horizontal: el camino en una fila, con flechas rectas entre vecinas si sus etiquetas caben; si no, la ida por
  // encima y la vuelta por debajo. Las vueltas largas, por carriles debajo; las salidas, en una segunda fila.
  function fila(m, L) {
    const nod = m.nodos;
    const prin = principales(m), lados = m.orden.filter(n => !prin.includes(n));
    const pos = new Map(prin.map((n, i) => [n, i]));
    if (m.flechas.some(f => lados.includes(f.de) && lados.includes(f.a))) throw new Error_('no cabe en horizontal: una flecha une dos cajas de la segunda fila');
    const enCamino = f => pos.has(f.de) && pos.has(f.a);
    const salto = f => Math.abs(pos.get(f.a) - pos.get(f.de));
    const vecinas = m.flechas.filter(f => enCamino(f) && salto(f) === 1);
    const largas = m.flechas.filter(f => enCamino(f) && salto(f) > 1);
    const bucles = vecinas.filter(f => f.clases.has('vuelta') && pos.get(f.a) < pos.get(f.de));
    const rectas = vecinas.filter(f => !bucles.includes(f));
    const n = prin.length;
    const huecoDe = f => Math.min(pos.get(f.de), pos.get(f.a));
    const delHueco = rango(0, n - 1).map(i => rectas.filter(f => huecoDe(f) === i));
    const recto = delHueco.map(fs => maxL([36].concat(fs.map(f => L.anchoEtq(f) + 24))));
    const arco = delHueco.map(fs => (fs.some(f => f.etiqueta) ? 40 : 36));
    const hayIni = m.flechas.some(f => f.de === 'inicio');
    const total = (ws_, modos_, x_) => x_ + suma(ws_, v => v === wFijo) + suma(modos_.map((k, i) => (k === 'r' ? recto[i] : arco[i])), v => v === 36 || v === 40) + 16;
    // Anchos: con el detalle en una línea, uno igual para toda la fila o cada caja el suyo; solo si no cabe, el detalle
    // en dos. Gana la opción con más flechas rectas; a igualdad, la primera.
    const entero = prin.map(x => L.medidaNodo(x));
    const partido = prin.map(x => Math.max(L.medidaNodo(x, 0, false), Math.min(L.medidaNodo(x), anchoTexto(nod[x].sub, L.fs, K_MONO) / 2 + 48)));
    const cuentaR = modos_ => modos_.filter(k => k === 'r').length;
    let mejor = null, ws, modos, wFijo;      // wFijo: el ancho mínimo, el único entero de la suma
    for (const med of [entero, partido]) {
      for (const [fijo, op] of [[150, prin.map(() => maxL([150].concat(med)))], [104, prin.map(() => maxL([104].concat(med)))], [104, med.map(w => Math.max(104, w))]]) {
        ws = op;
        wFijo = fijo;
        modos = new Array(Math.max(0, n - 1)).fill('r');
        while (total(ws, modos, 16) > L.W && modos.some((k, i) => k === 'r' && recto[i] > arco[i])) {
          modos[maxKey(rango(0, n - 1).filter(i => modos[i] === 'r'), i => recto[i] - arco[i])] = 'a';
        }
        if (total(ws, modos, 16) <= L.W && (mejor === null || cuentaR(modos) > cuentaR(mejor[1]))) mejor = [ws, modos, fijo];
      }
      if (mejor) break;
    }
    if (mejor === null) throw new Error_(`no cabe en horizontal (${f0(total(ws, modos, 16))} > ${L.W})`);
    [ws, modos, wFijo] = mejor;
    const x0 = hayIni && total(ws, modos, 48) <= L.W ? 48 : 16;     // el punto de inicio, a la izquierda si cabe
    let huecos = modos.map((k, i) => (k === 'r' ? recto[i] : arco[i]));
    const extra = (L.W - total(ws, modos, x0)) / Math.max(1, huecos.length);
    huecos = huecos.map(h => h + Math.min(extra, 48));
    const lineas = maxL(zip(prin, ws).map(([x, w]) => L.lineasSub(x, w)));
    const alto = L.alto + (L.plegadas ? 0 : L.ps * (lineas - 1));
    const conArco = f => modos[huecoDe(f)] === 'a';
    const arriba = rectas.some(f => f.etiqueta && conArco(f) && pos.get(f.a) > pos.get(f.de));
    const abajoArcos = rectas.some(f => f.etiqueta && conArco(f) && pos.get(f.a) < pos.get(f.de));
    const y = 24 + (m.opciones.carriles ? 40 : 0);
    if (m.opciones.carriles) L.carril(16, 36, L.W - 32, 'CAMINO');
    const altoBucle = bucles.some(conArco) ? 70 : 44;
    const yn = y + (bucles.length ? altoBucle + 36 : arriba ? 40 : 0);
    let x = x0 + Math.max(0, (L.W - 16 - x0 - suma(ws, v => v === wFijo) - suma(huecos, v => extra > 48 && (v === 84 || v === 88))) / 2);
    prin.forEach((nid, i) => { L.nodo(nid, new R(x, yn, ws[i], alto)); x += ws[i] + (i < huecos.length ? huecos[i] : 0); });
    const yb = yn + alto;
    const y0c = yb + (abajoArcos ? 64 : 2 + PUNTA);
    const carrilesY = largas.map((_, k) => y0c + 18 * k);
    const ys = carrilesY.length ? carrilesY[carrilesY.length - 1] + 40 : y0c + 44;
    const usados = [];                     // lo ya puesto en la segunda fila: ninguna caja pisa a otra
    for (const nid of lados) {
      const llega = m.flechas.find(f => f.a === nid && L.cajas.has(f.de)), sale = m.flechas.find(f => f.de === nid && L.cajas.has(f.a));
      const origen = llega ? llega.de : sale ? sale.a : prin[0];
      const nd = nod[nid], final = nd.clases.has('final');
      const w = final ? 160 : L.medidaNodo(nid, 120);
      const libre = x_ => 16 <= x_ && x_ <= L.W - 16 - w && usados.every(([u, wu]) => x_ + w + 24 <= u || u + wu + 24 <= x_);
      const quiere = Math.max(16, Math.min(L.cajas.get(origen).cx - w / 2, L.W - 16 - w));
      const sitios = [...new Set([quiere].concat(usados.map(([u, wu]) => u + wu + 24), usados.map(([u]) => u - w - 24)))].sort((p, q) => p - q).filter(libre);
      if (!sitios.length) throw new Error_(`no cabe en horizontal: «${nd.nombre}» no tiene sitio en la segunda fila`);
      const xx = minKey(sitios, x_ => Math.abs(x_ - quiere));
      usados.push([xx, w]);
      L.nodo(nid, new R(xx, ys, w, final ? 72 : L.alto));
    }
    const abajo = new Map();
    for (const f of largas.concat(m.flechas.filter(f_ => lados.includes(f_.a) || lados.includes(f_.de)))) {
      if (f.de === 'inicio') continue;
      apunta(abajo, pos.has(f.de) ? f.de : f.a, f);
      if (largas.includes(f)) apunta(abajo, f.a, f);
    }
    const xPuerto = (k, f) => { const lista = abajo.get(k), c = L.cajas.get(k); return c.x + c.w * (lista.indexOf(f) + 1) / (lista.length + 1); };
    for (const f of m.flechas) {
      const a = f.de, b = f.a, ca = L.cajas.get(a), cb = L.cajas.get(b);
      if (a === 'inicio') {
        if (x0 === 48) {
          L.fondo.push(`<circle class="d-ini" cx="20" cy="${fg(cb.cy)}" r="6"/>`);
          L.flecha(f, [[26, cb.cy], [cb.x - 2, cb.cy]]);
        } else {
          L.fondo.push(`<circle class="d-ini" cx="${fg(cb.x + 24)}" cy="${fg(cb.y - 30)}" r="6"/>`);
          L.flecha(f, [[cb.x + 24, cb.y - 24], [cb.x + 24, cb.y - 2]]);
        }
      } else if (bucles.includes(f)) {               // la vuelta de Claude: sube, cruza por arriba y baja a su vecina
        const yl = yn - altoBucle;
        L.flecha(f, [[ca.cx, ca.y], [ca.cx, yl], [cb.cx, yl], [cb.cx, cb.y - 2]]);
      } else if (vecinas.includes(f)) {
        const ida = pos.get(b) > pos.get(a);
        if (conArco(f) && f.etiqueta) {
          if (ida) {
            const ya = ca.y - 2 - PUNTA;
            L.flecha(f, [[ca.r - 20, ca.y], [ca.r - 20, ya], [cb.x + 20, ya], [cb.x + 20, cb.y - 2]]);
          } else {
            const ya = ca.b + 2 + PUNTA;
            L.flecha(f, [[ca.x + 20, ca.b], [ca.x + 20, ya], [cb.r - 20, ya], [cb.r - 20, cb.b + 2]]);
          }
        } else {
          const dy = hayPar(rectas, b, a) ? (ida ? -14 : 14) : 0;
          L.flecha(f, ida ? [[ca.r, ca.cy + dy], [cb.x - 2, cb.cy + dy]] : [[ca.x, ca.cy + dy], [cb.r + 2, cb.cy + dy]]);
        }
      } else if (largas.includes(f)) {
        const yc = carrilesY[indiceFlecha(largas, f)];
        const xa = xPuerto(a, f), xb = xPuerto(b, f);
        L.flecha(f, [[xa, ca.b], [xa, yc], [xb, yc], [xb, cb.b + 2]]);
      } else if (pos.has(a)) {
        const xa = xPuerto(a, f), ym = cb.y - 2 - PUNTA;
        L.flecha(f, cb.x + 12 <= xa && xa <= cb.r - 12 ? [[xa, ca.b], [xa, cb.y - 2]] : [[xa, ca.b], [xa, ym], [cb.cx, ym], [cb.cx, cb.y - 2]]);
      } else {
        const xb = xPuerto(b, f);
        L.flecha(f, ca.x + 12 <= xb && xb <= ca.r - 12 ? [[xb, ca.y], [xb, cb.b + 2]] : [[ca.cx, ca.y], [ca.cx, ca.y - 20], [xb, ca.y - 20], [xb, cb.b + 2]]);
      }
    }
    // (570) lo más bajo: las cajas y, sin segunda fila, el último carril de las vueltas largas, que va por debajo de ellas
    const yFin = maxL([...L.cajas.values()].map(c => c.b).concat(carrilesY));
    // las notas, a la derecha de las salidas, en el hueco bajo el flujo, si caben sin tocar ninguna flecha; si no, debajo
    const xn = lados.length ? maxL(lados.map(k => L.cajas.get(k).r).concat([0])) + 32 : 16;
    const wn = L.W - 16 - xn;
    const fx = TAM_NOTA[2][1][1];           // cabe con el tamaño amplio: así caben los tres
    const pide = maxL(m.notas.map(([, t]) => anchoTexto(t, fx) + 24).concat([0]));
    let alLado = false;
    if (m.notas.length && L.hueco && wn >= pide) {
      try {
        const caja = new R(xn, ys, wn, notasSvg(m, L.o, wn, xn, ys)[1].amplio).mas(4);
        alLado = !L.segs.some(([p, q]) => caja.corta(segRect(p, q)));
      } catch (e) {
        if (!(e instanceof Error_)) throw e;
      }
    }
    L.H = alLado ? Math.max(yFin, L.notas(ys, xn, wn) - 8) + 16 : L.notas(yFin + 28) + 8;
    L.acabar();
  }

  // ── qué va en el camino y qué al lado: se prueban varias disposiciones y se queda la que mejor se lee ──
  // El camino lo dicen las flechas (decisión 428): las «flujo», si las hay; si no, el recorrido más largo hacia delante.
  function camino(m) {
    const nod = m.nodos;
    const fl = m.flechas.filter(f => f.de in nod && f.a in nod && f.de !== f.a);
    const flujo = fl.filter(f => f.clases.has('flujo'));
    if (flujo.length) { const en = new Set(flujo.flatMap(f => [f.de, f.a])); return m.orden.filter(n => en.has(n)); }
    const pos = new Map(m.orden.map((n, i) => [n, i]));
    const fIni = m.flechas.find(f => f.de === 'inicio' && f.a in nod);
    const ini = fIni ? fIni.a : m.orden.find(n => !nod[n].clases.has('accion'));
    if (ini === undefined) return [];
    const largo = new Map(), siguiente = new Map();
    for (const n of m.orden.slice().reverse()) {
      const sig = fl.filter(f => f.de === n && pos.get(f.a) > pos.get(n) && !esVuelta(f) && !nod[f.a].clases.has('accion')).map(f => f.a);
      const mejor = sig.length ? maxKey(sig, x => [largo.get(x), -pos.get(x)]) : null;
      largo.set(n, 1 + (mejor ? largo.get(mejor) : 0));
      siguiente.set(n, mejor);
    }
    const out = [];
    for (let n = ini; n; n = siguiente.get(n)) out.push(n);
    return out;
  }

  function fueraDelCamino(m) {
    const c = new Set(camino(m));
    return m.orden.filter(n => c.size && !c.has(n) && !m.nodos[n].clases.has('accion'));
  }

  const sinBucles = m => m.flechas.filter(f => f.de !== 'inicio' && f.de !== f.a);
  const unidosA = (fl, n) => [...new Set(fl.filter(f => f.de === n || f.a === n).map(f => (f.de === n ? f.a : f.de)))];

  // Nodos con una sola conexión, con un paso que no es el de antes: una salida que cuelga de un paso del medio.
  function ramasLaterales(m) {
    const prin = principales(m), fl = sinBucles(m);
    return prin.filter((n, i) => {
      const vs = unidosA(fl, n);
      return i > 0 && vs.length === 1 && prin.includes(vs[0]) && vs[0] !== prin[i - 1];
    });
  }

  // Lo que sale del camino y acaba fuera de él (la rama de una decisión que no vuelve), con lo que solo se une a él.
  function ramasFinales(m) {
    const prin = principales(m), fl = sinBucles(m), fuera = [];
    prin.forEach((n, i) => {
      if (i === 0 || m.nodos[n].clases.has('fin') || m.nodos[n].clases.has('final') || fl.some(f => f.de === n)) return;
      if (fl.some(f => f.a === n && prin.includes(f.de) && f.de !== prin[i - 1]) && !hayPar(fl, prin[i - 1], n)) fuera.push(n);
    });
    for (const n of prin) {
      const vs = unidosA(fl, n);
      if (!fuera.includes(n) && vs.length && vs.every(x => fuera.includes(x)) && !hayPar(m.flechas, 'inicio', n)) fuera.push(n);
    }
    return fuera;
  }

  const copiaNodos = (m, cambia) => {
    const nodos = Object.create(null);
    for (const k of Object.keys(m.nodos)) nodos[k] = cambia(k, m.nodos[k]);
    return Object.assign({}, m, { nodos });
  };
  const masClase = (v, c) => Object.assign({}, v, { clases: new Set([...v.clases, c]) });
  const conClase = (m, ids, clase) => copiaNodos(m, (k, v) => (ids.includes(k) ? masClase(v, clase) : v));

  // Lo de al lado, a los dos lados del eje: a la derecha, salvo que su ancla ya tenga algo ahí; null si todo cae en un lado.
  function repartir(m, ids) {
    const enEje = m.orden.filter(n => !ids.includes(n));
    const ocupado = { d: new Set(), i: new Set() }, izq = [];
    for (const n of ids) {
      const anc = enEje.filter(e => hayPar(m.flechas, n, e) || hayPar(m.flechas, e, n));
      const lado = anc.some(e => ocupado.d.has(e)) && !anc.some(e => ocupado.i.has(e)) ? 'i' : 'd';
      anc.forEach(e => ocupado[lado].add(e));
      if (lado === 'i') izq.push(n);
    }
    if (!izq.length || izq.length === ids.length) return null;
    return copiaNodos(m, (k, v) => (ids.includes(k) ? masClase(v, izq.includes(k) ? 'izquierda' : 'lado') : v));
  }

  // Los nodos «lado», a la izquierda; null si no hay ninguno.
  function otroLado(m) {
    const es = v => v.clases.has('lado') && !v.clases.has('izquierda');
    if (!m.orden.some(n => es(m.nodos[n]))) return null;
    return copiaNodos(m, (k, v) => (es(v) ? Object.assign({}, v, { clases: new Set([...v.clases].filter(c => c !== 'lado').concat(['izquierda'])) }) : v));
  }

  // Lo que pesa al elegir entre dos disposiciones: una caja lejos de la única con que se une pesa más que todo; luego
  // cruces, tramos por una caja ajena, etiquetas lejos, codos y largo.
  function puntuar(L, m) {
    const r = medidas(L, m);
    return 1000 * r.aisladas.length + 200 * (r.cruces + r.por_caja.length) + 100 * r.lejos.length + 50 * r.requiebros.length + 20 * r.codos + r.largo / 20;
  }

  function dibujarRamas(m, o, cajas, forma, hueco) {
    const una = mm => {
      const L = new Lienzo(mm, o, cajas, forma);
      L.hueco = hueco;
      const lados = mm.orden.some(n => ['lado', 'izquierda', 'accion'].some(c => mm.nodos[n].clases.has(c)));
      (o === 'h' ? fila : lados ? eje : columna)(mm, L);
      return L;
    };
    const alLado = o === 'v' ? 'lado' : 'salida';
    const ramas = [...new Set(ramasLaterales(m).concat(o === 'v' ? ramasFinales(m) : []))];
    let cands = [m];
    if (ramas.length) cands.push(conClase(m, ramas, alLado));
    const fuera = fueraDelCamino(m);
    if (fuera.length && !(fuera.length === ramas.length && fuera.every(n => ramas.includes(n)))) cands.push(conClase(m, fuera, alLado));
    if (o === 'v') {
      if (fuera.length) cands.push(repartir(m, fuera), conClase(m, fuera, 'salida'));
      const prin = principales(m), vuelven = (m.vuelven || []).filter(n => prin.includes(n));
      if (vuelven.length) cands.push(conClase(m, vuelven, 'lado'));
      // lo que va al lado, también a la izquierda: si por la derecha cruza algo, se prueba el otro lado
      cands = cands.filter(x => x);
      cands = cands.concat(cands.map(otroLado).filter(x => x));
    }
    if (cands.length > 1) {
      let mejor = null;
      for (const mm of cands) {
        let L;
        try { L = una(mm); } catch (e) { if (!(e instanceof Error_)) throw e; continue; }
        const k = puntuar(L, mm);
        if (mejor === null || k < mejor[0]) mejor = [k, L];
      }
      if (mejor) return mejor[1];
    }
    return una(m);
  }

  // Una flecha a una zona, en un tipo sin carpetas: llega a su paso de en medio.
  function alPasoDeEnMedio(m) {
    const corch = m.corchetes || {};
    if (!Object.keys(corch).length) return m;
    const medio = new Map(Object.entries(corch).map(([id, [, ids]]) => [id, ids[Math.floor(ids.length / 2)]]));
    return Object.assign({}, m, { corchetes: {},
      flechas: m.flechas.map(f => Object.assign({}, f, { a: medio.has(f.a) ? medio.get(f.a) : f.a })) });
  }

  // ───────────────────────── maquetaciones: secuencia ─────────────────────────
  // Los mensajes con lo exterior en su momento (decisión 455): una salida de un actor, tras el último mensaje en que está
  // él; una entrada, antes del primero. Cada paso, {f: la flecha, e: lo exterior o null}.
  function pasosSecuencia(m) {
    const pasos = m.flechas.map(f => ({ f, e: null }));
    for (const e of m.exterior || []) {
      const toca = pasos.map((p, i) => i).filter(i => !pasos[i].e && [pasos[i].f.de, pasos[i].f.a].includes(e.caja));
      const sale = e.sentido === 'salida';
      const i = sale ? (toca.length ? toca[toca.length - 1] + 1 : pasos.length) : (toca.length ? toca[0] : 0);
      pasos.splice(i, 0, { f: Object.assign({}, e.flecha, { de: sale ? e.caja : e.id, a: sale ? e.id : e.caja }), e });
    }
    return pasos;
  }

  function secuencia(m, L) {
    m = alPasoDeEnMedio(m);
    const pasos = pasosSecuencia(m), fuera = pasos.filter(p => p.e).map(p => p.e);
    // cada punto de fuera, un nodo: su bolita (o su icono) y quién está detrás
    L.m = Object.assign({}, m, { nodos: Object.assign(Object.create(null), m.nodos) });
    L.agregaNodos(fuera.map(e => [e.id, { id: e.id, nombre: e.quien, sub: '', chip: '', clases: new Set(['fuera', e.es]), lado_nombre: 'a' }]));
    (L.o === 'h' ? secuenciaH : secuenciaV)(m, L, pasos, fuera);
  }

  // Horizontal: una columna por actor, con su línea de vida, y cada mensaje a su altura.
  function secuenciaH(m, L, pasos, fuera) {
    const n = m.orden.length;
    // a la derecha de las columnas, el sitio de lo de fuera: su bolita y, encima, su nombre (455)
    const RX = fuera.length ? maxL(fuera.map(e => Math.max(L.nombreFuera(L.m.nodos[e.id])[1], 14) + 24)) : 0;
    const pasoX = (L.W - 32 - RX) / n;
    const pos = new Map(m.orden.map((a, i) => [a, 16 + pasoX * (i + .5)]));
    const y0 = 24 + L.alto + 32, paso = 60, H = y0 + paso * pasos.length + 16;
    for (const a of m.orden) {
      const x = pos.get(a), w = Math.min(pasoX - 16, L.medidaNodo(a, 120));
      L.fondo.push(`<line class="d-vida" x1="${fg(x)}" y1="${fg(24 + L.alto - 4)}" x2="${fg(x)}" y2="${fg(H - 8)}" data-de="${a}" data-a="${a}"/>`);
      L.nodo(a, new R(x - w / 2, 24, w, L.alto - 4));
    }
    const xf = L.W - 16 - RX + 8;          // la bolita, en el sitio de lo de fuera
    L.H = H;
    pasos.forEach(({ f, e }, i) => {
      const y = y0 + paso * i, w = L.anchoEtq(f), yEt = y - 8 - L.fe - 8;
      if (e) {                             // de la columna de su actor a su bolita (o de ella a la columna)
        L.nodo(e.id, new R(xf, y - 7, 14, 14));
        const x = pos.get(e.caja);
        L.flecha(f, e.sentido === 'salida' ? [[x + 4, y], [xf, y]] : [[xf, y], [x + 6, y]], false);
        L.ponEtiqueta(f, f.etiqueta, new R(x + 14, yEt, w, L.fe + 8), false);
        return;
      }
      const x1 = pos.get(f.de), x2 = pos.get(f.a), s = x2 > x1 ? 1 : -1;
      L.flecha(f, [[x1 + 4 * s, y], [x2 - 6 * s, y]], false);
      L.ponEtiqueta(f, f.etiqueta, new R(s === 1 ? x1 + 14 : x1 - 14 - w, yEt, w, L.fe + 8), f.clases.has('cursiva'));
      if (f.estado) {                      // un estado largo que no cabe fuera de la última columna se pone del otro lado de su línea
        const we = anchoTexto(`→ ${f.estado}`, L.fs), fuera = s === 1 ? x2 + 12 + we > L.W - 8 : x2 - 12 - we < 8;
        const lado = fuera ? -s : s;
        L.nodos.push(`<text class="d-sb d-estado" data-de="${f.de}" data-a="${f.a}" x="${fg(x2 + 12 * lado)}" y="${fg(y + 6 + L.fs)}" `
          + `font-size="${pf(L.fs)}" text-anchor="${lado === 1 ? 'start' : 'end'}">→ ${esc(f.estado)}</text>`);
      }
    });
    L.H = L.notas(H + 8) + 8;
  }

  // Vertical: los actores arriba, en dos columnas, y cada mensaje una fila «de → a» con su verbo debajo.
  function secuenciaV(m, L, pasos) {
    const cols = 2, w = (L.W - 32 - 16) / cols;
    m.orden.forEach((a, i) => L.nodo(a, new R(16 + (i % cols) * (w + 16), 16 + Math.floor(i / cols) * (L.alto + 8), w, L.alto - 4)));
    let y = 16 + Math.floor((m.orden.length + cols - 1) / cols) * (L.alto + 8) + 16;
    pasos.forEach(({ f, e }, i) => {
      const linea = `${L.m.nodos[f.de].nombre} → ${L.m.nodos[f.a].nombre}`, claude = f.clases.has('cursiva');
      if (anchoTexto(linea, L.fs) > L.W - 72) throw new Error_(`«${linea}» no cabe en la vertical`);
      const y1 = y + pyRound(16 * L.escala), y2 = y + pyRound(34 * L.escala);
      const clase = (claude ? 'd-cl' : 'd-etiqueta') + (f.color ? ` d-b-${f.color}` : '');
      // el estado, a la derecha de la etiqueta; si no cabe ahí, de la línea «de → a»; si tampoco, no cabe
      const we = f.estado ? anchoTexto(`→ ${f.estado}`, L.fs) : 0;
      const yEst = !f.estado ? y2 : anchoTexto(f.etiqueta, claude ? L.fc : L.fe) + we + 16 <= L.W - 72 ? y2
        : anchoTexto(linea, L.fs) + we + 16 <= L.W - 72 ? y1 : null;
      if (f.estado && yEst === null) throw new Error_(`«→ ${f.estado}» no cabe en la vertical`);
      L.etiquetas.push(`<g class="d-paso" data-de="${f.de}" data-a="${f.a}">`
        + `<text class="d-num d-etiqueta" x="16" y="${fg(y1)}" font-size="${pf(L.fe)}">${String(i + 1).padStart(2, '0')}</text>`
        + `<text class="d-sb" x="56" y="${fg(y1)}" font-size="${pf(L.fs)}">${esc(linea)}</text>`
        + `<text class="${clase}" x="56" y="${fg(y2)}" font-size="${pf(claude ? L.fc : L.fe)}">${esc(f.etiqueta)}</text>`
        + (f.estado ? `<text class="d-sb" x="${fg(L.W - 16)}" y="${fg(yEst)}" font-size="${pf(L.fs)}" text-anchor="end">→ ${esc(f.estado)}</text>` : '')
        + '</g>');
      if (e) {                             // su bolita (o su icono), al final de la fila y sin nombre: ya va en ella
        const nd = L.m.nodos[e.id];
        nd.nombre = '';
        L.nodo(e.id, new R(L.W - 16 - 14, y1 - 11, 14, 14));
        nd.nombre = e.quien;
      }
      y += pyRound(46 * L.escala);
    });
    L.H = L.notas(y + 8) + 8;
  }

  // ───────────────────────── maquetaciones: fases ─────────────────────────
  // Una línea de tiempo: un hito por fase, unidos en el orden de los datos.
  function fases(m, L) {
    m = alPasoDeEnMedio(m);
    (L.o === 'h' ? fasesH : fasesV)(m, L);
  }

  // Un hito: la caja que se pulsa (rc, también su sitio para el resaltado), su punto y sus textos, [clase, x, y, letra, texto].
  function hito(m, L, id, rc, cx, cy, textos, ancla = '') {
    const foco = m.nodos[id].clases.has('foco');
    L.poner('nodo', id, rc);
    L.cajas.set(id, rc);
    L.nodos.push(`<g data-nodo="${id}" class="d-nodo d-hito${foco ? ' foco' : ''}"><rect class="d-caja d-toque" x="${fg(rc.x)}" y="${fg(rc.y)}" `
      + `width="${fg(rc.w)}" height="${fg(rc.h)}" rx="6"/><circle class="d-punto" cx="${fg(cx)}" cy="${fg(cy)}" r="${foco ? 7 : 5}"/>`
      + textos.map(([clase, x, y, letra, t]) => `<text class="${clase}" x="${fg(x)}" y="${fg(y)}" font-size="${pf(letra)}"${ancla}>${esc(t)}</text>`).join('')
      + '</g>');
  }

  const union = (L, de, a, x1, y1, x2, y2) => L.flechas.push(
    `<line class="d-regla d-fase" x1="${fg(x1)}" y1="${fg(y1)}" x2="${fg(x2)}" y2="${fg(y2)}" data-de="${de}" data-a="${a}"/>`);

  // Vertical: una fila por fase, con su punto a la izquierda; cada una, del alto de sus líneas.
  function fasesV(m, L) {
    const alto = (L.plegadas ? L.alto0 : L.alto1) + 4;
    let y = 40, antes = null;                // la línea base del nombre de esta fase y la de la anterior
    for (const id of m.orden) {
      const nd = m.nodos[id];
      if (antes !== null) union(L, antes[0], id, 28, antes[1] + 9, 28, y - 9);
      const subs = nd.sub && !L.plegadas ? L.partir(nd.sub, L.W - 72, L.fs) : [];
      const h = alto + L.ps * Math.max(0, subs.length - 1);
      hito(m, L, id, new R(8, y - 26, L.W - 16, h), 28, y - 6, [['d-nn', 52, y, L.fn, nd.nombre]]
        .concat(subs.map((s, i) => ['d-sb', 52, y + L.pn + L.ps * i, L.fs, s])));
      antes = [id, y];
      y += h + 16;
    }
    L.H = L.notas(y - 20) + 8;
  }

  // Horizontal: los hitos en una línea, con sus textos encima y debajo, alternos, y centrados en su punto. La línea empieza
  // y acaba donde los textos del primero y del último caben enteros.
  function fasesH(m, L) {
    const ids = m.orden, n = ids.length;
    if (n < 2) throw new Error_('una sola fase no hace una línea en horizontal');
    const textos = w => ids.map(id => {
      const nd = m.nodos[id];
      try {
        return L.partir(nd.nombre, w, L.fn, K_NEGRITA).map(t => ['d-nn', L.fn, t, anchoTexto(t, L.fn, K_NEGRITA)])
          .concat((nd.sub && !L.plegadas ? L.partir(nd.sub, w, L.fs) : []).map(t => ['d-sb', L.fs, t, anchoTexto(t, L.fs)]));
      } catch (e) {
        if (!(e instanceof Error_)) throw e;
        throw new Error_(`no cabe en horizontal: ${n} fases dejan ${f0(w)} de ancho a cada una y «${nd.nombre}» pide más`);
      }
    });
    // con la línea más corta, cada fase tiene menos ancho y los textos de los extremos pueden partirse: hasta que no cambie
    let izq = 32, der = 32, paso, w, ts;
    for (;;) {
      paso = (L.W - izq - der) / (n - 1);
      w = Math.min(2 * paso - 24, L.W - 16);
      ts = textos(w);
      const margen = t => Math.max(32, Math.ceil(16 + maxL(t.map(x => x[3])) / 2));
      const a = Math.max(izq, margen(ts[0])), b = Math.max(der, margen(ts[n - 1]));
      if (a === izq && b === der) break;
      izq = a; der = b;
    }
    const yl = 16 + 20 + L.pn * (maxL(ts.filter((t, i) => i % 2 === 0).map(t => t.length)) - 1) + 24 + 14;   // la línea, bajo los textos de arriba
    ids.forEach((id, i) => {
      const alto = L.pn * (ts[i].length - 1), encima = i % 2 === 0, x = izq + paso * i;
      if (i) union(L, ids[i - 1], id, x - paso + 9, yl, x - 9, yl);
      const yt = encima ? yl - 24 - alto : yl + 40;
      const top = encima ? yt - 20 : yl - 14, bot = encima ? yl + 14 : yt + alto + 8;
      const x1 = Math.max(8, x - w / 2), x2 = Math.min(L.W - 8, x + w / 2);
      hito(m, L, id, new R(x1, top, x2 - x1, bot - top), x, yl,
        ts[i].map(([clase, letra, t], k) => [clase, x, yt + L.pn * k, letra, t]), ' text-anchor="middle"');
    });
    L.H = L.notas(maxL([...L.cajas.values()].map(c => c.b)) + 24) + 8;
  }

  // ───────────────────────── maquetaciones: por niveles (estados y proceso con carpetas o con puntos de fuera) ─────
  // Decisiones 435 a 483. 1, el esqueleto: las carpetas cerradas y sus carriles; 2, el contenido: cada carpeta abierta,
  // en su sitio, con sus cajas y sus flujos internos, colocados igual; 3, las uniones: los flujos de cada carril, hasta
  // sus cajas. Un carril es un par [de, a] de carpetas (o de cajas sueltas), el mismo objeto en todos los mapas; entre
  // dos carpetas abiertas se desdobla: un par por flujo.
  const en = (k, n) => k[0] === n || k[1] === n;
  // Map de dos claves: (n, k) → valor
  class Mapa2 {
    constructor() { this.m = new Map(); }
    de(n) { if (!this.m.has(n)) this.m.set(n, new Map()); return this.m.get(n); }
    set(n, k, v) { this.de(n).set(k, v); }
    get(n, k) { return this.de(n).get(k); }
    has(n, k) { return this.de(n).has(k); }
  }

  function combinaciones(xs, r) {
    const out = [];
    (function ir(i, cur) {
      if (cur.length === r) { out.push(cur); return; }
      for (let j = i; j < xs.length; j++) ir(j + 1, cur.concat([xs[j]]));
    })(0, []);
    return out;
  }

  // t en n líneas por sus espacios, con el corte más equilibrado; null si no tiene palabras para tantas.
  // (se pide muchas veces lo mismo, al probar variantes y vistas: se guarda)
  const partidos = new Map();
  function enLineas(t, n, fs, k = K_MONO) {
    if (n === 1) return [t];
    const clave = `${n}|${fs}|${k}|${t}`;
    if (!partidos.has(clave)) partidos.set(clave, cortar(t, n, fs, k));
    return partidos.get(clave);
  }
  function cortar(t, n, fs, k) {
    const pal = split(t);
    if (pal.length < n) return null;
    let mejor = null;
    for (const cortes of combinaciones(rango(1, pal.length), n - 1)) {
      const lin = zip([0].concat(cortes), cortes.concat([pal.length])).map(([a, b]) => pal.slice(a, b).join(' ').replace(/\s*·$/, ''));
      if (lin.slice(1).some(empiezaMal)) continue;
      const ancho = maxL(lin.map(x => anchoTexto(x, fs, k))) - 2 * fs * lin.slice(0, -1).filter(x => x.endsWith(',')).length;
      if (mejor === null || ancho < mejor[0]) mejor = [ancho, lin];
    }
    return mejor ? mejor[1] : null;
  }

  // El texto de un bloque cerrado en las menos líneas en que quepa en w; cada «\n» empieza una fila aparte.
  function lineasBloque(t, w, fs) {
    const out = [];
    for (const parte of t.split('\n')) {
      const lin = rango(1, split(parte).length + 1).map(n => () => enLineas(parte, n, fs, K_SANS)).reduce((hecho, prueba) => {
        if (hecho) return hecho;
        const l = prueba();
        return l && l.every(x => anchoTexto(x, fs, K_SANS) <= w) ? l : null;
      }, null);
      if (!lin) throw new Error_(`«${parte}» no cabe en ${f0(w)} de ancho: una palabra más corta`);
      out.push(...lin);
    }
    return out;
  }

  // Una etiqueta en n líneas: sus líneas, su ancho y su alto (null si no tiene palabras para tantas).
  function medidaEtiqueta(L, t, n) {
    const lin = enLineas(t, n, L.fe);
    return lin ? [lin, maxL(lin.map(x => anchoTexto(x, L.fe, K_MONO))) + 8, n * (L.fe + 3) + 5] : null;
  }

  // ── el grafo de carpetas, su orden y sus capas ──
  function grafoCarpetas(m) {
    const zd = new Map();
    m.zonas.forEach(([, ids], z) => ids.forEach(n => zd.set(n, z)));
    const anidado = m._pre !== undefined, pre = anidado ? m._pre : '_b';
    const corch = m.corchetes || {};
    const tiene = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
    const de = n => (zd.has(n) ? pre + zd.get(n) : tiene(corch, n) ? de(corch[n][1][0]) : n);
    const nodos = new Map();
    for (const n of m.orden) {
      const k = de(n);
      if (nodos.has(k)) continue;
      if (zd.has(n)) {
        const [nombre, ids] = m.zonas[zd.get(n)];
        const cuantas = `${ids.length} ${ids.length !== 1 ? 'pasos' : 'paso'}`;
        nodos.set(k, { id: k, nombre: nombre.toUpperCase(), sub: cuantas + ' ▸', clases: new Set(['bloque']), chip: '', bloque: zd.get(n),
          linea: lineaDeZona(m, ids), detalle: '', desc: (m.zona_desc && tiene(m.zona_desc, nombre) ? m.zona_desc[nombre] : ''), cuantas });
      } else nodos.set(k, m.nodos[n]);
    }
    const carriles = new Map(), porPar = new Map();
    const alCarril = (a, b, f) => {
      const t = a + '\u0000' + b;
      if (!porPar.has(t)) { porPar.set(t, [a, b]); carriles.set(porPar.get(t), []); }
      carriles.get(porPar.get(t)).push(f);
    };
    for (const f of m.flechas) {
      if (f.de === 'inicio') continue;
      const a = de(f.de), b = de(f.a);
      if (a !== b) alCarril(a, b, f);
    }
    // lo de fuera (decisión 447), solo en el primer nivel: cada punto, un nodo, con su carril a la carpeta de su caja
    const fuera = anidado ? [] : m.exterior || [];
    for (const e of fuera) {
      nodos.set(e.id, { id: e.id, nombre: e.quien, sub: '', clases: new Set(['fuera', e.es]), chip: '', sentido: e.sentido });
      if (e.sentido === 'entrada') alCarril(e.id, de(e.caja), e.flecha); else alCarril(de(e.caja), e.id, e.flecha);
    }
    const idsF = new Set(fuera.map(e => e.id));
    const orden = ordenCarpetas([...nodos.keys()].filter(n => !idsF.has(n)), new Map([...carriles].filter(([k]) => !idsF.has(k[0]) && !idsF.has(k[1]))));
    const porLejos = sortedKey(fuera, e => -orden.indexOf(de(e.caja)));
    const los = s => porLejos.filter(e => e.sentido === s).map(e => e.id);
    return [nodos, los('entrada').concat(orden, los('salida')), carriles];
  }

  function ordenCarpetas(ids, carriles) {
    const ida = [...carriles].filter(([, v]) => !v.every(esVuelta));
    const resto = ids.slice(), orden = [];
    const sigue = n => ida.some(([[a, b], v]) => b === n && orden.includes(a) && v.some(f => f.clases.has('flujo')));
    while (resto.length) {
      let libres = resto.filter(n => !ida.some(([[a, b]]) => b === n && resto.includes(a) && a !== n));
      const siguen = libres.filter(sigue);
      if (siguen.length) libres = siguen;
      const n = libres.length ? libres[0]
        : maxKey(resto, x => [suma(ida.filter(([[a, b]]) => b === x && orden.includes(a)).map(([, v]) => v.length)), -resto.indexOf(x)]);
      orden.push(n);
      resto.splice(resto.indexOf(n), 1);
    }
    return orden;
  }

  function capasCarpetas(orden, carriles) {
    const pos = new Map(orden.map((n, i) => [n, i])), capa = new Map();
    for (const n of orden) capa.set(n, maxL(carriles.filter(([a, b]) => b === n && pos.get(a) < pos.get(n)).map(([a]) => capa.get(a) + 1).concat([0])));
    return capa;
  }

  // El carril que agrega los flujos de a a b: su etiqueta, la de los datos o las de sus flujos; con varios, cuántos.
  function carrilDe(m, a, b, fs, W, fe) {
    const ets = [...new Set(fs.filter(f => f.etiqueta).map(f => f.etiqueta))];
    const desc = (m.carriles && m.carriles.get(a + '\u0000' + b)) || ets.join(' · ');
    let t = desc;
    if (fs.length > 1) {
      const cuantos = `${fs.length} flujos`, junto = `${desc} · ${cuantos}`;
      t = desc && anchoTexto(junto, fe, K_MONO) <= W * .4 ? junto : desc || cuantos;
    }
    const todas = cs => fs.every(f => cs.some(c => f.clases.has(c)));
    const clases = new Set();
    if (todas(['discontinua', 'previsto', 'vuelta'])) clases.add('discontinua');
    if (todas(['vuelta', 'claude'])) clases.add('vuelta');
    if (fs.some(f => f.clases.has('principal') || f.clases.has('flujo'))) clases.add('principal');
    const lineas = new Set(fs.map(f => f.linea || ''));
    return { de: a, a: b, etiqueta: t, clases, estado: '', cauce: '', color: '', linea: lineas.size === 1 ? [...lineas][0] : '',
      flujos: fs, sin_cuantos: t !== desc ? desc : '' };
  }

  // El nivel de cada carril de un pasillo: el más corto, el más cerca de las carpetas. tramos: carril → [desde, hasta].
  function nivelesPasillo(tramos) {
    const nivel = new Map(), ocupado = [];
    for (const [k, [a, b]] of sortedKey([...tramos], ([, [a, b]]) => [Math.abs(b - a), Math.min(a, b)])) {
      const lo = Math.min(a, b), hi = Math.max(a, b);
      let n = ocupado.findIndex(ts => ts.every(([t0, t1]) => hi <= t0 || t1 <= lo));
      if (n < 0) { n = ocupado.length; ocupado.push([]); }
      ocupado[n].push([lo, hi]);
      nivel.set(k, n);
    }
    return nivel;
  }

  // Dónde sale o entra cada carril en el lado de una carpeta, sin cruzarse. lados: Mapa2 (carpeta, lado) → [[carril,
  // hacia, lejos]], hacia -1 o 1; devuelve (carpeta, lado, carril) → 0..1.
  function puertosDe(lados) {
    const out = new Map();
    for (const [n, porLado] of lados.m) for (const [sd, ks] of porLado) {
      const orden = sortedKey(ks.filter(k => k[1] < 0), k => k[2]).concat(sortedKey(ks.filter(k => k[1] > 0), k => -k[2]));
      const donde = new Map();
      orden.forEach(([k], i) => donde.set(k, (i + 1) / (orden.length + 1)));
      out.set(n + '\u0000' + sd, donde);
    }
    return (n, sd, k) => out.get(n + '\u0000' + sd).get(k);
  }

  // Lo de dentro de la carpeta z: sus cajas y solo sus flujos internos; sus carpetas de dentro, como de primer nivel.
  function contenido(m, z) {
    const [nombre, ids] = m.zonas[z];
    const s = new Set(ids), dentroDe = (xs, t) => xs.every(x => t.has(x));
    const hijas = (m.subzonas || []).filter(([, xs]) => dentroDe(xs, s));
    const primeras = hijas.filter(h => !hijas.some(o => new Set(h[1]).size < new Set(o[1]).size && dentroDe(h[1], new Set(o[1]))));
    const aZona = new Set(Object.entries(m.corchetes || {}).filter(([, [nz, xs]]) => nz !== nombre && dentroDe(xs, s)).map(([c]) => c));
    const nodos = Object.create(null);
    for (const n of ids) nodos[n] = m.nodos[n];
    return Object.assign({}, m, { nodos, orden: m.orden.filter(n => s.has(n)), flechas: m.flechas.filter(f => s.has(f.de) && (s.has(f.a) || aZona.has(f.a))),
      zonas: primeras, subzonas: hijas.filter(h => !primeras.includes(h)), carriles: null, _pre: `_c${z}_` });
  }

  const entraDeFuera = (m, caja) => (m.exterior || []).some(e => e.sentido === 'entrada' && e.caja === caja);
  const finDePestana = (L, nombre) => anchoTexto(nombre, L.fz, K_MONO) + len(nombre) * L.fz * .06 + 26;
  const nombreDeZona = (m, zid) => (m.zona_nombre && Object.prototype.hasOwnProperty.call(m.zona_nombre, zid) ? m.zona_nombre[zid] : zid);

  // ── el esqueleto: se prueban huecos y variantes, y se queda lo que menos se cruza y menos crece ──
  function esqueleto(m, o, cajas, forma, abiertas) {
    let mejor = null, error = null, variante = 0, nVar = 1;
    const zona = zonaDeCada(m);
    while (variante < nVar) {
      let extra = o === 'h' ? m._extra_h || 0 : 0, L = null;     // en horizontal, los huecos de la cerrada (483)
      for (;;) {
        try {
          L = unEsqueleto(m, o, cajas, forma, extra, abiertas, variante);
        } catch (e) {
          if (!(e instanceof Error_)) throw e;
          if (e.message.includes('no hay sitio para la etiqueta') && extra <= 120) { extra += 12; continue; }
          error = e;
        }
        break;
      }
      if (L !== null) {
        L.extra = extra;
        if (variante === 0 && o === 'v') nVar = L.n_variantes || 1;
        L.abiertas = abiertas;
        const md = cruces(L);
        const nota = [pisaPestanas(L) + recorrenDentro(L, m, zona), md.cruces + toques(L), md.compartido > 40, L.desreparto || 0, md.compartido, extra, L.H, L.W];
        if (mejor === null || cmp(nota, mejor[0]) < 0) mejor = [nota, L];
      }
      variante += 1;
    }
    if (mejor === null) throw error;
    const L = mejor[1];
    L.m0 = m;                            // lo concretado, para verificar lo que se ve de ello
    return L;
  }

  // Cuántas veces un codo de una flecha cae sobre otra de otro origen y otro destino: se leen como una sola (449).
  function toques(L) {
    const cam = L.caminos.filter(([f]) => f.de !== 'inicio');
    let n = 0;
    for (const [f, p] of cam) for (const [g, q] of cam) {
      if (g === f || f.de === g.de || f.a === g.a) continue;
      for (const [x, y] of p.slice(1, -1)) for (const [a, b] of pares(q)) {
        if (Math.min(a[0], b[0]) - 2 <= x && x <= Math.max(a[0], b[0]) + 2 && Math.min(a[1], b[1]) - 2 <= y && y <= Math.max(a[1], b[1]) + 2) n += 1;
      }
    }
    return n;
  }

  // Cuántos tramos de flecha pisan la pestaña de una carpeta abierta (que no se mueve: 483).
  function pisaPestanas(L) {
    const tramos = L.caminos.flatMap(([, p]) => pares(p).map(([a, b]) => segRect(a, b, 3)));
    let n = 0;
    for (const zid of L.fijas) {
      const rc = L.marcos.get(zid);
      const pest = new R(rc.x - 2, rc.y, finDePestana(L, nombreDeZona(L.m, zid)), 24);
      n += tramos.filter(t => t.corta(pest)).length;
    }
    return n;
  }

  function zonaDeCada(m) {
    const zona = new Map();
    m.zonas.forEach(([, ids], z) => ids.forEach(n => zona.set(n, z)));
    return zona;
  }

  // De un camino que empieza dentro de r: los tramos que recorre dentro hasta salir (el último, hasta el borde).
  function tramoDentro(p, r) {
    const out = [];
    for (const [a, b] of pares(p)) {
      out.push([a, b]);
      if (!(r.x + 1 < b[0] && b[0] < r.r - 1 && r.y + 1 < b[1] && b[1] < r.b - 1)) return out;
    }
    return out;
  }

  // Lo que sale de una caja de una carpeta abierta hacia fuera de ella: [flecha, sus tramos dentro, la zona].
  function salenDeAbierta(L, m, zona) {
    const out = [];
    for (const [f, p] of L.caminos) {
      const z = zona.get(f.de);
      if (z === undefined || !L.abiertas.includes(z) || m.zonas[z][1].includes(f.a) || f.a.startsWith('_c') || p.length < 2) continue;
      const r = L.marcos.get(L.zid(m.zonas[z][0]));
      if (r) out.push([f, tramoDentro(p, new R(r.x, r.y + 22, r.w, r.h - 22)), m.zonas[z][0]]);
    }
    return out;
  }
  const recorrenDentro = (L, m, zona) => salenDeAbierta(L, m, zona).filter(([, td]) => td.length > 1).length;

  // Decisión 449: lo que sale de una caja hacia fuera de su carpeta la deja nada más salir. Si no, fallo de la skill.
  function saleCuantoAntes(L, m, zona) {
    for (const [f, td, nombre] of salenDeAbierta(L, m, zona)) {
      if (td.length === 2 && Math.abs(td[0][0][0] - td[0][1][0]) < 1 && Math.abs(td[0][0][1] - td[0][1][1]) <= 24 + 1) {
        const s = segRect(td[1][0], td[1][1], 1);
        if (![...L.cajas.values()].some(c => s.corta(new R(c.x + 2, c.y + 2, c.w - 4, c.h - 4)))) continue;
      }
      if (td.length > 1) throw new Error_(`fallo de la skill: la flecha «${f.etiqueta || `${f.de} > ${f.a}`}» recorre por dentro su carpeta «${nombre}» más de lo justo para salir (decisión 449)`);
    }
  }

  function unEsqueleto(m, o, cajas, forma, extra, abiertas, variante) {
    const [nodos, orden] = grafoCarpetas(m);
    const nodosL = Object.create(null);
    for (const n of orden) nodosL[n] = nodos.get(n);
    const mm = Object.assign({}, m, { nodos: nodosL, orden, zonas: [], subzonas: [], flechas: [], notas: [], recorrido: [], corchetes: {}, vuelven: [] });
    const L = new Lienzo(mm, o, cajas, forma);
    // las cajas de dentro, con su chip y lo nuevo, como en el diagrama entero; las carpetas cerradas, sin chip
    const Lc = new Lienzo(Object.assign({}, mm, { nodos: m.nodos, orden: m.orden }), o, cajas, forma);
    L.alto_b = L.alto;
    L.chips = Lc.chips; L.alto0 = Lc.alto0; L.alto1 = Lc.alto1; L.alto = Lc.alto; L.nuevos = Lc.nuevos;
    L.partir_nombres = true;
    L.subzonas = new Set((m.subzonas || []).map(([nombre]) => nombre));
    L.color_zona = new Map(m.zonas.concat(m.subzonas || []).map(([nombre, ids]) => [nombre, lineaDeZona(m, ids)]));
    L.fz = L.ft;                         // la pestaña de una carpeta abierta, como la de la cerrada: solo se abre
    const sitios = [], zd = zonaDeCada(m);
    // el punto de inicio, junto a lo primero: en vertical, encima; en horizontal, a la izquierda (483). Si a esa caja le
    // llega una entrada de fuera, esa entrada es el inicio
    const ini = m.flechas.find(f => f.de === 'inicio' && f.a in m.nodos && !entraDeFuera(m, f.a));
    let nIni = ini ? (zd.has(ini.a) ? `_b${zd.get(ini.a)}` : ini.a) : null;
    const primero = orden.find(n => !(m.exterior || []).some(e => e.id === n));
    if (nIni !== primero) nIni = null;
    const Y = 24 + (nIni !== null && o === 'v' ? 40 : 0);
    let X = 16 + (nIni !== null && o === 'h' ? 36 : 0);
    let xDecimal = false;                // ¿es X un decimal en Python? (para escribir el ancho como él: «1200.0»)
    if (o === 'h') {                     // centrada con las carpetas cerradas; abrir una crece hacia la derecha (483)
      if (m._x_h) [X, xDecimal] = m._x_h;
      else {
        const centro = (L.W - colocar(L, m, o, 0, Y, null, extra, [], [], false, variante).w) / 2;
        if (centro > X) { X = centro; xDecimal = true; }
      }
      L.X0 = [X, xDecimal];
    }
    const { w, h, decimal } = colocar(L, m, o, X, Y, o === 'v' ? L.W - 32 : null, extra, abiertas, sitios, true, variante);
    if (o === 'h') {
      if (X + w + 16 > L.W) { L.W = X + w + 16; L.decimalW = xDecimal || decimal; }
      L.scroll = L.W > ANCHO.h;
    }
    L.H = Y + h + (o === 'v' ? 24 : 16);
    if (nIni !== null) ponerInicio(L, m, o, ini, nIni);
    // cada etiqueta, junto a su carril, en una línea o en las que pida (440), lo más cerca de su salida (446); en
    // tres, solo si en menos queda lejos; y a más de 14 de su línea, solo si no hay otro sitio
    for (const [f, pts, cands] of sitios) {
      const todos = [];
      cands.forEach(([med, cs], i) => cs.concat(sitiosEtiqueta(pts, med[1], med[2])).forEach((c, j) => {
        todos.push([[f.de_fuera && j < cs.length ? -1 : Math.floor(aLoLargo(pts, c) / 40) + (med[0].length > 2 ? 6 : 0) + (separada(pts, c) ? 100 : 0), i, j], med, c]);
      }));
      const sitio = sortedKey(todos, t => t[0]).find(([, , c]) => L.libre(c));
      if (!sitio) throw new Error_(`fallo de la skill: no hay sitio para la etiqueta «${f.etiqueta}» junto a su carril`);
      ponerEtiqueta(L, f, sitio[1][0], sitio[2]);
    }
    L.acabar();
    return L;
  }

  // El punto de inicio y su flecha: hasta su caja, si se ve (entra por el borde de su carpeta), o hasta su carpeta cerrada.
  function ponerInicio(L, m, o, ini, n) {
    const t = ini.a;
    let c, borde, finPest, yFin;
    if (L.cajas.has(t)) {
      c = L.cajas.get(t);
      const z = m.zonas.find(([, ids]) => ids.includes(t));
      const zid = z ? L.zid(z[0]) : null, rc = zid ? L.marcos.get(zid) : undefined;
      if (rc) { finPest = rc.x - 2 + anchoTexto(nombreDeZona(m, zid), L.fz, K_MONO) + len(nombreDeZona(m, zid)) * L.fz * .06 + 26; borde = rc; }
      else { finPest = c.x; borde = c; }
      yFin = c.y;
    } else {
      c = borde = L.cajas.get(n);
      const [, x1, T] = L.pestanas.get(n);
      finPest = x1;
      yFin = c.y + T;
    }
    if (o === 'v') {
      const x = Math.min(Math.max(c.cx, finPest + 12), c.r - 12), y0 = borde.y - 28;
      L.fondo.push(`<circle class="d-ini" cx="${fg(x)}" cy="${fg(y0)}" r="6"/>`);
      L.flecha(ini, [[x, y0 + 6], [x, yFin - 2]]);
    } else {
      const y = c.cy, x0 = borde.x - 28;
      L.fondo.push(`<circle class="d-ini" cx="${fg(x0)}" cy="${fg(y)}" r="6"/>`);
      L.flecha(ini, [[x0 + 6, y], [c.x - 2, y]]);
    }
  }

  // Lo andado por la flecha desde su origen hasta su punto más cercano a c.
  function aLoLargo(pts, c) {
    let mejor = null, andado = 0;
    for (const [a, b] of pares(pts)) {
      const lg = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]);
      const t = !lg ? 0 : Math.max(0, Math.min(1, ((c.cx - a[0]) * (b[0] - a[0]) + (c.cy - a[1]) * (b[1] - a[1])) / (lg * lg)));
      const px = a[0] + (b[0] - a[0]) * t, py = a[1] + (b[1] - a[1]) * t;
      const d = Math.max(c.x - px, 0, px - c.r) + Math.max(c.y - py, 0, py - c.b);
      if (mejor === null || d < mejor[0] - .5) mejor = [d, andado + lg * t];
      andado += lg;
    }
    return mejor ? mejor[1] : 0;
  }

  // ¿c queda a más de 14 de la línea de su flecha?
  function separada(pts, c) {
    for (let i = 0; i + 1 < pts.length; i++) {
      const a = pts[i], b = pts[i + 1];
      const dx = Math.max(0, c.x - Math.max(a[0], b[0]), Math.min(a[0], b[0]) - c.r), dy = Math.max(0, c.y - Math.max(a[1], b[1]), Math.min(a[1], b[1]) - c.b);
      if (dx * dx + dy * dy <= 196) return false;
    }
    return true;
  }

  function ponerEtiqueta(L, f, lin, c) {
    L.obst.push(c.mas(6));
    L.rotulos.push([f, c]);
    const cl = 'd-etiqueta' + (f.color ? ` d-b-${f.color}` : '');
    const txt = lin.map((t, i) => `<text class="${cl}" x="${fg(c.x + 4)}" y="${f1(c.y + 4 + L.fe * .86 + i * (L.fe + 3))}" font-size="${pf(L.fe)}">${esc(t)}</text>`).join('');
    L.etiquetas.push(`<g class="d-et" data-de="${f.de}" data-a="${f.a}"><rect class="d-mascara" x="${fg(c.x)}" y="${fg(c.y)}" width="${fg(c.w)}" height="${fg(c.h)}" rx="2"/>${txt}</g>`);
  }

  // sin puntos repetidos ni de paso en una recta
  function limpio(pts) {
    const q = pts.filter((p, i) => i === 0 || !mismoPunto(p, pts[i - 1]));
    return q.filter((p, i) => i === 0 || i === q.length - 1 || !((q[i - 1][0] === p[0] && p[0] === q[i + 1][0]) || (q[i - 1][1] === p[1] && p[1] === q[i + 1][1])));
  }

  // Lo que ocupa lo de dentro de una carpeta, sin dibujarlo: se pide muchas veces (al probar lados, variantes y vistas)
  // y solo depende del contenido, de las medidas del lienzo y del ancho: se guarda con el modelo de la figura.
  function medirDentro(L, d, w, extra) {
    const abiertas = d.zonas.map((_, i) => i);
    const guardadas = L.m._medidas, clave = [L.o, L.variante, L.W > ANCHO.v, d._ruta, w, extra].join('|');
    const guardada = guardadas.get(clave);
    if (guardada) {
      guardada.hechos.forEach(f => L.hace(f));
      return guardada.medida;
    }
    const desde = L.hechos.length;
    const medida = colocar(L, d, L.o, 0, 0, w, extra, abiertas, [], false);
    guardadas.set(clave, { medida, hechos: L.hechos.slice(desde) });
    return medida;
  }

  // Coloca en L, desde (X, Y), las carpetas de m (y lo que no va en ninguna) y sus carriles; en vertical, una por fila, en
  // el ancho W; en horizontal, una columna por capa. Lo que va a la siguiente, recto (o con un escalón); lo que se salta
  // filas o columnas, por un pasillo. Con carpetas abiertas, lo de dentro colocado igual y sus uniones, caja a caja. Sin
  // «dibuja», solo mide. Devuelve { w, h, cs: dónde quedó cada cosa, decimal: si w es un decimal en Python }.
  function colocar(L, m, o, X, Y, W, extra, abiertas, sitios, dibuja = true, variante = 0) {
    const v_ = o === 'v', anidado = m._pre !== undefined;
    let [nodos, orden, carriles] = grafoCarpetas(m);
    L.hace(l => l.agregaNodos(nodos));
    const nd = n => nodos.get(n);
    let pos = new Map(orden.map((n, i) => [n, i]));
    const esFuera = n => nd(n).clases.has('fuera'), blq = n => nd(n).clases.has('bloque'), esDec = n => nd(n).clases.has('dec');
    const conFlujo = k => carriles.get(k).some(f => f.clases.has('flujo'));
    const BOLA = 14, G = v_ ? 24 : 40;
    const TAB = 22, PAD = 16, PAS = 22, CH = 10, MBC = 16;
    // lo de fuera (447, 451): su bolita junto a la caja o la carpeta con que se une, por su lado libre, con una flecha corta
    const fueraIds = orden.filter(esFuera);
    const kF = new Map(fueraIds.map(n => [n, [...carriles.keys()].find(k => en(k, n))]));
    const uF = new Map([...kF].map(([n, k]) => [n, k[0] === n ? k[1] : k[0]]));
    const carrF = new Set(kF.values());
    const capa = capasCarpetas(orden.filter(n => !kF.has(n)), [...carriles.keys()].filter(k => !carrF.has(k)));
    for (const [n, u] of uF) capa.set(n, capa.get(u));
    const entF = fueraIds.filter(n => nd(n).sentido === 'entrada'), salF = fueraIds.filter(n => nd(n).sentido === 'salida');
    for (const n of fueraIds) nd(n).lado_nombre = v_ ? 'a' : 'd';
    const anchoF = n => (nd(n).nombre ? L.nombreFuera(nd(n))[1] + 8 : 0);
    const altoF = n => (nd(n).nombre ? L.nombreFuera(nd(n))[0].length * pyRound((L.fe + 1) * 1.3) : 0);
    const etqF = n => {                  // la etiqueta de su flecha, en dos líneas si puede: [ancho, alto]
      const t = carriles.get(kF.get(n))[0].etiqueta || '';
      const med = t ? medidaEtiqueta(L, t, 2) || medidaEtiqueta(L, t, 1) : null;
      return med ? [med[1], med[2]] : [0, 0];
    };
    const fls = new Map([...carriles].map(([k, v]) => [k, carrilDe(m, k[0], k[1], v, ANCHO[o], L.fe)]));
    const sinPunta = k => fls.set(k, Object.assign({}, fls.get(k), { clases: new Set([...fls.get(k).clases, 'sin-punta']) }));
    const dentro = new Map();
    for (const n of orden) {
      if (!blq(n) || !abiertas.includes(nd(n).bloque)) continue;
      const d = contenido(m, nd(n).bloque);
      d._ruta = `${m._ruta || ''}/${nd(n).bloque}`;
      dentro.set(n, d);
    }
    const todasDe = n => dentro.get(n).zonas.map((_, i) => i);
    const nombreZ = n => m.zonas[nd(n).bloque][0];
    // los canales de fuera que podría pedir cada carpeta al abrirse (449): su sitio, ya con todas cerradas
    const pot = (n, pred = () => true) => (blq(n) ? suma([...carriles].filter(([k]) => en(k, n) && pred(k) && !carrF.has(k)).map(([, v]) => v.length)) : 0);
    const objetivoCaja = n => { const k = kF.get(n), f = carriles.get(k)[0]; return k[0] === n ? f.a : f.de; };
    // (469) la entrada de fuera que arranca la figura: lo primero, encima de su caja (en horizontal, a su izquierda)
    const primera = orden.find(n => !esFuera(n));
    const arranque = primera === undefined ? [] : entF.filter(n => uF.get(n) === primera && objetivoCaja(n) === primera && !blq(primera)
      && ![...carriles.keys()].some(k => k[1] === primera && !esFuera(k[0]))).slice(0, 1);
    for (const n of arranque) nd(n).lado_nombre = 'a';
    const gIni = arranque.length && !v_ ? Math.max(G, etqF(arranque[0])[0] + 16) : G;
    const iniD = !arranque.length ? 0 : v_ ? altoF(arranque[0]) + BOLA + G : Math.max(BOLA, anchoF(arranque[0])) + gIni + 8;

    // Las salidas laterales de las decisiones (452): a la que solo llegan decisiones, fuera del flujo, y de la que no
    // sale nada. caja → la primera decisión que llega a ella.
    const laterales = () => {
      const out = new Map(), ks = [...carriles.keys()];
      for (const n of orden) {
        if (blq(n) || esFuera(n) || esDec(n)) continue;
        const ent = ks.filter(k => k[1] === n);
        if (!ent.length || ks.some(k => k[0] === n && !esFuera(k[1]))) continue;
        if (ent.every(k => !blq(k[0]) && !esFuera(k[0]) && esDec(k[0]) && !conFlujo(k))) out.set(n, minKey(ent.map(k => k[0]), x => orden.indexOf(x)));
      }
      return out;
    };
    // En la vertical ancha (454): con flujo, lo que no está en él y cuelga de una de sus decisiones va a su lado.
    const ramasDelFlujo = () => {
      const ks = [...carriles.keys()], delFlujo = ks.filter(conFlujo);
      if (!delFlujo.length) return laterales();
      const principal = new Set(delFlujo.flat()), out = new Map();
      for (const n of orden) {
        if (principal.has(n) || blq(n) || esFuera(n)) continue;
        const vistos = new Set([n]), pila = [n];
        let ancla = null;
        while (pila.length && ancla === null) {      // hacia atrás, por la rama, hasta el flujo
          const x = pila.shift();
          for (const k of ks) {
            if (k[1] !== x || esFuera(k[0]) || blq(k[0]) || vistos.has(k[0])) continue;
            if (principal.has(k[0])) { ancla = esDec(k[0]) ? k[0] : null; break; }
            vistos.add(k[0]);
            pila.push(k[0]);
          }
        }
        if (ancla !== null) out.set(n, ancla);
      }
      return out;
    };

    const T = n => (dentro.has(n) ? TAB : blq(n) ? L.tabBloque(nd(n).nombre)[1] : 0);
    const pasoB = pyRound(L.fn * 1.35);
    const medido = new Map();
    const U = [...dentro.keys()], abierta = n => dentro.has(n);
    const canales = new Mapa2();         // (carpeta abierta, carril) → [lado, j]: su canal, por fuera, junto a su borde (449)
    const frente = new Mapa2();          // (carpeta, carril) → la caja de dentro que le queda de frente: entra recto (483)
    const puerto = new Mapa2(), ruta = new Map(), sitioDe = new Map(), nfuera = new Map();
    const nf = (n, sd) => (nfuera.has(n) ? nfuera.get(n)[sd] : 0);
    const ambas = k => k.desdoblado === true;        // entre dos abiertas: cada flujo, de caja a caja (445)
    const cs = new Map();
    const finPestana = n => 10 + anchoTexto(nombreZ(n), L.fz, K_MONO) + len(nombreZ(n)) * L.fz * .06 + 40;

    // ¿La caja b de la abierta n ve de frente el borde de «lado» (a: arriba, b: abajo, i: izquierda, d: derecha)?
    const deFrente = (n, b, lado, w = null, medio = false) => {
      const rel = medirDentro(L, dentro.get(n), w, extra).cs;
      const B = rel.get(b);
      if (!B) return false;
      const otras = [...rel].filter(([c]) => c !== b).map(([, r]) => r);
      if (lado === 'i' || lado === 'd') return !otras.some(r => r.y < B.cy && B.cy < r.b && (lado === 'i' ? r.r <= B.x + 1 : r.x >= B.r - 1));
      const todas = [...rel.values()];
      let c = medio ? (minL(todas.map(r => r.x)) + maxL(todas.map(r => r.r))) / 2 : B.cx;
      if (lado === 'a') c = Math.max(c, finPestana(n) - PAD);
      return B.x + 12 <= c && c <= B.r - 12 && !otras.some(r => r.x < c && c < r.r && (lado === 'a' ? r.b <= B.y + 1 : r.y >= B.b - 1));
    };

    const corch = m.corchetes || {};
    const esCorch = b => Object.prototype.hasOwnProperty.call(corch, b);
    // la caja de dentro de n; una flecha a la zona de n, n: llega a su carpeta; a una zona de dentro, a la suya (420)
    const deDentro = (n, b) => {
      if (!esCorch(b)) return b;
      if (corch[b][0] === nombreZ(n)) return n;
      return dentro.get(n)._pre + dentro.get(n).zonas.findIndex(([nz]) => nz === corch[b][0]);
    };
    const extremo = (n, k, f) => deDentro(n, k[0] === n ? f.de : f.a);
    const suya = (n, b) => { const z = dentro.get(n).zonas.findIndex(([, ids]) => ids.includes(b)); return z >= 0 ? dentro.get(n)._pre + z : b; };
    const cajaDe = (n, b) => (L.cajas.has(b) ? L.cajas.get(b) : L.marcos.get(L.zid(dentro.get(n).zonas[Number(b.slice(dentro.get(n)._pre.length))][0])));
    const aElla = (n, k) => k[1] === n && carriles.get(k).every(f => deDentro(n, f.a) === n);   // todos, a la carpeta

    if (U.length > 1) {                  // entre dos abiertas, el carril se desdobla en sus flujos (445)
      const nuevos = new Map();
      for (const [k, v] of carriles) {
        if (!abierta(k[0]) || !abierta(k[1])) { nuevos.set(k, v); continue; }
        fls.delete(k);
        for (const f of v) {
          const kf = [k[0], k[1]];
          kf.desdoblado = true;
          nuevos.set(kf, [f]);
          fls.set(kf, Object.assign({}, f, { de: deDentro(k[0], f.de), a: deDentro(k[1], f.a), etiqueta: f.etiqueta || '', sin_cuantos: '' }));
        }
      }
      carriles = nuevos;
    }

    const ponerCanales = (n, ladosN, prio) => {   // cada carril de la abierta n, su canal: el 0, el de más fuera
      const suyos = [...ladosN].filter(([k]) => !aElla(n, k));
      nfuera.set(n, {});
      for (const sd of ['i', 'd']) {
        const ks = sortedKey(suyos.filter(([, v]) => v === sd).map(([k]) => k), prio);
        ks.forEach((k, j) => canales.set(n, k, [sd, j]));
        nfuera.get(n)[sd] = ks.length;
      }
      for (const [k] of suyos) if (k[1] === n) sinPunta(k);     // el carril acaba en su borde; la punta, en la caja
    };
    // [carril, flujo, caja de dentro, lado de su canal: «f», de frente]
    const flujosDe = n => {
      const out = [];
      for (const [k, [sd]] of canales.de(n)) for (const f of carriles.get(k)) { const b = extremo(n, k, f); if (b !== n) out.push([k, f, b, sd]); }
      for (const [k, b] of frente.de(n)) out.push([k, carriles.get(k)[0], b, 'f']);
      return out;
    };
    const ladoDe = (n, k) => (frente.has(n, k) ? 'f' : canales.get(n, k)[0]);

    const medir = (n, w = null) => {     // lo de dentro de una carpeta abierta (con el primer ancho que se le pide)
      if (!medido.has(n)) medido.set(n, medirDentro(L, dentro.get(n), w, extra));
      return medido.get(n);
    };
    // Las cajas que no ven su canal de lado: salen por encima, cada una a su altura ((caja, lado) → nivel); en horizontal,
    // lo que sale (porFuera) deja la carpeta por arriba o por abajo ((caja, lado) → [arriba o abajo, nivel]: 449).
    const corridas = (n, w, porFuera = false) => {
      const out = new Map();
      if (!abierta(n)) return out;
      const rel = medir(n, w).cs, tapadas = new Map();
      for (const [k, , b0, sd] of flujosDe(n)) {
        if (sd === 'f' || (!v_ && k[0] === n) !== porFuera) continue;
        const b = rel.has(b0) ? b0 : suya(n, b0);
        const B = rel.get(b);
        if ([...rel].some(([c, r]) => c !== b && r.y < B.b && r.b > B.y && (sd === 'd' ? r.x >= B.r : r.r <= B.x))) {
          tapadas.set(b + '|' + sd, [b, sd, Math.abs((sd === 'd' ? maxL([...rel.values()].map(r => r.r)) : 0) - B.cx)]);
        }
      }
      const ordenT = sortedKey([...tapadas.values()], t => t[2]);
      if (!porFuera) { ordenT.forEach(([b, sd], i) => out.set(b + '|' + sd, i)); return out; }
      const todas = [...rel.values()];
      const medioY = (minL(todas.map(r => r.y)) + maxL(todas.map(r => r.b))) / 2;
      const pest = finPestana(n) - PAD;  // bajo la pestaña no se sube: se cruzaría su nombre
      const abajoDe = b => rel.get(b).cy > medioY + 1 || rel.get(b).r - 12 < pest;
      for (const ld of ['a', 'b']) ordenT.filter(([b]) => abajoDe(b) === (ld === 'b')).forEach(([b, sd], i) => out.set(b + '|' + sd, [ld, i]));
      return out;
    };

    const aMedida1 = n => {              // una caja, a la medida de lo que dice: su nombre en una línea, su detalle en dos
      const d = nd(n);
      let w = anchoTexto(d.nombre, L.fn, K_NEGRITA) + L.pad + (d.clases.has('fin') ? 24 : 0);
      if (d.sub) w = Math.max(w, maxL((enLineas(d.sub, 2, L.fs) || [d.sub]).map(x => anchoTexto(x, L.fs, K_MONO))) + L.pad);
      return w + (esDec(n) ? 36 : 0);
    };
    const sueltas = orden.filter(n => !blq(n));
    const anchoCajas = sueltas.length ? maxL(sueltas.map(n => (esFuera(n) ? BOLA : aMedida1(n)))) : 0;
    const estrecha = n => {              // lo más estrecha que puede ir una caja: su nombre y su detalle, en dos líneas (452)
      const d = nd(n), dec = esDec(n) ? 36 : 0;
      for (let w = Math.trunc(aMedida1(n)); w > 60; w -= 4) {
        try {
          L.partir(d.nombre, w - 28 - dec, L.fn, K_NEGRITA);
          if (d.sub) L.partir(d.sub, w - 36 - dec, L.fs, K_MONO);
        } catch (e) {
          if (!(e instanceof Error_)) throw e;
          return w + 4;
        }
      }
      return 64;
    };
    const sitioCorridas = cor => (cor.size ? CH * cor.size + 4 : 0);
    const alto = (n, w) => {
      const d = nd(n);
      if (abierta(n)) {
        const wi = v_ ? w - 2 * PAD : null;
        return TAB + PAD + sitioCorridas(corridas(n, wi)) + medir(n, wi).h + PAD;
      }
      if (esFuera(n)) return BOLA;
      if (!blq(n)) {                     // con el nombre y el detalle en dos líneas, lo que pidan (452)
        const mg = 16 + (L.croqueta ? 12 : 0);
        let nn, ns;
        try {
          nn = L.partir(d.nombre, w - mg, L.fn, K_NEGRITA).length;
          ns = d.sub ? L.partir(d.sub, w - mg - 8, L.fs, K_MONO).length : 0;
        } catch (e) {
          if (!(e instanceof Error_)) throw e;
          return L.alto;
        }
        return Math.max(L.alto, pyRound(L.fn + L.pnn * (nn - 1) + (ns ? L.pn + L.ps * (ns - 1) : 0) + 22));
      }
      d.sub = (d.desc ? d.desc + '\n' : '') + d.cuantas + ' ▸';     // la cerrada dice qué hace y cuántas cajas lleva
      return L.alto_b + (lineasBloque(d.sub, w - 24, L.fn).length - 1) * pasoB + T(n);
    };
    const ponerN = (n, rc) => {
      cs.set(n, rc);
      if (!dibuja) return;
      if (!abierta(n)) { L.nodo(n, rc); return; }
      L.zona(rc, nombreZ(n));
      const zid = L.nombres_zona[L.nombres_zona.length - 1][6];
      L.fijas.add(zid);                  // su pestaña, a la izquierda, como cerrada (483)
      if (!anidado) L.bloque_zona.set(zid, nd(n).bloque);       // una de primer nivel: su nombre la cierra sola (445)
      L.segs.push([[rc.x, rc.y + TAB], [rc.r, rc.y + TAB]]);    // el techo de su cuerpo: ninguna etiqueta encima
      const wi = v_ ? rc.w - 2 * PAD : null;
      const wd = medir(n, wi).w, xi = rc.x + PAD;
      colocar(L, dentro.get(n), o, v_ ? xi : xi + (rc.w - 2 * PAD - wd) / 2, rc.y + TAB + PAD + sitioCorridas(corridas(n, wi)), wi, extra, todasDe(n), sitios, true);
    };
    const techo = (n, x) => {            // lo alto de una carpeta en x: su pestaña o, fuera de ella, su cuerpo
      if (abierta(n)) return cs.get(n).y + TAB;
      const p = L.pestanas.get(n);
      return cs.get(n).y + (!p || (p[0] <= x && x <= p[1]) ? 0 : p[2]);
    };
    const chx = (n, k) => {              // la x del canal de un carril en la abierta n
      const [sd, j] = canales.get(n, k), c = cs.get(n), borde = q => (sd === 'i' ? q.x : q.r);
      // (el mismo carril, que baja por el canal de la de encima: sigue por su misma recta)
      for (const u of U) {
        if (u !== n && (pos.has(u) ? pos.get(u) : 0) < (pos.has(n) ? pos.get(n) : 0) && Math.abs(borde(cs.get(u)) - borde(c)) < 1
          && canales.has(u, k) && canales.get(u, k)[0] === sd) return chx(u, k);
      }
      return sd === 'd' ? c.r + MBC + CH * (nf(n, 'd') - 1 - j) : c.x - MBC - CH * (nf(n, 'i') - 1 - j);
    };

    // su llegada de frente, en la misma recta que otra flecha: se leerían como una sola. Entra un poco a un lado
    const separarDeOtros = (pts, B) => {
      const n = pts.length;
      if (B === null || n < 3 || Math.abs(pts[n - 1][0] - pts[n - 2][0]) > 1 || Math.abs(pts[n - 2][1] - pts[n - 3][1]) > 1) return pts;
      const x = pts[n - 1][0], ya = Math.max(pts[n - 1][1], pts[n - 2][1]) + 24, yb = Math.min(pts[n - 1][1], pts[n - 2][1]) - 24;
      const roza = x_ => L.caminos.some(([, q]) => pares(q).some(([a, b]) => Math.abs(a[0] - x_) < 8 && Math.abs(a[0] - b[0]) < 1
        && Math.min(a[1], b[1]) < ya && Math.max(a[1], b[1]) > yb));
      if (!roza(x)) return pts;
      for (const dx of [-24, 24, -40, 40]) {
        if (B.x + 16 <= x + dx && x + dx <= B.r - 16 && !roza(x + dx)) return pts.slice(0, -2).concat([[x + dx, pts[n - 2][1]], [x + dx, pts[n - 1][1]]]);
      }
      return pts;
    };
    // Las uniones (444, 445): cada flujo, de su caja al canal y por él hasta el puerto del carril; entre dos abiertas, de
    // su caja por su canal, su camino y el canal de la otra, hasta su caja.
    const unir = () => {
      const anchoI = n => (v_ ? cs.get(n).w - 2 * PAD : null);
      const cor = new Map(U.map(n => [n, corridas(n, anchoI(n))]));
      const corf = new Map(U.map(n => [n, v_ ? new Map() : corridas(n, null, true)]));
      const yD = new Map(U.map(n => [n, cor.get(n).size ? minL(flujosDe(n).filter(t => t[3] !== 'f').map(t => cajaDe(n, t[2]).y)) : 0]));
      const tramo = (n, k, b, sd) => {   // de la caja b de n al puerto del carril k
        const [qx, qy] = puerto.get(n, k), B = cajaDe(n, b), c = cs.get(n);
        if (sd === 'f') {                // de frente: recto, de su borde al del carril
          if (qx < B.x || qx > B.r) return [[qx < B.x ? B.x : B.r, qy], [qx, qy]];
          return [[qx, qy < B.y ? B.y : B.b], [qx, qy]];
        }
        const x = chx(n, k), t = b + '|' + sd;
        let pts;
        if (corf.get(n).has(t)) {        // por fuera, arriba o abajo, nada más dejar su caja (449)
          const [ld, i] = corf.get(n).get(t), tope = c.x + finPestana(n) + 6;
          const yl = ld === 'a' ? c.y + TAB - MBC - CH * i : c.b + MBC + CH * i;
          const xb = ld === 'a' && B.cx < tope ? Math.max(B.cx, tope) : B.cx;
          pts = [[xb, ld === 'a' ? B.y : B.b], [xb, yl], [x, yl]];
        } else if (cor.get(n).has(t)) {  // por encima, hacia su lado: lejos de lo que le entra por el medio
          const j = cor.get(n).get(t), yr = yD.get(n) - 6 - CH * j;
          const xb = sd === 'i' ? Math.min(B.cx, B.x + 30) : Math.max(B.cx, B.r - 30);
          pts = [[xb, B.y], [xb, yr], [x, yr]];
          if (v_ && B.b >= maxL([...medir(n, anchoI(n)).cs.keys()].map(q => cajaDe(n, q).b)) - 1) {
            const yl = c.b + MBC + CH * j;       // la de abajo del todo: sale por debajo y sigue por fuera (449)
            pts = [[xb, B.b], [xb, yl], [x, yl]];
          }
        } else pts = [[sd === 'd' ? B.r : B.x, B.cy], [x, B.cy]];
        return pts.concat([[x, qy]]);    // ya fuera: junto a su borde hasta la altura del carril, que pasa por ahí (449)
      };
      for (const n of U.slice().sort()) {
        // (varios flujos de un carril a la misma caja: una sola unión, la del flujo principal)
        const vistos = new Mapa2();
        for (const [k, f, b, sd] of sortedKey(flujosDe(n), t => !t[1].clases.has('flujo'))) {
          if (!ambas(k)) {
            if (vistos.has(b, k)) continue;
            vistos.set(b, k, true);
          }
          const pts = tramo(n, k, b, sd);
          if (ambas(k)) {
            if (k[0] !== n) continue;    // lo dibuja su salida, hasta la caja de llegada
            const b2 = deDentro(k[1], f.a);
            const llega = b2 === k[1] ? [puerto.get(k[1], k)] : tramo(k[1], k, b2, ladoDe(k[1], k));
            const cam = separarDeOtros(limpio(pts.concat(ruta.get(k).slice(1, -1), llega.slice().reverse())), b2 !== k[1] ? cajaDe(k[1], b2) : null);
            L.flecha(Object.assign({}, f, { de: b, a: b2 }), cam, false);
            if (sitioDe.has(k)) sitios[sitioDe.get(k)][1] = L.caminos[L.caminos.length - 1][1];   // su etiqueta, a lo largo de todo el flujo (446)
          } else if (k[0] === n) L.flecha(Object.assign({}, f, { de: b, a: n, clases: new Set([...f.clases, 'sin-punta']) }), limpio(pts), false);
          else L.flecha(Object.assign({}, f, { de: n, a: b }), limpio(pts).reverse(), false);
        }
      }
    };

    const carril = (k, puntos, cands) => {
      // el que sale de lado de una abierta con su canal por fuera empieza en el canal, no en el borde (449)
      const pts = puntos.slice(), u = pts.length - 1;
      for (const [n, i, j] of [[k[0], 0, 1], [k[1], u, u - 1]]) {
        if (abierta(n) && !carrF.has(k) && canales.has(n, k) && pts.length > 1 && Math.abs(pts[i][1] - pts[j][1]) < 1) {
          const x = chx(n, k);
          if (Math.min(pts[i][0], pts[j][0]) < x && x < Math.max(pts[i][0], pts[j][0])) pts[i] = [x, pts[i][1]];
        }
      }
      const f = fls.get(k);
      let cam = pts;                     // un flujo entre dos abiertas: lo dibuja unir
      if (!ambas(k)) { L.flecha(f, pts, false); cam = L.caminos[L.caminos.length - 1][1]; }
      ruta.set(k, cam);
      for (const n of k) if (abierta(n)) puerto.set(n, k, k[0] === n ? cam[0] : cam[cam.length - 1]);
      if (!f.etiqueta) return;           // sus sitios: en una, dos o tres líneas; con cuántos flujos, solo si cabe
      if (ambas(k)) sitioDe.set(k, sitios.length);
      const meds = [1, 2, 3].flatMap(n => [f.etiqueta, f.sin_cuantos].filter(t => t).map(t => medidaEtiqueta(L, t, n))).filter(x => x);
      sitios.push([f, cam, meds.map(med => [med, cands(med[1], med[2])])]);
    };

    // ── lo de fuera ──
    const objetivo = n => {              // a qué se une el punto de fuera n: [su rectángulo, la caja o carpeta, dentro de una abierta]
      const u = uF.get(n);
      if (abierta(u) && dibuja) {
        const b = deDentro(u, objetivoCaja(n));
        if (b !== u) return [cajaDe(u, b), b, true];
      }
      return [cs.get(u), u, false];
    };
    const pasoF = n => BOLA + Math.max(anchoF(n), etqF(n)[0] + 6) + 16;
    const ladoFuera = n => {             // en horizontal: la entrada, encima; la salida, debajo; o el lado libre más cercano
      const [r, b, dentroDe] = objetivo(n), u = uF.get(n);
      let prue = entF.includes(n) ? ['a', 'i', 'b'] : ['b', 'd', 'a'];
      if (capa.get(u) !== 0) prue = prue.filter(x => x !== 'i');
      if (capa.get(u) !== maxL(orden.filter(x => !esFuera(x)).map(x => capa.get(x)))) prue = prue.filter(x => x !== 'd');
      if (!dentroDe) return prue[0];
      const c = cs.get(u);
      const otras = [...L.cajas].filter(([x, q]) => x !== b && q !== r && c.x <= q.x && q.r <= c.r && c.y <= q.y && q.b <= c.b).map(([, q]) => q);
      const enX = q => q.x < r.r && q.r > r.x, enY = q => q.y < r.b && q.b > r.y;
      const tapa = { a: q => enX(q) && q.b <= r.y, b: q => enX(q) && q.y >= r.b, d: q => enY(q) && q.x >= r.r, i: q => enY(q) && q.r <= r.x };
      return prue.find(x => !otras.some(tapa[x])) || prue[0];
    };
    // cada punto, frente a lo suyo y, si choca con el de antes, lo justo más allá (451)
    const ponerFuera = (lado, dondeVa, centrar, solo) => {
      const sitio = new Map();           // (lo que va fuera no cambia dónde va lo demás de fuera)
      const cerca = n => { if (!sitio.has(n)) sitio.set(n, dondeVa(n)); return sitio.get(n); };
      const ns = sortedKey(fueraIds.filter(n => (lado === '*' || ladoFuera(n) === lado) && solo(n)), n => [cerca(n)[0], !entF.includes(n)]);
      let hasta = null;
      ns.forEach((n, i) => {
        let [c, paso, rc] = cerca(n);
        // los que van a lo mismo, repartidos a uno y otro lado de su centro
        const mismos = ns.slice(i).filter(x => cerca(x)[0] === c);
        if (centrar && (i === 0 || cerca(ns[i - 1])[0] !== c) && mismos.length > 1) {
          const ents = mismos.filter(x => entF.includes(x));
          c -= ents.length > 1 ? sumaF(ents.slice(0, -1).map(x => cerca(x)[1])) : 0;
          c = Math.max(c, Y + altoF(n) + BOLA);    // sin salirse del dibujo por arriba
        }
        const sig = hasta === null ? null : hasta + (v_ ? 10 + altoF(n) + BOLA / 2 : 0);
        if (centrar && i && cerca(ns[i - 1])[0] === c) c = sig;                   // el siguiente del grupo, justo tras el de antes
        c = sig === null ? c : Math.max(c, sig);
        ponerN(n, rc(c));
        hasta = v_ ? c - BOLA / 2 + Math.max(BOLA, 4 + etqF(n)[1]) : c + paso;
      });
    };
    // ¿ningún tramo de otra flecha en esa recta (o a menos de tol), entre a1 y a2? (h: horizontal, a la altura c)
    const sinComun = (h, c, p1, p2, tol = 6) => {
      const a1 = Math.min(p1, p2), a2 = Math.max(p1, p2), i = h ? 1 : 0, j = 1 - i;
      return !L.caminos.some(([, q]) => pares(q).some(([s, t]) => Math.abs(s[i] - t[i]) < 1 && Math.abs(s[i] - c) < tol
        && Math.min(a2, Math.max(s[j], t[j])) - Math.max(a1, Math.min(s[j], t[j])) > 2));
    };
    const dibujarFuera = k => {          // la flecha corta y directa de un punto de fuera a lo suyo, o de lo suyo a él (451)
      const n = esFuera(k[0]) ? k[0] : k[1];
      const [r, b] = objetivo(n);
      const P = cs.get(n), ent = entF.includes(n), cerrada = nodos.has(b) && blq(b);
      let pts, cands;
      if (arranque.includes(n)) {        // (469) recta, a su techo (en horizontal, a su lado izquierdo)
        if (v_) {
          pts = [[P.cx, P.b], [P.cx, r.y]];
          cands = (w, eh) => [new R(P.r + 6, P.cy - eh / 2, w, eh), new R(P.r + 6, P.y + 4, w, eh),
            new R(P.cx + 8, (P.b + r.y - eh) / 2, w, eh), new R(P.x - 6 - w, P.cy - eh / 2, w, eh)];
        } else {
          pts = [[P.r, P.cy], [r.x, P.cy]];
          cands = (w, eh) => [new R((P.r + r.x - w) / 2, P.cy - 6 - eh, w, eh), new R((P.r + r.x - w) / 2, P.cy + 6, w, eh)];
        }
      } else if (v_) {
        const arribaC = r.y + 6 + (cerrada ? T(b) : 0);
        let yt = arribaC <= P.cy && P.cy <= r.b - 6 ? P.cy : r.cy;
        let xm = P.x - G / 2;            // todo a la derecha de lo suyo
        const oc = objetivoCaja(n);
        const grupo = sortedKey(fueraIds.filter(x => cs.has(x) && objetivo(x)[1] === b && (r === cs.get(b) || objetivoCaja(x) === oc)), x => cs.get(x).cy);
        if (grupo.length > 1) {          // varias a lo mismo: cada una con su punta, repartidas por su lado, sin cruzarse
          const i = grupo.indexOf(n), nG = grupo.length;
          const abajoC = L.centradas.has(oc) ? r.cy - 8 : r.b - 6;
          const paso = Math.min(14, (abajoC - arribaC) / Math.max(1, nG - 1));
          const yDe = j => (arribaC + abajoC) / 2 + (j - (nG - 1) / 2) * paso;
          yt = yDe(i);
          const dist = x => cs.get(x).cy - yDe(grupo.indexOf(x));
          const mismoLado = grupo.filter(x => (cs.get(x).cy < yDe(grupo.indexOf(x))) === (P.cy < yt) && Math.abs(dist(x)) >= 1);
          xm = P.x - G / 2 - 7 * Math.max(0, sortedKey(mismoLado, x => Math.abs(dist(x))).indexOf(n));
        }
        // (nunca por el mismo tramo que un flujo o un carril, ni pegada a otra: su punta, a otra altura de su lado)
        const xLejos = P.cx > r.cx ? P.x : P.r;
        if (!sinComun(true, yt, r.cx, xLejos, 14) || !sinComun(true, P.cy, xm, xLejos)) {
          for (const d of [12, -12, 18, -18, 24, -24, 36, -36, 48, -48]) {
            const y = yt + d;
            if (arribaC <= y && y <= r.b - 6 && sinComun(true, y, r.cx, xm, 16) && sinComun(true, P.cy, xm, xLejos) && sinComun(false, xm, y, P.cy)) { yt = y; break; }
          }
        }
        // (a una decisión, fuera de su punta, hasta su lado inclinado; no a su carpeta cerrada)
        const no = L.m.nodos[oc];
        const dec = no !== undefined && no.clases.has('dec') && !(cerrada && r === cs.get(b));
        let xb = r.r - (dec ? 18 * Math.min(1, Math.abs(yt - r.cy) / (r.h / 2)) : 0);
        const izq = P.cx < r.x;          // a su izquierda (463): igual, al otro lado
        if (izq) { xm = 2 * P.cx - xm; xb = dec ? r.x + (xb - r.r) * -1 : r.x; }
        const xp = izq ? P.r : P.x;
        const ida = Math.abs(yt - P.cy) >= 1 ? [[xb, yt], [xm, yt], [xm, P.cy], [xp, P.cy]] : [[xb, P.cy], [xp, P.cy]];
        pts = ent ? ida.reverse() : ida;
        // junto a su punto, hacia fuera, a su altura (en el sitio que se guarda para ella)
        cands = izq ? (w, eh) => [new R(P.x - 6 - w, P.y + 4, w, eh), new R(P.x - 6 - w, P.cy + 4, w, eh)]
          : (w, eh) => [new R(P.r + 6, P.y + 4, w, eh), new R(P.r + 6, P.cy - 1, w, eh), new R(P.r + 6, P.cy + 4, w, eh)];
      } else if (ladoFuera(n) === 'i' || ladoFuera(n) === 'd') {   // a su lado, recto
        const yt = r.y + 6 <= P.cy && P.cy <= r.b - 6 ? P.cy : r.cy;
        const der = ladoFuera(n) === 'd';
        const [xs, xe] = der ? [r.r, P.x] : [r.x, P.r];
        const xm = (xs + xe) / 2;
        const ida = Math.abs(yt - P.cy) < 1 ? [[xe, P.cy], [xs, P.cy]] : [[xe, P.cy], [xm, P.cy], [xm, yt], [xs, yt]];
        pts = ent ? ida : ida.reverse();
        cands = (w, eh) => [new R((xs + xe - w) / 2, P.cy - 5 - eh, w, eh), new R((xs + xe - w) / 2, P.cy + 5, w, eh)];
      } else {
        let xt = r.x + 12 <= P.cx && P.cx <= r.r - 12 ? P.cx : r.cx;
        const arriba = ladoFuera(n) === 'a';
        const bordeEn = x => (arriba ? (cs.has(b) ? techo(b, x) : r.y) : r.b);
        let borde = bordeEn(xt);
        const yp = arriba ? P.b : P.y;
        let ym = (yp + borde) / 2;
        if (!sinComun(false, xt, yp, borde)) {     // (nunca por el mismo tramo que otra flecha)
          busca: for (const d of [16, -16, 32, -32, 48, -48]) {
            const x = xt + d, b_ = bordeEn(x);
            for (const y of [(yp + b_) / 2, yp + (arriba ? 12 : -12), (yp + b_) / 2 + (arriba ? 8 : -8)]) {
              if (r.x + 12 <= x && x <= r.r - 12 && sinComun(false, x, y, b_) && sinComun(true, y, P.cx, x) && sinComun(false, P.cx, yp, y)) {
                xt = x; borde = b_; ym = y;
                break busca;
              }
            }
          }
        }
        const ida = Math.abs(xt - P.cx) < 1 ? [[P.cx, yp], [P.cx, borde]] : [[P.cx, yp], [P.cx, ym], [xt, ym], [xt, borde]];
        pts = ent ? ida : ida.reverse();
        const u = cs.get(uF.get(n)), yf = arriba ? Math.min(borde, u.y) : Math.max(borde, u.b);   // fuera de su carpeta
        const y1 = Math.min(yp, yf), y2 = Math.max(yp, yf);
        cands = (w, eh) => [new R(P.cx + 6, (y1 + y2 - eh) / 2, w, eh), new R(P.cx - 6 - w, (y1 + y2 - eh) / 2, w, eh)];
      }
      fls.set(k, Object.assign({}, fls.get(k), { de: ent ? n : b, a: ent ? b : n, clases: new Set([...fls.get(k).clases].filter(c => c !== 'sin-punta')), de_fuera: true }));
      carril(k, pts, cands);
    };
    const dibujarUniones = () => {
      if (U.length) unir();
      for (const k of [...fls.keys()]) if (carrF.has(k)) dibujarFuera(k);
    };
    // lo más estrecha que puede ir una etiqueta (en tres líneas como mucho)
    const anchoMin = f => minL([1, 2, 3].flatMap(n => [f.etiqueta, f.sin_cuantos].filter(t => t).map(t => medidaEtiqueta(L, t, n))).filter(x => x).map(md => md[1]));
    const conEtiqueta = k => Boolean(fls.get(k).etiqueta);
    const claves = () => [...carriles.keys()];
    const maxNivel = ni => (ni.size ? maxL([...ni.values()]) : -1);
    const todoDentro = { L, m, o, X, Y, W, extra, dibuja, variante, anidado, nodos, nd, orden, esFuera, blq, esDec, BOLA, G, TAB, PAD, PAS, CH, MBC,
      fueraIds, uF, carrF, capa, entF, salF, anchoF, altoF, etqF, fls, sinPunta, dentro, pot, objetivoCaja, arranque, gIni, iniD, laterales, ramasDelFlujo,
      T, U, abierta, canales, frente, nf, ambas, cs, finPestana, deFrente, extremo, deDentro, aElla, ponerCanales, flujosDe, corridas, cajaDe, medir,
      aMedida1, anchoCajas, estrecha, alto, ponerN, techo, chx, carril, objetivo, pasoF, ladoFuera, ponerFuera, anchoMin, conEtiqueta, claves, maxNivel,
      dibujarUniones, flujos: k => carriles.get(k), ponPos: p => { pos = p; } };
    return (v_ ? colocarV : colocarH)(todoDentro);
  }

  // En vertical: una por fila o, en la ancha, por capas, con las ramas en una segunda columna (454, 464).
  function colocarV(E) {
    const { L, m, X, Y, W, extra, dibuja, variante, anidado, nodos, nd, orden, esFuera, blq, esDec, BOLA, G, PAD, PAS, CH, MBC, fueraIds, uF, carrF, anchoF,
      altoF, etqF, fls, sinPunta, dentro, pot, objetivoCaja, arranque, iniD, T, U, abierta, canales, frente, nf, cs, finPestana, deFrente, extremo, aElla,
      ponerCanales, flujosDe, corridas, cajaDe, aMedida1, anchoCajas, estrecha, alto, ponerN, techo, chx, carril, objetivo, ponerFuera, anchoMin,
      conEtiqueta, claves, maxNivel, flujos } = E;
    const ks = claves();
    const ancha = L.W > ANCHO.v;
    // las salidas laterales, en una segunda columna, cada una a la altura de su decisión (452); si no caben, una sola
    let lat = ancha ? E.ramasDelFlujo() : E.laterales(), dos = null, wdec = 0, ml = 0;
    const centro = new Set();            // las decisiones centradas entre sus dos consecuencias (464)
    if (lat.size && W && ancha && !orden.some(blq)) {
      const cruzan = ks.filter(k => lat.has(k[0]) !== lat.has(k[1]) && !esFuera(k[0]) && !esFuera(k[1]));
      const gl = maxL(cruzan.filter(conEtiqueta).map(k => anchoMin(fls.get(k)) + 20).concat([36]));
      const anchoLf = n => Math.max(anchoF(n), etqF(n)[0] + BOLA + 8) + G;
      const mr = maxL(fueraIds.filter(n => !lat.has(uF.get(n))).map(anchoLf).concat([0]));
      ml = maxL(fueraIds.filter(n => lat.has(uF.get(n))).map(anchoLf).concat([0]));
      const libre = W - 40 - gl - mr - ml;
      // (470) las cajas de un tipo, del mismo ancho: las acciones, las dos columnas; las decisiones, el suyo
      const acc = orden.filter(n => !esFuera(n) && !esDec(n)), dec = orden.filter(n => !esFuera(n) && esDec(n));
      const cMin = maxL(acc.map(estrecha).concat([0]));
      if (acc.length && 2 * cMin <= libre) {
        const c = Math.min(maxL(acc.map(aMedida1)), libre / 2);
        wdec = Math.max(maxL(dec.map(estrecha).concat([0])), Math.min(maxL(dec.map(aMedida1).concat([0])), c + gl - 24));
        dos = [c, c, gl];
      }
    }
    const pos = new Map();
    let filas, capas = null, enRama = new Set();
    if (dos) {                           // (464) por capas: cada caja, bajo todas sus condiciones
      const nv = orden.filter(n => !esFuera(n));
      const ida = ks.filter(k => nv.includes(k[0]) && nv.includes(k[1]) && nv.indexOf(k[0]) < nv.indexOf(k[1]));
      const col = n => (lat.has(n) ? 'r' : 'f');
      for (const n of nv) if (esDec(n) && new Set(ida.filter(k => k[0] === n).map(k => col(k[1]))).size === 2) centro.add(n);
      const minimo = new Map();
      let capaN = new Map();
      for (let it = 0; it < 60; it++) {
        capaN = new Map();
        for (const n of nv) capaN.set(n, maxL(ida.filter(k => k[1] === n).map(k => capaN.get(k[0]) + 1).concat([minimo.get(n) || 0])));
        let choque = null;
        for (const c of [...new Set(capaN.values())].sort((a, b) => a - b)) {
          const ens = nv.filter(n => capaN.get(n) === c);
          if (ens.length > 1 && (ens.some(n => centro.has(n)) || new Set(ens.map(col)).size < ens.length)) {
            choque = ens.find((n, i) => i > 0 && (centro.has(n) || centro.has(ens[0]) || ens.slice(0, i).some(x => col(x) === col(n))));
            break;
          }
        }
        if (choque === null) break;
        minimo.set(choque, capaN.get(choque) + 1);
      }
      capas = rango(0, maxL([...capaN.values()]) + 1).map(c => nv.filter(n => capaN.get(n) === c)).filter(c => c.length);
      filas = capas.map(c => c[0]);
      capas.forEach((c, i) => c.forEach(n => pos.set(n, i)));
      enRama = new Set(ks.filter(k => nv.includes(k[0]) && nv.includes(k[1]) && pos.get(k[1]) >= pos.get(k[0])));
    } else {                             // sin sitio: justo debajo de la primera decisión que llega a ella (453)
      filas = orden.filter(n => !lat.has(n) && !esFuera(n));
      const bajo = new Map();
      for (const [l, a] of lat) apunta(bajo, a, l);
      for (const [a, ls] of bajo) filas.splice(filas.indexOf(a) + 1, 0, ...ls);
      lat = new Map();
      filas.forEach((n, i) => pos.set(n, i));
    }
    for (const [n, u] of uF) pos.set(n, pos.get(u));
    E.ponPos(pos);
    for (const k of carrF) enRama.add(k);          // lo de fuera, aparte: junto a su caja (451)
    const hay = new Set(ks.map(k => k[0] + '\u0000' + k[1])), par = (a, b) => hay.has(a + '\u0000' + b);
    const recta = ([a, b]) => pos.get(b) === pos.get(a) + 1 || (pos.get(b) === pos.get(a) - 1 && !par(b, a));
    const izq = new Map(), der = new Map();
    for (const k of ks) {
      const pa = pos.get(k[0]), pb = pos.get(k[1]);
      if (recta(k) || enRama.has(k) || pa === pb) continue;
      (pa < pb ? izq : der).set(k, [pa, pb]);
    }
    const ni = nivelesPasillo(izq), nivD = nivelesPasillo(der);
    const enPasillo = k => izq.has(k) || der.has(k);
    // en cada abierta, los de los pasillos, a su lado; los rectos con la de arriba entran por su techo, a la derecha, lejos
    // de su pestaña; con la de abajo, a la izquierda. La variante cambia de lado alguno (esqueleto elige)
    const rectos = sortedKey(U.flatMap(n => ks.filter(k => en(k, n) && !enPasillo(k) && !carrF.has(k)).map(k => [n, k])), ([n, k]) => [n, k[0], k[1]]);
    const gira = new Mapa2();
    rectos.forEach(([n, k], i) => gira.set(n, k, i < 31 && Boolean(variante >> i & 1)));
    if (dibuja && !anidado) L.n_variantes = 2 ** Math.min(rectos.length, 6);
    // a la derecha, el sitio de lo de fuera: su nombre, su bolita y su flecha corta (451)
    const MR = fueraIds.length ? maxL(fueraIds.map(n => Math.max(anchoF(n), etqF(n)[0] + BOLA + 8))) + G : 0;
    const A_ = m._justo ? 8 : 21;       // (570) del borde de las carpetas a la banda del primer carril
    const wni = ni.size ? PAS * (maxNivel(ni) + 1) + A_ : 0, wnd = nivD.size ? PAS * (maxNivel(nivD) + 1) + A_ : 0;
    let x0 = X + 0 + wni;
    let wc = W - (x0 - X) - wnd - MR;
    const wDentro = wc - 2 * PAD - 2 * CH - 16;
    const rels = new Map(U.map(n => [n, medirDentro(L, dentro.get(n), wDentro, extra).cs]));
    const otro = (k, n) => (k[0] === n ? k[1] : k[0]);
    const suyas = (n, k) => flujos(k).map(f => extremo(n, k, f)).filter(b => rels.get(n).has(b)).map(b => rels.get(n).get(b));
    const yEn = (n, k) => { const rs = rels.has(n) ? suyas(n, k) : []; return rs.length ? minL(rs.map(r => r.cy)) : 0; };
    const medio = r => (minL([...r.values()].map(q => q.x)) + maxL([...r.values()].map(q => q.r))) / 2;
    for (const n of U) {
      const arribaDe = k => pos.get(otro(k, n)) < pos.get(n);
      const ladosN = new Map();
      for (const k of ks) if (en(k, n) && !carrF.has(k)) ladosN.set(k, izq.has(k) ? 'i' : der.has(k) ? 'd' : (!arribaDe(k)) !== (gira.get(n, k) || false) ? 'i' : 'd');
      // el carril recto de un solo flujo cuya caja le queda de frente: entra o sale recto, sin canal (483)
      for (const k of [...ladosN.keys()]) {
        if (enPasillo(k) || flujos(k).length !== 1) continue;
        const b = extremo(n, k, flujos(k)[0]);
        if (deFrente(n, b, arribaDe(k) ? 'a' : 'b', wDentro, true)) {
          frente.set(n, k, b);
          ladosN.delete(k);
          if (k[1] === n) sinPunta(k);
        }
      }
      // los de un mismo par, sin cruzarse: junto al borde, el que llega más lejos
      const clave = k => [!enPasillo(k), pos.get(k[0]) + pos.get(k[1]), arribaDe(k) ? -yEn(n, k) : yEn(n, k), -yEn(otro(k, n), k)];
      // los que salen, repartidos entre los dos lados (449): cada uno, hacia donde quede su destino; si queda enfrente, al
      // lado que lleve menos; de arriba abajo, sin cruzarse
      const cuenta = {};
      for (const sd of ['i', 'd']) cuenta[sd] = [...ladosN].filter(([k, v]) => k[0] === n && v === sd && enPasillo(k)).length;
      const xEn = (n2, k) => {           // la x de la caja de k en la abierta n2 (en la cerrada, su medio)
        if (!rels.has(n2)) return medio(rels.get(n));
        const rs = suyas(n2, k);
        return rs.length ? rs[0].cx : medio(rels.get(n2));
      };
      for (const k of sortedKey([...ladosN.keys()].filter(q => q[0] === n && !enPasillo(q)), q => yEn(n, q))) {
        const dx = xEn(k[1], k) - xEn(n, k);
        let sd = Math.abs(dx) > 20 ? (dx > 0 ? 'd' : 'i') : cuenta.i <= cuenta.d ? 'i' : 'd';
        if (Math.abs(dx) <= 20 && gira.get(n, k)) sd = sd === 'd' ? 'i' : 'd';    // enfrente: la variante prueba el otro lado
        ladosN.set(k, sd);
        cuenta[sd] += 1;
      }
      ponerCanales(n, ladosN, clave);
    }
    // sitio fuera de cada lado para los canales de fuera (449): la columna se estrecha lo justo
    const md = maxL(orden.filter(n => pot(n)).map(n => CH * (Math.ceil(pot(n) / 2) - 1) + MBC - 8).concat([]).concat(orden.some(n => pot(n)) ? [] : [0]));
    const mi = Math.max(md - (MBC - 8), 0);
    x0 = x0 + mi; wc = wc - mi - md - (md > 0 && !anidado && L.W > ANCHO.v ? 14 : 0);       // (y en la ancha, para el que se aparta de otro)
    const sobra = nivD.size ? x0 + wc + md + wnd - PAS / 2 - (L.W - 8 - MR) : 0;       // que el último carril no se salga del dibujo
    if (sobra > 0 && !anidado) wc -= sobra;
    if (dibuja) L.desreparto = (L.desreparto || 0) + suma(U.map(n => Math.max(Math.abs(nf(n, 'i') - nf(n, 'd')) - 1, 0)));

    const hueco = i => {                 // entre las filas i e i + 1: con etiqueta, 72; sin ella, el de la flecha; sin nada, 20
      const cruzan = ks.filter(k => Math.min(pos.get(k[0]), pos.get(k[1])) <= i && i < Math.max(pos.get(k[0]), pos.get(k[1])) && !enRama.has(k));
      return cruzan.some(conEtiqueta) ? 72 + extra : cruzan.some(k => abierta(k[0]) && !abierta(k[1])) ? SALIDA + PUNTA + 2 : cruzan.length ? 32 : 20;
    };
    const huecoCapa = i => {             // (470) el mismo en toda la figura; crece donde lo pide una etiqueta que baja recta
      const col = n => (centro.has(n) ? 'c' : lat.has(n) ? 'r' : 'f');
      const pide = [40 + extra];
      for (const k of ks) {
        const [a, b] = k;
        if (carrF.has(k) || pos.get(a) !== i || pos.get(b) !== i + 1 || !conEtiqueta(k)) continue;
        if (col(a) === col(b) || (col(a) !== 'c' && !esDec(a))) {
          const t = fls.get(k).etiqueta, med = medidaEtiqueta(L, t, 1) || medidaEtiqueta(L, t, 2);
          if (med) pide.push(med[2] + 28 + extra);
        }
      }
      return maxL(pide);
    };
    let y = Y + iniD;                    // (469: encima, la entrada que la arranca)
    if (capas) {                         // las dos columnas, juntas y centradas: la de las ramas y la del flujo
      let [wf, ws, gl] = dos;
      if (wf + ws + gl > wc) { const q = (wc - gl) / (wf + ws); wf *= q; ws *= q; }
      const xm = Math.max(x0 + (wc - wf - ws - gl) / 2, x0 + ml);       // (con sitio, a su izquierda, para lo de fuera: 463)
      const xFlujo = xm + ws + gl, xRama = xm;
      const xc = (xFlujo + wf / 2 + xRama + ws / 2) / 2;
      L.hace(l => centro.forEach(n => l.centradas.add(n)));
      capas.forEach((c, i) => {          // cada capa, una fila: las de una misma fila, del mismo alto (470)
        const anch = n => (esDec(n) && wdec ? wdec : lat.has(n) ? ws : wf);
        const h = maxL(c.map(n => alto(n, anch(n))));
        for (const n of c) {
          const w = anch(n), cx = centro.has(n) ? xc : lat.has(n) ? xRama + ws / 2 : xFlujo + wf / 2;
          ponerN(n, new R(cx - w / 2, y, w, h));
        }
        y = maxL(c.map(n => cs.get(n).b)) + (i < capas.length - 1 ? huecoCapa(i) : 0);
      });
    } else {
      filas.forEach((n, i) => {
        const w = blq(n) ? wc : Math.min(wc, anchoCajas);
        ponerN(n, new R(x0 + (wc - w) / 2, y, w, alto(n, w)));
        y += cs.get(n).h + (i < filas.length - 1 ? hueco(i) : 0);
      });
    }
    // lo de fuera, a la altura de lo suyo, a la derecha (451); lo de una rama, a su izquierda (463)
    const xLado = md + wnd, xD = x0 + wc + md + wnd;
    const aIzq = n => Boolean(dos) && lat.has(uF.get(n)) && !centro.has(uF.get(n));
    const cercaV = n => {
      const [r] = objetivo(n), u = uF.get(n), c = cs.get(u), oc = objetivoCaja(n);
      let yc = !blq(u) || (abierta(u) && r !== c) ? r.cy : c.y + T(u) + (c.h - T(u)) / 2;
      // junto a lo suyo, si a su lado no hay otra caja; si no, en la columna de lo de fuera
      let px = Math.min(xD, c.r + xLado) + G;
      // (a una caja de una abierta a la que llega por su lado un carril, a su altura: lo de fuera, más abajo)
      if (abierta(u) && flujosDe(u).some(([, , b, sd]) => b === oc && sd !== 'f')) yc = r.cy + r.h / 4;
      if (L.centradas.has(oc)) { yc = r.cy - r.h / 4; px = xD + G; }
      else if (aIzq(n)) { nd(n).lado_nombre = 'ai'; px = c.x - G - BOLA; }
      else if ([...cs].some(([x, q]) => x !== u && !esFuera(x) && q.x >= c.r - 1 && q.y < yc + 40 && q.b > yc - 40)) px = xD + G;
      return [yc, altoF(n) + BOLA / 2 + etqF(n)[1] + 18, p => new R(px, p - BOLA / 2, BOLA, BOLA)];
    };
    ponerFuera('*', cercaV, true, n => !aIzq(n) && !arranque.includes(n));
    ponerFuera('*', cercaV, true, n => aIzq(n) && !arranque.includes(n));
    for (const n of arranque) { const u = cs.get(uF.get(n)); ponerN(n, new R(u.cx - BOLA / 2, u.y - G - BOLA, BOLA, BOLA)); }
    if (fueraIds.length) y = maxL([y].concat(fueraIds.map(n => cs.get(n).b + altoF(n) / 2)));
    if (!dibuja) return { w: W, h: y - Y, cs };

    const huecosV = pares(filas).map(([a, b]) => [cs.get(a).b, cs.get(b).y]);
    const franjas = (g, deAbajo, eh) => {
      const f = [g[0] + 6, (g[0] + g[1] - eh) / 2, g[1] - 6 - eh];
      return deAbajo ? f.reverse() : f;
    };
    const lados = new Mapa2(), escalones = new Map();
    for (const [sd, grupo] of [['i', izq], ['d', der]]) for (const k of grupo.keys()) {
      const [a, b] = k, pa = pos.get(a), pb = pos.get(b);
      apunta(lados.de(a), sd, [k, pb > pa ? 1 : -1, Math.abs(pb - pa)]);
      apunta(lados.de(b), sd, [k, pa > pb ? 1 : -1, Math.abs(pb - pa)]);
    }
    const pt = puertosDe(lados);
    const py = (n, sd, k) => {           // en una abierta, el de un solo flujo, a la altura de su caja: sale o entra recto (449)
      if (abierta(n) && flujos(k).length === 1 && canales.has(n, k) && !aElla(n, k)) {
        const b = extremo(n, k, flujos(k)[0]);
        if (b !== n && !corridas(n, cs.get(n).w - 2 * PAD).has(b + '|' + canales.get(n, k)[0])) return cajaDe(n, b).cy;
      }
      return cs.get(n).y + T(n) + (cs.get(n).h - T(n)) * pt(n, sd, k);
    };
    const llegadas = new Map();
    const deRama = k => {                // (464) por capas: de su punta, de lado hasta su columna y abajo; o recta; o con codo
      const [a, b] = k, A = cs.get(a), B = cs.get(b);
      const xLlega = (x, paso = null) => {         // (dos que llegan a la misma caja desde arriba, cada una por su sitio)
        if (!llegadas.has(b)) llegadas.set(b, []);
        const usadas = llegadas.get(b);
        if (paso) {
          x += paso * [...nodos.keys()].filter(d => par(d, b) && d !== a && esDec(d) && (pos.has(d) ? pos.get(d) : -1) > pos.get(a)
            && (cs.get(d).cx < B.cx) === (A.cx < B.cx)).length;
        }
        paso = paso || (A.cx < B.cx ? -24 : 24);
        while (usadas.some(u => Math.abs(x - u) < 12) && B.x + 16 <= x + paso && x + paso <= B.r - 16) x += paso;
        usadas.push(x);
        return x;
      };
      const haciaD = B.cx > A.cx, xa = haciaD ? A.r : A.x;
      const alLado = (x, w) => (haciaD ? x + 8 : x - 8 - w);
      if (pos.get(a) === pos.get(b)) {             // en la misma fila: de lado
        carril(k, [[xa, A.cy], [haciaD ? B.x : B.r, A.cy]], (w, eh) => [new R(alLado(xa, w), A.cy - 6 - eh, w, eh), new R(alLado(xa, w), A.cy + 6, w, eh)]);
        return;
      }
      let pts;
      if (Math.abs(A.cx - B.cx) < 1) pts = [[A.cx, A.b], [A.cx, B.y]];
      else if (esDec(a) && ((A.x < B.cx && B.cx < A.x + 24) || (A.r - 24 < B.cx && B.cx < A.r))) {
        const xl = xLlega(B.cx);                   // (bajo su lado inclinado: sale de él, recta hacia abajo)
        pts = [[xl, A.cy + (A.h / 2) * Math.min(1, Math.min(xl - A.x, A.r - xl) / 18)], [xl, B.y]];
      } else if (esDec(a) && !(A.x + 24 <= B.cx && B.cx <= A.r - 24)) {
        const xl = xLlega(B.cx, haciaD ? 24 : -24);               // (lejos de la decisión)
        carril(k, [[xa, A.cy], [xl, A.cy], [xl, B.y]], (w, eh) => [new R(alLado(xa, w), A.cy - 6 - eh, w, eh),
          new R(alLado(xl, w), A.cy + 6, w, eh), new R(haciaD ? xl - 8 - w : xl + 8, A.cy + 6, w, eh)]);
        return;
      } else if (A.x + 16 <= B.cx && B.cx <= A.r - 16) pts = [[B.cx, A.b], [B.cx, B.y]];
      else if (B.x + 24 <= A.cx && A.cx <= B.r - 24) pts = [[A.cx, A.b], [A.cx, B.y]];
      else {
        const ym = B.y - Math.min(2 + PUNTA, Math.max(20, B.y - A.b - SALIDA));
        pts = [[A.cx, A.b], [A.cx, ym], [B.cx, ym], [B.cx, B.y]];
      }
      const [xs, ys] = pts[0];
      carril(k, pts, (w, eh) => [new R(xs + 8, ys + 6, w, eh), new R(xs - 8 - w, ys + 6, w, eh), new R(xs + 8, ys + 24, w, eh)]);
    };
    const porPasillo = (k, sd) => {
      const [a, b] = k, ca = cs.get(a), cb = cs.get(b), esI = sd === 'i';
      const entre = rango(Math.min(pos.get(a), pos.get(b)), Math.max(pos.get(a), pos.get(b)));       // los huecos entre filas que cruza
      const x = esI ? x0 - mi - A_ - PAS * ni.get(k) - PAS / 2 : x0 + wc + md + A_ + PAS * nivD.get(k) + PAS / 2;
      const ya = py(a, sd, k), yb = py(b, sd, k);
      carril(k, [[esI ? ca.x : ca.r, ya], [x, ya], [x, yb], [esI ? cb.x : cb.r, yb]],
        (w, eh) => entre.flatMap(i => franjas(huecosV[i], true, eh).map(yy => new R(esI ? x + 10 : x - 10 - w, yy, w, eh))));
    };
    // el eje por el que van los rectos: el centro o, si ahí acaba en diagonal alguna pestaña, un poco más a la derecha
    let xEje = x0 + wc / 2;
    for (const [, p1] of sortedKey([...L.pestanas.values()], p => p[1])) if (p1 - 12 < xEje && xEje < p1 + 4) xEje = p1 + 6;
    const aLaSiguiente = k => {
      const [a, b] = k, ca = cs.get(a), cb = cs.get(b), baja = pos.get(a) < pos.get(b);
      let xr = dos && !blq(a) && !blq(b) && !esFuera(a) && !esFuera(b) ? ca.cx : xEje;
      const arr = baja ? b : a;          // la de abajo: si está abierta, se entra junto a su pestaña
      const i = Math.min(pos.get(a), pos.get(b)), g = huecosV[i];
      if (abierta(a) || abierta(b)) {    // por el canal de cada abierta; la cerrada, al del otro extremo; si no casan, un escalón
        const trasPestana = n => Math.max(xr, cs.get(n).x + finPestana(n));
        const xDe = n => {
          if (aElla(n, k)) return n !== arr ? xr : trasPestana(n);
          if (!frente.has(n, k)) return chx(n, k);
          const B = cajaDe(n, frente.get(n, k)), x = n === arr ? trasPestana(n) : xr;
          return B.x + 12 <= x && x <= B.r - 12 ? x : B.cx;
        };
        const xe = new Map(k.filter(abierta).map(n => [n, xDe(n)]));
        if (xe.size === 2 && k.every(n => frente.has(n, k))) {     // las dos de frente: a la vez, si cabe
          const x = maxL([...xe.values()]);
          if (k.every(n => { const B = cajaDe(n, frente.get(n, k)); return B.x + 12 <= x && x <= B.r - 12; })) for (const n of k) xe.set(n, x);
        }
        for (const [n, otra] of [[a, b], [b, a]]) {
          if (xe.has(n)) continue;       // la cerrada: su pestaña solo estorba si se entra por arriba
          const p = L.pestanas.get(n), xo = xe.get(otra), c = cs.get(n);
          let x = !p || n !== arr || !(p[0] - 6 <= xo && xo <= p[1] + 6) ? xo : xr;
          if (!(c.x + 12 <= x && x <= c.r - 12)) x = c.cx;        // una caja suelta, más estrecha: su medio
          xe.set(n, x);
        }
        const xA = xe.get(a), xB = xe.get(b);
        if (Math.abs(xA - xB) < 1) xr = xA;
        else {                           // su escalón, a media altura del hueco o, si otro ya va por ahí, junto a él (449)
          const x1 = Math.min(xA, xB), x2 = Math.max(xA, xB);
          if (!escalones.has(i)) escalones.set(i, []);
          const mitad = (g[0] + g[1]) / 2, medio_ = abierta(b) || g[1] - g[0] < SALIDA + PUNTA ? mitad : baja ? Math.min(mitad, g[1] - 2 - PUNTA) : Math.max(mitad, g[0] + 2 + PUNTA);
          const ym = [0, -CH, CH, -2 * CH, 2 * CH].map(d => medio_ + d)
            .find(y_ => !escalones.get(i).some(([y2, q1, q2]) => Math.abs(y_ - y2) < 6 && x1 < q2 && q1 < x2));
          if (ym === undefined) throw new Error('sin altura para el escalón de un carril');
          escalones.get(i).push([ym, x1, x2]);
          const pts = baja ? [[xA, ca.b], [xA, ym], [xB, ym], [xB, techo(b, xB)]] : [[xA, techo(a, xA)], [xA, ym], [xB, ym], [xB, cb.b]];
          carril(k, pts, (w, eh) => franjas(g, false, eh).flatMap(yy => {
            const xv = yy + eh / 2 < ym ? xA : xB;
            return yy + eh <= ym - 2 || yy >= ym + 2 ? [xv + 10, xv - 10 - w].map(xx => new R(xx, yy, w, eh)) : [];
          }).concat([ym - 8 - eh, ym + 8].map(yy => new R((xA + xB - w) / 2, yy, w, eh))));
          return;
        }
      }
      const pts = baja ? [[xr, ca.b], [xr, techo(b, xr)]] : [[xr, techo(a, xr)], [xr, cb.b]];
      carril(k, pts, (w, eh) => franjas(g, false, eh).flatMap(yy => [xr + 10, xr - 10 - w].map(xx => new R(xx, yy, w, eh))));
    };
    for (const k of [...fls.keys()]) {
      if (carrF.has(k)) continue;        // (lo de fuera, al final: sin tramos con lo demás)
      if (enRama.has(k)) deRama(k);
      else if (izq.has(k)) porPasillo(k, 'i');
      else if (der.has(k)) porPasillo(k, 'd');
      else aLaSiguiente(k);
    }
    E.dibujarUniones();
    return { w: W, h: y - Y, cs };
  }

  // En horizontal: una columna por capa; lo que se salta columnas, por encima; las vueltas, por debajo.
  function colocarH(E) {
    const { L, X, Y, extra, dibuja, nodos, nd, orden, esFuera, blq, esDec, BOLA, G, TAB, PAD, PAS, CH, MBC, fueraIds, uF, carrF, capa, entF, salF, anchoF,
      altoF, fls, sinPunta, dentro, pot, arranque, gIni, iniD, T, U, abierta, canales, frente, cs, finPestana, deFrente, extremo, aElla, ponerCanales,
      corridas, cajaDe, medir, anchoCajas, alto, ponerN, techo, chx, carril, objetivo, pasoF, ladoFuera, ponerFuera, anchoMin, conEtiqueta, claves,
      maxNivel, flujos } = E;
    const ks = claves();
    const cp = n => capa.get(n);
    // la salida lateral de una decisión, debajo de ella, en su columna (452): una sola por decisión y sin nadie más ahí
    const todas = E.laterales(), porDec = [...todas.values()];
    const lat = new Map([...todas].filter(([n, a]) => porDec.filter(x => x === a).length === 1
      && !orden.some(x => cp(x) === cp(a) && x !== a && x !== n && !esFuera(x))));
    // (464) la de una decisión con otra salida a la columna siguiente: en esa columna, bajo aquella, y la decisión, centrada
    const cen = new Map();
    for (const [n, a] of lat) {
      const sig = ks.filter(k => k[0] === a && k[1] !== n && cp(k[1]) === cp(a) + 1 && !esFuera(k[1])).map(k => k[1]);
      if (esDec(a) && sig.length === 1 && !blq(a) && !blq(sig[0]) && !blq(n)) cen.set(a, [sig[0], n]);
      capa.set(n, cen.has(a) ? cp(a) + 1 : cp(a));
    }
    const ncap = maxL([...capa.values()]) + 1;
    // en su columna, arriba lo que llega por el pasillo de encima: su carril no cruza las de encima (483)
    const porEncima = n => ks.some(([a, b]) => b === n && cp(b) > cp(a) + 1);
    const col = rango(0, ncap).map(c => sortedKey(orden.filter(n => cp(n) === c && !esFuera(n)), n => [!porEncima(n), lat.has(n)]));
    const junto = k => cp(k[1]) === cp(k[0]) + 1 && !carrF.has(k);   // a la columna siguiente: recto o escalón
    const fila_ = new Map();
    for (const c of col) c.forEach((n, i) => fila_.set(n, i));
    for (const n of fueraIds) fila_.set(n, -1);
    const abajo1 = ([a, b]) => cp(b) === cp(a) && fila_.get(b) === fila_.get(a) + 1;      // a la de debajo, en su columna
    const arriba = new Map(), abajo = new Map();
    for (const k of ks) {
      if (carrF.has(k)) continue;
      const t = [cp(k[0]), cp(k[1])];
      if (t[1] > t[0]) { if (!junto(k)) arriba.set(k, t); } else if (!abajo1(k)) abajo.set(k, t);
    }
    const otro = (k, n) => (k[0] === n ? k[1] : k[0]);
    const haciaD = (n, k) => cp(otro(k, n)) >= cp(n) || arriba.has(k);
    for (const n of U) {                 // a la derecha, los que van hacia la derecha (o a su columna); a la izquierda, los demás
      const ladosN = new Map(ks.filter(k => en(k, n) && !carrF.has(k)).map(k => [k, haciaD(n, k) ? 'd' : 'i']));
      // el flujo solo de su carril cuya caja ve de frente el lado por donde va: recto, sin canal (483)
      for (const k of [...ladosN.keys()]) {
        if (flujos(k).length !== 1 || abajo1(k)) continue;
        const b = extremo(n, k, flujos(k)[0]);
        if (deFrente(n, b, arriba.has(k) ? 'a' : abajo.has(k) ? 'b' : k[0] === n ? 'd' : 'i')) {
          frente.set(n, k, b);
          ladosN.delete(k);
          if (k[1] === n) sinPunta(k);
        }
      }
      ponerCanales(n, ladosN, k => [!junto(k) && !(cp(k[0]) === cp(k[1]) + 1), cp(otro(k, n))]);
    }
    // cada ancho, con si es un decimal en Python (máximo: el primero de los empatados, como él)
    const mayor = xs => maxKey(xs, x => x[0]);
    const anchoH = n => {
      if (abierta(n)) { const d = medir(n); return mayor([[170, false], [2 * PAD + d.w, d.decimal]]); }
      if (!blq(n)) return [anchoCajas, true];
      const sus = fueraIds.filter(x => uF.get(x) === n);        // con sitio encima y debajo para sus puntos de fuera (451)
      const puntos = maxL([true, false].map(arr => sumaF(sus.filter(x => entF.includes(x) === arr).map(pasoF))));
      return mayor([[anchoTexto(nd(n).nombre, L.ft, K_MONO) + 40, true], [170, false], [sus.length ? L.tabBloque(nd(n).nombre)[0] + 16 + puntos : 0, true]]);
    };
    const wcol = col.map(c => mayor(c.map(anchoH)));
    const na = nivelesPasillo(arriba), nb = nivelesPasillo(abajo);
    // entre dos columnas: con etiqueta, lo justo para ella en tres líneas; si no, 40; y los canales de las abiertas (449)
    const huecoC = rango(0, ncap - 1).map(c => {
      const con = ks.filter(k => junto(k) && cp(k[0]) === c && conEtiqueta(k)).map(k => anchoMin(fls.get(k)) + 10);
      const canalesDe = (ns, lado) => {
        const con_ = ns.filter(n => pot(n));
        return con_.length ? maxL(con_.map(n => CH * pot(n, k => haciaD(n, k) === lado) + MBC - 2)) : 0;
      };
      const base = !L.m._estrecha && ks.some(k => junto(k) && cp(k[0]) === c) ? SALIDA + PUNTA + 4 : 40;      // (570) con sitio para un escalón
      const etq = con.length ? maxL([base].concat(con)) : base;
      return [(con.length ? etq + extra : base) + (canalesDe(col[c], true) + canalesDe(col[c + 1], false)), etq > base];
    });
    const huecoF = (c, i) => {           // en una columna, entre las filas i e i + 1
      const a = col[c][i], b = col[c][i + 1];
      const cruzan = ks.filter(k => (en(k, a) && en(k, b)) || (!carrF.has(k) && cp(k[0]) === c && cp(k[1]) === c
        && Math.min(fila_.get(k[0]), fila_.get(k[1])) <= i && i < Math.max(fila_.get(k[0]), fila_.get(k[1]))));
      return cruzan.some(conEtiqueta) ? 72 + extra : cruzan.length ? 32 : 20;
    };
    const nAbajo = maxL(orden.map(n => pot(n, k => k[0] === n)).concat([0]));     // por debajo, lo que sale por fuera (449)
    const conNombre = entF.filter(n => !arranque.includes(n));
    const MT = conNombre.length ? BOLA + G + maxL(conNombre.map(n => altoF(n) - BOLA).concat([0])) / 2 : 0;
    const y0 = Y + (na.size ? PAS * (maxNivel(na) + 1) + 21 : 0) + MT;
    const cerrada0 = n => fila_.get(n) === 0 && blq(n) && !abierta(n);
    const h0 = maxL(orden.filter(cerrada0).map(n => alto(n, wcol[cp(n)][0])).concat([0]));    // las cerradas de la primera fila, del mismo alto
    let x = X + iniD, decimal = wcol.some(w => w[1]) || huecoC.some(h => h[1])
      || (arranque.length > 0 && (anchoF(arranque[0]) > BOLA || gIni > G));
    const xCen = new Map();
    col.forEach((ns, c) => {
      let y = y0;
      ns.forEach((n, i) => {
        const w = blq(n) ? wcol[c][0] : anchoH(n)[0];
        const h = cerrada0(n) ? h0 : alto(n, w);
        if (cen.has(n)) { xCen.set(n, [x + (wcol[c][0] - w) / 2, w, h]); return; }      // (464: luego, entre sus consecuencias)
        ponerN(n, new R(x + (wcol[c][0] - w) / 2, y, w, h));
        y += h + (i < ns.length - 1 ? huecoF(c, i) : 0);
      });
      x += wcol[c][0] + (c < ncap - 1 ? huecoC[c][0] : 0);
    });
    for (const [a, [s, r]] of cen) {
      const [xa, wa, ha] = xCen.get(a);
      ponerN(a, new R(xa, (cs.get(s).cy + cs.get(r).cy) / 2 - ha / 2, wa, ha));
    }
    const fondo = maxL([...cs.values()].map(r => r.b));
    let altoTotal = fondo + (nb.size ? 21 + PAS * (maxNivel(nb) + 1) : 0) + (nAbajo ? CH * nAbajo + MBC - 2 : 0) - Y;
    const cercaH = n => {                // encima o debajo de lo suyo (o a su lado); su nombre, a su derecha
      const [r] = objetivo(n), u = uF.get(n), c = cs.get(u), lado = ladoFuera(n);
      if (lado === 'i' || lado === 'd') {
        const px = lado === 'd' ? c.r + G : c.x - G - BOLA;
        return [r.cy, Math.max(BOLA, altoF(n)) + 14, p => new R(px, p - BOLA / 2, BOLA, BOLA)];
      }
      let xc = r.cx;
      if (lado === 'a' && blq(u)) {      // por arriba, sin cruzar la pestaña de su carpeta
        const pest = abierta(u) ? [c.x, c.x + finPestana(u)] : L.pestanas.get(u) || [0, 0];
        if (pest[0] - 8 <= xc && xc <= pest[1] + 8 && pest[1] + 16 <= r.r - 12) xc = pest[1] + 16;
      }
      const py = lado === 'a' ? c.y - G - BOLA : Math.max(c.b, r.b) + G;
      return [xc, pasoF(n), p => new R(p - BOLA / 2, py, BOLA, BOLA)];
    };
    for (const lado of ['a', 'b', 'i', 'd']) ponerFuera(lado, cercaH, false, n => !arranque.includes(n));
    for (const n of arranque) { const u = cs.get(uF.get(n)); ponerN(n, new R(u.x - gIni - BOLA, u.cy - BOLA / 2, BOLA, BOLA)); }
    if (fueraIds.length) {
      altoTotal = Math.max(altoTotal, maxL(fueraIds.map(n => cs.get(n).b)) + 4 - Y);
      for (const n of fueraIds) { const r = cs.get(n).r + anchoF(n) + 6; if (r > x) { x = r; decimal = true; } }
    }
    const medida = { w: x - X, h: altoTotal, cs, decimal };
    if (!dibuja) return medida;

    const lados = new Mapa2();
    for (const [sd, grupo] of [['a', arriba], ['b', abajo]]) for (const k of grupo.keys()) {
      const A = cs.get(k[0]), B = cs.get(k[1]);
      apunta(lados.de(k[0]), sd, [k, B.cx > A.cx ? 1 : -1, Math.abs(B.cx - A.cx)]);
      apunta(lados.de(k[1]), sd, [k, A.cx > B.cx ? 1 : -1, Math.abs(B.cx - A.cx)]);
    }
    const pt = puertosDe(lados);
    const cuerpo = n => [cs.get(n).y + T(n), cs.get(n).b];
    // los que van a la columna siguiente: sus puertos, repartidos por el lado de cada caja, en el orden de su otro extremo
    const sale = new Map(), llega = new Map(), porHueco = new Map();
    for (const k of ks) if (junto(k)) { apunta(sale, k[0], k); apunta(llega, k[1], k); apunta(porHueco, cp(k[0]), k); }
    const yp = [new Map(), new Map()];
    for (const [d, i] of [[sale, 0], [llega, 1]]) for (const [n, suyos] of d) {
      const [ya, yb] = cuerpo(n);
      sortedKey(suyos, k => cs.get(k[1 - i]).cy).forEach((k, j) => yp[i].set(k, ya + (yb - ya) * (j + 1) / (suyos.length + 1)));
    }
    const corf = new Map(U.map(n => [n, corridas(n, null, true)]));
    const altura = k => {                // a qué altura sale y llega un carril a la columna siguiente
      const [a, b] = k, fa = frente.has(a, k), fb = frente.has(b, k);
      let ya = fa ? cajaDe(a, frente.get(a, k)).cy : yp[0].get(k), yb = fb ? cajaDe(b, frente.get(b, k)).cy : yp[1].get(k);
      if (abierta(a) && canales.has(a, k) && flujos(k).length === 1) {   // a la altura de su paso por fuera (449)
        const c = corf.get(a).get(extremo(a, k, flujos(k)[0]) + '|' + canales.get(a, k)[0]);
        if (c) return [c[0] === 'a' ? cs.get(a).y + TAB - MBC - CH * c[1] : cs.get(a).b + MBC + CH * c[1], yb];
      }
      const [ba, bb] = cuerpo(a), [ca, cb] = cuerpo(b);
      if (!fb && ca + 6 <= ya && ya <= cb - 6 && (llega.get(b).length === 1 || fa)) yb = ya;          // recto, a la altura de quien sale
      else if (!fa && ba + 6 <= yb && yb <= bb - 6 && (sale.get(a).length === 1 || fb)) ya = yb;      // o a la de quien llega
      return [ya, yb];
    };
    const alturas = new Map(ks.filter(k => junto(k) && !abajo1(k)).map(k => [k, altura(k)]));
    const porPasillo = k => {
      const [a, b] = k, sube = arriba.has(k), sd = sube ? 'a' : 'b';
      const yl = sube ? y0 - 21 - PAS * na.get(k) - PAS / 2 : fondo + 21 + PAS * nb.get(k) + PAS / 2;
      const xDe = n => {                 // por el canal de cada abierta; de frente, por el medio de su caja
        if (!abierta(n) || aElla(n, k)) return cs.get(n).x + cs.get(n).w * pt(n, sd, k);
        if (!frente.has(n, k)) return chx(n, k);
        const B = cajaDe(n, frente.get(n, k)), x_ = sube ? Math.max(B.cx, cs.get(n).x + finPestana(n)) : B.cx;
        return x_ <= B.r - 12 ? x_ : B.cx;
      };
      const xa = xDe(a), xb = xDe(b), borde = (n, x_) => (sube ? techo(n, x_) : cs.get(n).b);
      const x1 = Math.min(xa, xb), x2 = Math.max(xa, xb);
      carril(k, [[xa, borde(a, xa)], [xa, yl], [xb, yl], [xb, borde(b, xb)]], (w, eh) => {
        const xs = sortedKey(rango(Math.trunc(x1 + w / 2 + 6), Math.trunc(x2 - w / 2 - 6) + 1, 12), v => Math.abs(v - (x1 + x2) / 2));
        return (xs.length ? xs : [(x1 + x2) / 2]).flatMap(xx => [yl + 10, yl - 10 - eh].map(yy => new R(xx - w / 2, yy, w, eh)));
      });
    };
    for (const k of [...fls.keys()]) {
      const [a, b] = k, A = cs.get(a), B = cs.get(b);
      if (carrF.has(k)) continue;        // (lo de fuera, al final: sin tramos con lo demás)
      if (arriba.has(k) || abajo.has(k)) porPasillo(k);
      else if (cen.has(a) && cen.get(a).includes(b)) {       // (464) de su lado de arriba o de abajo, junto a la punta
        const xs = A.r - 18 - 12, sube = B.cy < A.cy, yb = (llega.get(b) || []).length <= 1 ? B.cy : yp[1].get(k);
        const ym = eh => ((sube ? A.y : A.b) + yb - eh) / 2;
        carril(k, [[xs, sube ? A.y : A.b], [xs, yb], [B.x, yb]], (w, eh) => [new R(xs + 8, ym(eh), w, eh),
          new R(xs + 8, sube ? yb - 8 - eh : yb + 8, w, eh), new R(xs - 8 - w, ym(eh), w, eh)]);
      } else if (abajo1(k)) {
        carril(k, [[A.cx, A.b], [B.cx, techo(b, B.cx)]], (w, eh) => [new R(A.cx + 10, (A.b + B.y - eh) / 2, w, eh), new R(A.cx - 10 - w, (A.b + B.y - eh) / 2, w, eh)]);
      } else {
        const [ya, yb] = alturas.get(k), xa = A.r, xb = B.x;
        if (Math.abs(ya - yb) < 1) {
          const xm = (xa + xb) / 2;
          carril(k, [[xa, ya], [xb, ya]], (w, eh) => [new R(xm - w / 2, ya - 8 - eh, w, eh), new R(xm - w / 2, ya + 8, w, eh)]);
        } else {                         // un escalón en el hueco: los de un mismo hueco, cada uno por su sitio, sin cruzarse
          const hs = sortedKey(porHueco.get(cp(a)), q => { const [p, s] = alturas.get(q); return [p < s, p < s ? -p : p]; });
          const justo = (xb - xa) / (hs.length + 1) >= PUNTA || xb - xa < SALIDA + PUNTA, [q1, q2] = justo ? [xa, xb] : [xa + SALIDA, xb - PUNTA];
          const xm = q1 + (q2 - q1) * (hs.indexOf(k) + 1) / (hs.length + 1);
          carril(k, [[xa, ya], [xm, ya], [xm, yb], [xb, yb]], (w, eh) => [new R(xm + 8, (ya + yb - eh) / 2, w, eh), new R(xm - 8 - w, (ya + yb - eh) / 2, w, eh),
            new R((xa + xm - w) / 2, ya - 8 - eh, w, eh), new R((xm + xb - w) / 2, yb - 8 - eh, w, eh)]);
        }
      }
    }
    E.dibujarUniones();
    return medida;
  }

  // ───────────────────────── dibujar, medir y verificar ─────────────────────────
  function dibujar(m, o, cajas = 'desplegadas', forma = 'redondeada', hueco = true) {
    const ops = EN_REJILLA.has(m.tipo) ? juntos(m, o) : [];
    if (!ops.length) return dibujarEn(m, o, cajas, forma, hueco);
    // (491) las sueltas, al lado de su ancla: la colocación que mejor se lee; si ninguna cabe o todas se leen peor que con
    // ellas al final, al final
    const prueba = extra => {
      try { return dibujarEn(Object.assign({}, m, extra), o, cajas, forma, hueco); } catch (e) { if (!(e instanceof Error_)) throw e; return e; }
    };
    const al_final = prueba({});
    // en la vertical, también con las cajas de su carpeta en una columna y con las sueltas más anchas; si así no sale o algo estorba, con más sitio para las etiquetas entre carpetas
    const hechas = ops.flatMap(j => (o === 'v' ? [{}, { _columnas_junto: 1 }, { _junto_ancha: 1 }, { _columnas_junto: 1, _junto_ancha: 1 }].map(x => Object.assign({ _junto: j }, x)) : [{ _junto: j }])).flatMap(x => {
      const L = prueba(x);
      return o === 'v' && (L instanceof Error_ || estorbos(L)) ? [L, prueba(Object.assign({ _hueco_bandas: 40 }, x))] : [L];
    }).filter(L => !(L instanceof Error_));
    const mejor = hechas.length ? minKey(hechas, L => [estorbos(L), suma(trazadas(L).map(([, p]) => p.length - 2))]) : null;
    if (mejor && (al_final instanceof Error_ || estorbos(mejor) <= estorbos(al_final))) return mejor;
    if (al_final instanceof Error_) throw al_final;
    return al_final;
  }

  // Lo que se lee mal en un dibujo de arquitectura o de piezas: una flecha por una caja o por el nombre de una zona, dos que
  // comparten punto o tramo, una etiqueta lejos de su flecha o sobre un borde, y los cruces.
  function estorbos(L) {
    const hechas = [];
    let comparte = 0;
    for (const [f, p] of trazadas(L)) {
      comparte += juntas(f, p, hechas);
      for (const [c, v] of anclasDe(f, p)) hechas.push([f, c, v]);
    }
    const c = cruces(L), tramos = trazadas(L).flatMap(([, p]) => pares(p));
    const pegadas = L.rotulos.filter(([, e]) => tramos.some(([a, b]) => e.corta(segRect(a, b, 5.5)))).length;      // una etiqueta, a menos de 6 de una línea
    return 10 * pegadas + 60 * porCaja(L).length + 60 * (L.pestanasCruzadas || []).length + 12 * (L.porDentro || 0) + 10 * (L.lejos ? 1 : 0) + 4 * (L.tapados || 0)
      + 8 * comparte + (c.compartido > 8 ? 20 : 0) + 3 * c.cruces;
  }

  function dibujarEn(m, o, cajas, forma, hueco) {
    const uno = mm => dibujarUno(mm, o, cajas, forma, hueco);
    let L;
    if (o === 'h' && CON_CAMINO.has(m.tipo)) L = hastaQueQuepa(uno, m);
    else if (o === 'h' && EN_REJILLA.has(m.tipo)) {
      try {
        L = uno(m);
      } catch (e) {
        const pide = anchoQuePide(e);
        if (pide === null || pide > ANCHO_H_SIN_SCROLL) throw e;
        L = uno(Object.assign({}, m, { _ancho_h: Math.min(ANCHO_H_SIN_SCROLL, Math.ceil(pide / 8) * 8) }));
      }
    } else L = uno(m);
    if (o === 'h' && (EN_REJILLA.has(m.tipo) || CON_CAMINO.has(m.tipo))) {       // es opcional: si una línea cruza una caja ajena, a ese ancho se ve la vertical (429)
      const pc = porCaja(L);
      if (pc.length) throw new Error_(`no cabe en horizontal sin cruzar una caja (${pc[0]})`);
    }
    verificar(L);
    return L;
  }

  // El ancho que pide un dibujo que no cabe, «(1234 > 960)», o null si el error es otro.
  function anchoQuePide(e) {
    if (!(e instanceof Error_)) throw e;
    const pide = /\((\d+) > \d+\)/.exec(e.message);
    return pide ? Number(pide[1]) : null;
  }

  // Decisión 431: si la horizontal no cabe en 960, se dibuja al ancho que pide (con scroll lateral en la figura).
  function hastaQueQuepa(uno, m) {
    for (let i = 0; i < 6; i++) {
      try {
        return uno(m);
      } catch (e) {
        const pide = anchoQuePide(e);
        if (pide === null || pide > ANCHO_MAX_H || pide <= (m._ancho_h || ANCHO.h)) throw e;
        m = Object.assign({}, m, { _ancho_h: Math.ceil(pide / 8) * 8 + 8 });
      }
    }
    throw new Error_('no cabe en horizontal');
  }

  function dibujarUno(m, o, cajas, forma, hueco) {
    if (CON_CAMINO.has(m.tipo)) return dibujarRamas(m, o, cajas, forma, hueco);
    const coloca = { arquitectura: o === 'v' ? rejillaV : rejilla, piezas: o === 'v' ? rejillaV : rejilla, secuencia, fases }[m.tipo];
    if (!coloca) throw new Error_(`el motor no dibuja el tipo «${m.tipo}»`);
    const L = new Lienzo(m, o, cajas, forma);
    L.hueco = hueco;
    coloca(m, L);
    if (coloca !== rejillaV) return L;
    // (570) con lo que le falta, se prueba a darle sitio (entre filas, entre zonas, a los lados de los contenedores, a la
    // derecha de las cajas o para el nombre de una zona) y se queda lo nuevo solo si mejora
    const peso = X => {
      const hechas = [];
      let corta = 0, comparte = 0;
      for (const [f, p] of trazadas(X)) {
        corta += (cortaPunta(p) ? 1 : 0) + (cortaSalida(p) ? .5 : 0);
        comparte += juntas(f, p, hechas);
        for (const [c, v] of anclasDe(f, p)) hechas.push([f, c, v]);
      }
      const nota = 60 * (X.cruza || 0) + 60 * (X.pestanasCruzadas || []).length + 12 * X.porDentro + 10 * (X.lejos ? 1 : 0) + 4 * (X.tapados || 0) + 6 * corta + 8 * comparte + 3 * cruces(X).cruces;
      return { nota, corta };
    };
    const con = extra => {
      const mm = Object.assign({}, m, { _orden: mejor.ordenPuesto }, extra), c = mm._carriles;
      if (c) mm._ancho_v = ANCHO.v + [c.i, c.d].reduce((t, n) => t + (n ? FUERA + CARRIL * (n - 1) - 2 : 0), 0);
      try {
        const X = new Lienzo(mm, o, cajas, forma);
        X.hueco = hueco;
        coloca(mm, X);
        return X;
      } catch (e) {
        if (!(e instanceof Error_)) throw e;
        return null;
      }
    };
    let mejor = L, va = peso(L), extra = {};
    const prueba = (mas, igual = false) => {
      const nuevo = Object.assign({}, extra, mas), X = con(nuevo);
      if (!X) return false;
      const n = peso(X);
      if (igual ? n.nota > va.nota : n.nota > va.nota - .01) return false;
      mejor = X; va = n; extra = nuevo;
      return true;
    };
    if (!va.nota) return L;
    const carrilesFuera = () => {        // dos por lado o, si no bastan, tres; y luego, solo los que usa
      let hay = false;
      for (const n of [2, 3]) if (mejor.porDentro || (n === 3 && mejor.cruza)) hay = prueba({ _carriles: { i: n, d: n } }) || hay;
      if (hay) prueba({ _carriles: mejor.usan }, true);
    };
    if (L.porDentro) carrilesFuera();
    if (mejor.cruza && prueba({ _columnas: 2, _orden: null })) extra = Object.assign({}, extra, { _orden: mejor.ordenPuesto });
    if (va.corta) prueba({ _hueco_fila: 56 });
    if (mejor.lejos || mejor.tapados || va.corta) prueba({ _hueco_bandas: 40 });
    if (mejor.cruza && prueba({ _calle_dcha: 12 * mejor.cruza }) && mejor.porDentro) carrilesFuera();
    for (let k = 0; mejor.pestanasCruzadas && k < 3; k++) {
      const nombre = mejor.pestanasCruzadas[0], antes = extra._reserva || {};
      const a = prueba({ _reserva: Object.assign({}, antes, { [nombre]: 'i' }) }), b = prueba({ _reserva: Object.assign({}, antes, { [nombre]: 'd' }) });
      if (!a && !b) break;
    }
    return mejor;
  }

  function requiebros(cajas, zonas, flechas, subzonas = []) {
    const zona = n => {
      const c = cajas.get(n);
      const dentro = zonas.filter(z => z.x <= c.cx && c.cx <= z.r && z.y <= c.cy && c.cy <= z.b);
      return dentro.length ? minKey(dentro, z => z.w * z.h) : null;
    };
    const sub = new Map();
    subzonas.forEach(([, ids], k) => ids.forEach(n => sub.set(n, k)));
    const zn = new Map([...cajas.keys()].map(n => [n, zona(n)]));
    const ar = flechas.filter(([a, b]) => cajas.has(a) && cajas.has(b) && a !== b && zn.get(a) !== null && zn.get(a) === zn.get(b) && sub.get(a) === sub.get(b));
    const sal = new Map([...cajas.keys()].map(n => [n, ar.filter(([a]) => a === n).map(([, b]) => b)]));
    const ent = new Map([...cajas.keys()].map(n => [n, ar.filter(([, b]) => b === n).map(([a]) => a)]));
    const lineal = n => sal.get(n).length <= 1 && ent.get(n).length <= 1;
    const out = [];
    for (const n of cajas.keys()) {
      if (!lineal(n) || (ent.get(n).length && lineal(ent.get(n)[0]) && sal.get(ent.get(n)[0]).length === 1)) continue;
      const cad = [n];
      while (sal.get(cad[cad.length - 1]).length === 1 && !cad.includes(sal.get(cad[cad.length - 1])[0]) && lineal(sal.get(cad[cad.length - 1])[0])) cad.push(sal.get(cad[cad.length - 1])[0]);
      if (cad.length < 3) continue;
      const cs = cad.map(x => cajas.get(x));
      const fila = cs.every(c => Math.abs(c.cy - cs[0].cy) < 2), col = cs.every(c => Math.abs(c.cx - cs[0].cx) < 2);
      if (fila || col) continue;
      const z = zn.get(n);
      const cabe = suma(cs.map(c => c.w)) + 24 * (cs.length - 1) <= z.w - 16 || suma(cs.map(c => c.h)) + 24 * (cs.length - 1) <= z.h - 40;
      if (cabe) out.push(cad.join(' → '));
    }
    return out;
  }

  const trazadas = L => L.caminos.filter(([f]) => f.de !== 'inicio');

  // Cuántas veces se cruzan dos flechas que no comparten origen ni destino, y cuánto van por la misma recta.
  function cruces(L) {
    const cam = trazadas(L);
    let comp = 0, n = 0;
    cam.forEach(([f, p], i) => {
      for (const [g, q] of cam.slice(i + 1)) {
        if (f.de === g.de || f.a === g.a) continue;
        for (const [a, b] of pares(p)) for (const [c, d] of pares(q)) {
          const va = a[0] === b[0], vc = c[0] === d[0];
          if (va === vc) {
            const k = va ? 0 : 1;
            if (Math.abs(a[k] - c[k]) < 6) {
              const j = 1 - k;
              comp += Math.max(0, Math.min(Math.max(a[j], b[j]), Math.max(c[j], d[j])) - Math.max(Math.min(a[j], b[j]), Math.min(c[j], d[j])));
            }
          } else {
            const [h, v] = !va ? [[a, b], [c, d]] : [[c, d], [a, b]];
            const x = v[0][0], y = h[0][1];
            if (Math.min(h[0][0], h[1][0]) + 2 < x && x < Math.max(h[0][0], h[1][0]) - 2 && Math.min(v[0][1], v[1][1]) + 2 < y && y < Math.max(v[0][1], v[1][1]) - 2) n += 1;
          }
        }
      }
    });
    return { compartido: pyRound(comp), cruces: n };
  }

  // Las flechas que pasan por una caja que no es ni su origen ni su destino.
  function porCaja(L) {
    return trazadas(L).filter(([f, p]) => pares(p).some(([a, b]) => {
      const s = segRect(a, b, 1);
      for (const [n, c] of L.cajas) if (n !== f.de && n !== f.a && s.corta(new R(c.x + 2, c.y + 2, c.w - 4, c.h - 4))) return true;
      return false;
    })).map(([f]) => `${f.de} > ${f.a}`);
  }

  // Lo que se mide de un dibujo para elegir la colocación que mejor se lee (puntuar).
  function medidas(L, m) {
    const cam = trazadas(L);
    const r = { largo: pyRound(suma(cam.map(([, p]) => largoCamino(p)))), codos: suma(cam.map(([, p]) => p.length - 2)) };
    Object.assign(r, cruces(L));
    r.por_caja = porCaja(L);
    const hueco = (c, a, b) => {
      const s_ = segRect(a, b);
      return (Math.max(0, c.x - s_.r, s_.x - c.r) ** 2 + Math.max(0, c.y - s_.b, s_.y - c.b) ** 2) ** .5;
    };
    r.lejos = L.rotulos.filter(([f, c]) => {
      const hs = [];
      for (const [g, p] of cam) if (g === f) for (const [a, b] of pares(p)) hs.push(hueco(c, a, b));
      return (hs.length ? minL(hs) : 0) > 16;
    }).map(([f]) => f.etiqueta);
    const vec = new Map();
    for (const [f] of cam) {
      if (f.de !== f.a && L.cajas.has(f.de) && L.cajas.has(f.a)) {
        if (!vec.has(f.de)) vec.set(f.de, new Set());
        vec.get(f.de).add(f.a);
        if (!vec.has(f.a)) vec.set(f.a, new Set());
        vec.get(f.a).add(f.de);
      }
    }
    r.aisladas = [];
    for (const [n, vs] of vec) {
      if (vs.size === 1) {
        const v = [...vs][0];
        const a = L.cajas.get(n), b = L.cajas.get(v);
        const pts = rango(0, 41).map(i => [a.cx + (b.cx - a.cx) * i / 40, a.cy + (b.cy - a.cy) * i / 40]);
        const medio = [...L.cajas].filter(([k, c]) => k !== n && k !== v && pts.some(([x, y]) => c.x + 2 < x && x < c.r - 2 && c.y + 2 < y && y < c.b - 2)).map(([k]) => k);
        if (medio.length) r.aisladas.push(`${n} (${v}; en medio, ${medio.join(', ')})`);
      }
    }
    r.requiebros = requiebros(L.cajas, L.zonas_rc, cam.filter(([f]) => !esVuelta(f)).map(([f]) => [f.de, f.a]), m.subzonas || []);
    return r;
  }

  // ── lo que el autor puede mejorar en sus datos: sale al generar (references/lectura.md) ──
  const nombreDe = (m, x) => (x in m.nodos ? m.nodos[x].nombre : nombreDeZona(m, x));

  // Decisiones 466 y 473: valen dos formas, el sí recto y el no a un lado, o la decisión centrada entre sus dos salidas al
  // mismo nivel (464). Aviso solo si el camino recto es el del no: el recto, la salida con «flujo» o, sin ella, la que va a
  // lo siguiente del orden. centradas: las decisiones que la vertical ancha centra en alguna de sus vistas.
  function avisosSiRecto(m, centradas) {
    const dice = (f, re) => re.test((f.etiqueta || '').trim());
    const out = [];
    for (const d of m.orden) {
      if (!m.nodos[d].clases.has('dec') || centradas.has(d)) continue;
      const sale = m.flechas.filter(f => f.de === d && f.a !== d && f.a in m.nodos);
      const sies = sale.filter(f => dice(f, /^s[ií](?!\p{L})/iu)), noes = sale.filter(f => dice(f, /^no(?!\p{L})/iu));
      if (sies.length !== 1 || noes.length !== 1) continue;
      const [si] = sies, [no] = noes;
      const sig = m.orden[m.orden.indexOf(d) + 1];
      const conFlujo = [si, no].filter(f => f.clases.has('flujo'));
      const recto = conFlujo.length === 1 ? conFlujo[0] : [si, no].find(f => f.a === sig);
      if (recto === no) {
        out.push(`«${m.nodos[d].nombre}»: el camino recto es el del no («${no.etiqueta}») y el sí («${si.etiqueta}») es la rama: mejor `
          + 'al revés, con la condición formulada para que el sí siga el flujo, o centrada entre sus dos salidas (decisiones 466 y 473)');
      }
    }
    return out;
  }

  // La vertical que se lee a 375 (con carpetas, todas abiertas): los cruces, lo que sube sin ser vuelta donde hay un
  // camino que seguir, la flecha de más de una pantalla y los puentes de más entre dos carpetas.
  function avisosLectura(L, m) {
    const cam = trazadas(L), out = [], flecha = f => `«${nombreDe(m, f.de)} → ${nombreDe(m, f.a)}»`;
    const n = cruces(L).cruces;
    if (n) out.push(`en la vertical, ${n} ${n > 1 ? 'cruces' : 'cruce'} de flechas: ¿sobra alguna o va a una carpeta?`);
    for (const f of L.cruzan || []) out.push(`en la vertical, la flecha ${flecha(f)} cruza una caja: no hay sitio para rodearla`);
    const ida = cam.filter(([f]) => !esVuelta(f) && !f.de_fuera);
    const encima = f => L.cajas.has(f.de) && L.cajas.has(f.a) && L.cajas.get(f.a).b <= L.cajas.get(f.de).y;
    const suben = CON_CAMINO.has(m.tipo) ? ida.filter(([f]) => encima(f)).map(([f]) => flecha(f)) : [];
    if (suben.length) out.push(`${suben.length > 1 ? 'suben' : 'sube'} ${suben.join(', ')}: lo que sea una vuelta, con «vuelta» en sus datos`);
    const pantalla = ([, p]) => largoCamino(p) * (375 - 32) / L.W / 844;
    const larga = ida.length ? maxKey(ida, pantalla) : null;
    if (larga && pantalla(larga) > 1) {
      out.push(`la flecha ${flecha(larga[0])} mide ${fixed(pantalla(larga), 1).replace('.', ',')} pantallas a 375: se pierde su origen de vista`);
    }
    const zona = zonaDeCada(m), puentes = new Map();
    for (const [f, p] of cam) {
      const a = zona.get(f.de), b = zona.get(f.a);
      if (p.length === 2 || a === undefined || b === undefined || a === b) continue;
      const k = [a, b].sort((x, y) => x - y).join();
      if (!puentes.has(k)) puentes.set(k, new Set());
      puentes.get(k).add(f.de);
    }
    for (const [k, de] of puentes) {
      const [a, b] = k.split(',').map(z => m.zonas[z][0]);
      if (de.size > 2) out.push(`entre «${a}» y «${b}» salen flechas de ${de.size} cajas: dos como mucho, salvo un bus`);
    }
    return out;
  }

  function verificar(L) {
    const niveles = L.m0 !== undefined, m = L.m0 || L.m;
    const nodos = new Set([...L.plano.keys()].filter(k => k.startsWith('nodo\u0000')).map(k => k.slice(5)));
    if (!nodos.size) return;
    // por niveles (483): lo de una carpeta cerrada no se ve; lo demás, todo (una flecha entre dos cerradas, su carril)
    const zona = niveles ? zonaDeCada(m) : new Map();
    const seVe = n => !zona.has(n) || L.abiertas.includes(zona.get(n));
    const falta = m.orden.filter(n => !nodos.has(n) && seVe(n));
    if (falta.length) throw new Error_(`fallo de la skill: «${m.nodos[falta[0]].nombre}» no se dibuja (lo concretado, todo y una vez: decisión 428)`);
    if (CON_CAMINO.has(m.tipo)) flechasDibujadas(L, m, nodos, seVe, niveles);
    if (niveles) saleCuantoAntes(L, m, zona);
    const ids = new Map();
    for (const [nombre, xs] of m.zonas.concat(m.subzonas || [])) ids.set(L.zid(nombre), new Set(xs));
    for (const [z, r] of L.marcos) {
      if (!ids.has(z)) continue;
      const nombre = (m.zona_nombre || {})[z] !== undefined ? m.zona_nombre[z] : z;
      for (const [n, c] of L.cajas) {
        const dentro = r.x - 1 <= c.x && c.r <= r.r + 1 && r.y - 1 <= c.y && c.b <= r.b + 1;
        if (ids.get(z).has(n) && !dentro) throw new Error_(`fallo de la skill: «${m.nodos[n].nombre}» queda fuera de su carpeta «${nombre}» (decisión 428)`);
        if (!ids.get(z).has(n) && n in m.nodos && r.corta(c)) throw new Error_(`fallo de la skill: «${m.nodos[n].nombre}» queda en la carpeta «${nombre}», que no es la suya (decisión 428)`);
      }
    }
  }

  // Cada flecha, dibujada: ella o, por niveles, sus copias (la de una caja suelta a una carpeta abierta, el carril hasta
  // su borde y su unión; la de una zona, a su carpeta: la cerrada o la de dentro, «_…»).
  function flechasDibujadas(L, m, nodos, seVe, niveles) {
    const dibujadas = [...L.planoF.values()].map(f => [f.de, f.a]), corch = m.corchetes || {};
    const es = (x, a) => x === a || (Object.prototype.hasOwnProperty.call(corch, a) && x.startsWith('_'));
    const hecha = f => L.planoF.has(f) || dibujadas.some(([d, a]) => d === f.de && es(a, f.a))
      || dibujadas.some(([d0, k]) => d0 === f.de && dibujadas.some(([d, a]) => d === k && es(a, f.a)));
    const sin = m.flechas.find(f => !hecha(f) && seVe(f.de) && seVe(f.a) && !(f.de === 'inicio' && entraDeFuera(m, f.a)));
    if (sin) throw new Error_(`fallo de la skill: la flecha «${sin.de} > ${sin.a}» no se dibuja (lo concretado, todo y una vez: decisión 428)`);
    // lo de fuera (447): cada bolita y su flecha, hasta su caja o, con su carpeta cerrada, hasta ella
    for (const e of niveles ? m.exterior || [] : []) {
      if (!nodos.has(e.id)) throw new Error_(`fallo de la skill: el punto de fuera «${e.id}» no se dibuja (decisión 447)`);
      if (!(seVe(e.caja) ? hecha(e.flecha) : dibujadas.some(p => p.includes(e.id)))) {
        throw new Error_(`fallo de la skill: la flecha «${e.flecha.de} > ${e.flecha.a}» de fuera no se dibuja (decisión 447)`);
      }
    }
  }

  // ───────────────────────── figura ─────────────────────────
  const VARIANTES_TODAS = [];
  for (const c of VARIANTES.cajas) for (const f of VARIANTES.forma) VARIANTES_TODAS.push([c, f]);
  const claveV = v => v[0] + '|' + v[1];

  function lineaFicha(t) {
    const mm = /^([A-ZÁÉÍÓÚÑÜ0-9 ·\-]{2,})(?:\s*\(([\p{L}\p{N}_]+)\))?\s*:\s*(.*)$/u.exec(t);
    if (t.startsWith('claude:')) return `<li class="d-li-claude">${esc(t.slice(7).trim())}</li>`;
    if (t.startsWith('codigo:')) return `<li class="d-li-codigo"><code>${esc(t.slice(7).trim())}</code></li>`;
    if (mm) {
      const [, bt, color, resto] = mm;
      const c = COLORES.includes(color) ? ` d-b-${color}` : '';
      return `<li><b class="d-bt${c}">${esc(bt.trim())}</b> ${esc(resto)}</li>`;
    }
    return `<li>${esc(t)}</li>`;
  }

  // avisos: lo que el autor puede arreglar en los datos (lista que se rellena); lo lee el comprobador, no el lector.
  const porNiveles = m => CON_CAMINO.has(m.tipo) && (m.zonas.length > 0 || m.exterior.length > 0);

  // Las vistas de una figura por niveles, [nombre, abiertas]: «cerrado»; cada combinación de carpetas abiertas, «b0-2»
  // (con más de MAX_TODAS carpetas, cada una sola), y «todo».
  function vistasNiveles(m) {
    const n = m.zonas.length, todas = rango(0, n);
    if (!n) return [['todo', []]];         // sin carpetas (solo lo de fuera): una vista
    const cs = n <= MAX_TODAS ? rango(1, n).flatMap(r => combinaciones(todas, r)) : todas.map(z => [z]);
    return [['cerrado', []]].concat(cs.map(c => ['b' + c.join('-'), c]), [['todo', todas]]);
  }

  // La vista con que empieza la figura (597): con las carpetas de m.abiertas; con demasiadas para tener esa vista, todas.
  function vistaInicial(m) {
    const ab = m.abiertas || [], v = !ab.length ? 'cerrado' : ab.length === m.zonas.length ? 'todo' : 'b' + ab.join('-');
    return vistasNiveles(m).some(([nombre]) => nombre === v) ? v : 'todo';
  }

  // Con carpetas, por niveles (483): una vista por cada combinación de carpetas abiertas, todas del mismo esqueleto: abrir
  // una la despliega en su sitio, sin mover las demás, y cada flujo va por el lado de su carril. Cada vista, en la variante
  // elegida; la horizontal, la que quepa. Al imprimir, todas abiertas.
  //
  // Hay cosas que dependen de todas las vistas: si alguna cabe en horizontal (h; si no, el motivo), si todas tienen la
  // vertical ancha (va), si la horizontal se desliza (desliza), desde dónde empiezan las horizontales (x y extra, que los da
  // la primera que los tiene: dx y dextra) y si alguna pinta algo nuevo (nuevo, para el botón «Solo lo nuevo»). Dibujándolas todas, salen en «hechos». Con esos hechos (vistas), se dibuja solo la que se
  // ve al empezar; las demás van en «pendientes»: su <div> vacío y la función que da su contenido, el mismo que tendría.
  //
  // Los carriles van a FUERA de las carpetas; si así no cabe algún nombre, más cerca en todas las vistas (justo). Y si la
  // horizontal se pasa de 960 por poco, con menos sitio entre las columnas (estrecha) (570).
  function niveles(m, vistas) {
    if (vistas) return nivelesCon(m, vistas, !!vistas.justo, !!vistas.estrecha);
    let justo = false, r;
    const prueba = estrecha => nivelesCon(m, vistas, justo, estrecha);
    try {
      r = prueba(false);
    } catch (e) {
      if (!(e instanceof Error_)) throw e;
      justo = true;
      r = prueba(false);
    }
    if (r.ancho_h <= ANCHO.h || r.ancho_h > ANCHO.h + 60) return r;
    try {
      const otra = prueba(true);
      return otra.ancho_h <= ANCHO.h ? otra : r;
    } catch (e) {
      if (!(e instanceof Error_)) throw e;
      return r;
    }
  }

  function nivelesCon(m, vistas, justo, estrecha) {
    const op = m.opciones, cajas = op.cajas !== 'desplegadas' ? 'plegadas' : 'desplegadas';
    m = Object.assign({}, m, { _medidas: new Map(), _justo: justo, _estrecha: estrecha });
    const aria = m.descripcion || m.titulo, todas = vistasNiveles(m);
    const inicial = vistaInicial(m), conCarpetas = m.zonas.length > 0;
    // la horizontal, desde donde empieza la cerrada y con sus huecos: abrir una no mueve las de antes
    const modeloDe = (nombre, x, extra) => Object.assign({}, m, { id: `${m.id}-${nombre}`, _x_h: x, _extra_h: extra });
    const dibuja = (mx, o, ab) => esqueleto(mx, o, cajas, op.forma, ab);
    const ancha = (mm, ab) => dibuja(Object.assign({}, mm, { id: mm.id + '-va', _ancho_v: ANCHO_VA }), 'v', ab);
    const sinCruzar = (L, que) => {
      const pc = porCaja(L);
      if (pc.length) throw new Error_(`${que} (${pc[0]})`);
      return L;
    };
    const prueba = (hace, falla) => {
      try { return hace(); } catch (e) { if (!(e instanceof Error_)) throw e; falla(sinFallo(e)); return null; }
    };
    const contenido = (H, Lv, Lh, Lw) => {
      let t = '';
      if (Lh) {
        if (H.desliza) Lh.scroll = true;      // todas a su tamaño: a la misma escala, ninguna carpeta se mueve al abrir otra
        const s = Lh.svg(H.desliza ? 'ancho d-h-scroll' : 'ancho solo-ancho', aria);
        t += Lh.scroll ? `<div class="d-desliza d-h-scroll">${s}</div>` : s;
      } else if (H.h) t += '<p class="d-aviso-h-vista">Con estas carpetas abiertas no cabe en horizontal: se ve en vertical.</p>';
      const cl = Lh ? (H.desliza ? 'vertical d-v-scroll' : 'vertical solo-estrecho') : 'vertical';
      // con la ancha, la de 400 es la del móvil: la página enseña una u otra según su ancho (454)
      t += Lv.svg(cl + (H.va ? ' d-vn' : ''), aria);
      if (H.va) t += Lw.svg(cl + ' d-vw', aria);
      return t;
    };
    const div = (nombre, t, espera = '') => (conCarpetas
      ? `<div class="d-vista" data-vista="${nombre}"${nombre === inicial ? '' : ' hidden'}${espera}>${t}</div>` : t);
    const salida = (H, divs) => ({ svgs: divs.concat([svgsNotas(m, 'v', 'debajo', ANCHO.v, 'vertical')]), estados: conCarpetas ? divs : [],
      sin_h: H.h ? '' : VARIANTES_TODAS.map(v => v.join('-')).join(' '), hueco: false });

    if (vistas) {
      const una = k => {
        const [nombre, ab] = todas[k], mm = modeloDe(nombre, k > vistas.dx ? vistas.x : null, k > vistas.dextra ? vistas.extra : 0);
        return contenido(vistas, dibuja(mm, 'v', ab),
          vistas.h ? prueba(() => sinCruzar(dibuja(mm, 'h', ab), ''), () => {}) : null, vistas.va ? ancha(mm, ab) : null);
      };
      const pendientes = [];
      const divs = todas.map(([nombre], k) => {
        if (!conCarpetas || nombre === inicial) return div(nombre, una(k));
        pendientes.push(() => una(k));
        return div(nombre, '', ` data-pendiente="${vistas.nuevo ? 'nuevo' : ''}"`);
      });
      return Object.assign(salida(vistas, divs), { errores: vistas.motivo ? [vistas.motivo] : [], pendientes });
    }

    const errores = [], hechas = [], H = { h: 0, va: 1, desliza: 0, x: null, dx: 0, extra: 0, dextra: 0 };
    todas.forEach(([nombre, ab], k) => {
      const mm = modeloDe(nombre, H.x, H.extra);
      let Lv;
      try {
        Lv = dibuja(mm, 'v', ab);
      } catch (e) {
        if (!(e instanceof Error_)) throw e;
        const que = !ab.length ? 'las carpetas cerradas' : 'con ' + ab.map(z => `«${m.zonas[z][0]}»`).join(', ') + ' abiertas,';
        throw new Error_(`fallo de la skill: ${que} no cabe en la vertical (${sinFallo(e)})`);
      }
      verificar(Lv);
      const Lh = prueba(() => {
        const L = dibuja(mm, 'h', ab);
        if (!H.x) { H.x = L.X0; H.dx = k; }
        if (!H.extra && L.extra) { H.extra = L.extra; H.dextra = k; }
        return sinCruzar(L, 'no cabe en horizontal sin cruzar una caja');     // es opcional: sin cruzar una caja ajena (429)
      }, e => errores.push(`${nombre}: ${e}`));
      if (Lh) verificar(Lh);
      // la vertical ancha, para el ordenador (454): caben varias columnas; si no cabe, solo la de 400
      const Lw = prueba(() => {
        const L = ancha(mm, ab);
        verificar(L);
        return sinCruzar(L, 'cruza una caja');
      }, e => errores.push(`${nombre}: sin vertical ancha: ${e}`));
      // (474) la horizontal, vista a vista: la que no cabe se ve en vertical (la ancha, si hay sitio); las demás, no
      if (Lh) { H.h = 1; if (Lh.scroll) H.desliza = 1; }
      if (!Lw) H.va = 0;
      hechas.push([nombre, Lv, Lh, Lw]);
    });
    if (justo) H.justo = 1;
    if (estrecha) H.estrecha = 1;
    if (!H.h && errores.length) H.motivo = errores[0];
    const divs = hechas.map(([nombre, ...Ls]) => div(nombre, contenido(H, ...Ls)));
    if (divs.some(t => /class="d-(nodo [^"]*\bnuevo|fl[^"]* d-nuevo)\b/.test(t))) H.nuevo = 1;
    return Object.assign(salida(H, divs), { errores, hechos: conCarpetas ? H : null, ancho_h: Math.max(0, ...hechas.map(h => (h[2] ? h[2].W : 0))),
      leida: hechas[hechas.length - 1][1], centradas: new Set(hechas.flatMap(h => (h[3] ? [...h[3].centradas] : []))) });
  }

  // Las notas en su propio svg, en sus tres tamaños.
  function svgsNotas(m, o, lugar, w, clase) {
    if (!m.notas.length) return '';
    const [grupos, altos] = notasSvg(m, o, w - 16), pref = `${m.id}-n${o}-${lugar}`;
    return TAM_NOTA.map(([t]) => `<svg class="d-notas-svg ${clase}" data-lugar="${lugar}" data-tam="${t}" viewBox="0 0 ${w} ${fg(altos[t] + 16)}" role="img" `
      + `aria-labelledby="${pref}-${t}"><title id="${pref}-${t}">Notas</title>${grupos[t]}</svg>`).join('');
  }

  function dibujos(m, avisos, vistas) {
    if (porNiveles(m)) return niveles(m, vistas);
    const errores = [];
    const dib = { v: new Map(), h: new Map() };
    const sustituidas = new Set();
    for (const v of VARIANTES_TODAS) {
      try {
        dib.v.set(claveV(v), dibujar(m, 'v', v[0], v[1]));
      } catch (e) {
        if (!(e instanceof Error_)) throw e;
        if (v[1] === 'redondeada') throw new Error_(`fallo de la skill: no sabe dibujar la vertical (${sinFallo(e)})`);
        if (!dib.v.has(claveV([v[0], 'redondeada']))) continue;
        dib.v.set(claveV(v), dib.v.get(claveV([v[0], 'redondeada'])));
        sustituidas.add(claveV(v));
        avisos.push(`la croqueta no cabe en la vertical (${v.join(', ')}: ${e.message}); con «Croqueta» se ve redondeada`);
      }
    }
    for (const v of VARIANTES_TODAS) {
      try {
        dib.h.set(claveV(v), dibujar(m, 'h', v[0], v[1]));
      } catch (e) {
        if (!(e instanceof Error_)) throw e;
        errores.push(`${claveV(v) === claveV(VARIANTES_TODAS[0]) ? '' : v.join(', ') + ': '}${e.message}`);
      }
    }
    const hs = [...dib.h.values()];
    const hueco = hs.length > 0 && hs.every(L => L.notas_dentro);
    if (hs.length && !hueco && hs.some(L => L.notas_dentro)) {
      for (const k of [...dib.h.keys()]) { const v = k.split('|'); dib.h.set(k, dibujar(m, 'h', v[0], v[1], false)); }
    }
    const aria = m.descripcion || m.titulo;
    const hayH = dib.h.size > 0;
    const desliza = [...dib.h.values()].some(L => L.scroll);
    const clH = L => (L.scroll ? 'ancho d-h-scroll' : 'ancho solo-ancho');
    const clV = Lh => (Lh !== undefined ? (Lh.scroll ? 'vertical d-v-scroll' : 'vertical solo-estrecho') : 'vertical');
    const envuelve = (L, t) => (L.scroll ? `<div class="d-desliza d-h-scroll">${t}</div>` : t);
    const ponDatos = (s, v) => reemplazaUno(s, '<svg ', `<svg data-cajas="${v[0]}" data-forma="${v[1]}" `);

    const svgNotas = (o, lugar) => svgsNotas(m, o, lugar, lugar === 'debajo' ? ANCHO[o] : ANCHO_LADO,
      o === 'h' ? (lugar === 'debajo' ? 'ancho ' : '') + (desliza ? 'd-h-scroll' : 'solo-ancho')
        : (hayH ? 'vertical ' + (desliza ? 'd-v-scroll' : 'solo-estrecho') : 'vertical'));

    let svgs = [];
    if (hayH) {
      svgs.push('<div class="d-fila">' + VARIANTES_TODAS.filter(v => dib.h.has(claveV(v))).map(v => {
        const L = dib.h.get(claveV(v));
        return envuelve(L, ponDatos(L.svg(clH(L), aria), v));
      }).join('') + svgNotas('h', 'lado') + '</div>' + svgNotas('h', 'debajo'));
    }
    const svgV = v => {
      const L = dib.v.get(claveV(v));
      let s = L.svg(clV(dib.h.get(claveV(v))), aria);
      if (sustituidas.has(claveV(v))) {
        s = reemplazaTodo(s, `${L.pref}-`, `${L.pref}-cr-`);
        s = reemplazaUno(s, '<svg ', '<svg data-forma-dibujo="redondeada" ');
      }
      return ponDatos(s, v);
    };
    svgs = svgs.concat(VARIANTES_TODAS.filter(v => dib.v.has(claveV(v))).map(svgV));
    const sinH = VARIANTES_TODAS.filter(v => !dib.h.has(claveV(v))).map(v => `${v[0]}-${v[1]}`).join(' ');
    svgs.push(svgNotas('v', 'debajo'));
    if (desliza) svgs = svgs.map(t => reemplazaTodo(reemplazaTodo(t, 'solo-ancho', 'd-h-scroll'), 'solo-estrecho', 'd-v-scroll'));
    return { svgs, estados: [], sin_h: sinH, errores, hueco, leida: dib.v.get(claveV(VARIANTES_TODAS[0])), centradas: new Set() };
  }

  const sinFallo = e => (e.message.startsWith('fallo de la skill: ') ? e.message.slice('fallo de la skill: '.length) : e.message);

  // La <figure> de un modelo preparado. Con carpetas, «vistas» lleva los hechos de cada dibujo (dos, si hay chips) y va
  // entera, con los hechos en vistas.hechos; si se le dan en vistas.dados, dibuja solo lo que se ve al empezar y deja en
  // vistas.pendientes, en su orden, lo que falta de cada <div data-pendiente>.
  function figura(m, tema = '', avisos = [], vistas = {}) {
    const conChips = m.orden.some(n => m.nodos[n].chip);
    const nodosSin = Object.create(null);
    for (const k of m.orden) nodosSin[k] = Object.assign({}, m.nodos[k], { chip: '' });
    const sin = Object.assign({}, m, { nodos: nodosSin });
    const dados = vistas.dados || [];
    const d = dibujos(m.opciones.chips || !conChips ? m : sin, avisos, dados[0]);
    let svgs = d.svgs;
    const { estados, sin_h: sinH, errores, hueco } = d;
    if (d.leida) avisos.push(...avisosSiRecto(m, d.centradas), ...avisosLectura(d.leida, m));
    let pendientes = d.pendientes || [];
    const hechos = [d.hechos];
    if (conChips) {
      const si = m.opciones.chips ? 'si' : 'no';
      const otro = dibujos(Object.assign({}, si === 'si' ? sin : m, { id: m.id + '-k' }), [], dados[1]), no = si === 'si' ? 'no' : 'si';
      const marca = (trozos, v) => trozos.map(t => t.replace(/^<div |<svg /g, x => `${x}data-chips="${v}" `));
      const dentro = (fs, v) => fs.map(f => () => reemplazaTodo(f(), '<svg ', `<svg data-chips="${v}" `));
      svgs = marca(svgs, si).concat(marca(otro.svgs, no));
      pendientes = dentro(pendientes, si).concat(dentro(otro.pendientes || [], no));
      hechos.push(otro.hechos);
    }
    vistas.pendientes = pendientes;
    if (hechos[0]) vistas.hechos = hechos;
    const op = m.opciones;
    const cab = [`<p class="d-antetitulo">${esc(m.antetitulo)}</p>`];
    if (m.titulo) cab.push(`<p class="d-titulo">${esc(m.titulo)}</p>`);
    if (m.descripcion) {
      const i = m.descripcion.indexOf('. ');
      const primera = i < 0 ? m.descripcion : m.descripcion.slice(0, i), resto = i < 0 ? '' : m.descripcion.slice(i + 2);
      cab.push(`<p class="d-desc"><span class="d-desc-1">${esc(primera + (resto ? '.' : ''))}</span>`
        + (resto ? `<span class="d-desc-resto"> ${esc(resto)}</span>` : '') + '</p>');
    }
    const pasos = m.recorrido;
    const hayFichas = Object.keys(m.fichas).length > 0;
    const conVistas = estados.length > 0;
    const ayuda = hayFichas || pasos.length || conVistas ? '<p class="d-ayuda">'
      + (conVistas ? 'Pulsa una carpeta para abrirla en su sitio; su nombre la vuelve a cerrar. ' : '')
      + 'Pulsa un elemento para ver su ficha; pasa el ratón o llega con el tabulador para resaltar su recorrido. Escape la cierra.'
      + (pasos.length ? ' «Recorrer» lo cuenta paso a paso, con ← y →.' : '') + '</p>' : '';
    let pasosHtml = '';
    if (pasos.length) {
      const paso = p => ('nodo' in p ? `<div data-paso-nodo="${p.nodo}">${esc(p.texto)}</div>`
        : `<div data-paso-de="${p.de}" data-paso-a="${p.a}">${esc(p.texto)}</div>`);
      pasosHtml = '<div class="d-pasos" hidden>' + pasos.map(paso).join('') + '</div>';
    }
    let fichas = '';
    if (hayFichas) {
      const f = [];
      for (const nid of m.orden) {
        if (!Object.prototype.hasOwnProperty.call(m.fichas, nid)) continue;
        const [resumen, lineas] = m.fichas[nid];
        const cuerpo = (resumen ? `<p>${esc(resumen)}</p>` : '') + (lineas.length ? '<ul>' + lineas.map(lineaFicha).join('') + '</ul>' : '');
        const chip = m.nodos[nid].chip;
        const tipo = chip ? ` data-tipo="${esc(chip)}"` : '';
        f.push(`<div data-ficha="${nid}" data-nombre="${esc(m.nodos[nid].nombre)}"${tipo}>${cuerpo}</div>`);
      }
      fichas = '<div class="d-fichas" hidden>' + f.join('') + '</div>';
    }
    if (conVistas) {        // la ficha de cada bloque cerrado (lo que lleva dentro), para el foco y el lector de pantalla
      const f = m.zonas.map(([nombre, ids], z) => `<div data-ficha="_b${z}" data-nombre="${esc(nombre)}"><p>`
        + `${esc(ids.filter(i => !m.nodos[i].clases.has('accion')).map(i => m.nodos[i].nombre).join(', '))}.</p></div>`);
      // y la de cada carril que agrega varios flujos: cuáles son, al pulsar su etiqueta (437)
      const [nodosC, , carriles] = grafoCarpetas(m), tit = k => (nodosC.get(k).bloque !== undefined ? m.zonas[nodosC.get(k).bloque][0] : nodosC.get(k).nombre);
      for (const [[a, b], fs] of carriles) {
        if (fs.length < 2) continue;
        f.push(`<div data-ficha="${a}&gt;${b}" data-nombre="${esc(`${tit(a)} → ${tit(b)}`)}"><ul>`
          + fs.map(x => `<li>${esc(`${nombreDe(m, x.de)} → ${nombreDe(m, x.a)}${x.etiqueta ? ': ' + x.etiqueta : ''}`)}</li>`).join('') + '</ul></div>');
      }
      fichas = (fichas ? fichas.slice(0, -'</div>'.length) : '<div class="d-fichas" hidden>') + f.join('') + '</div>';
    }
    const [izq, der] = m.pie.length ? m.pie.concat(['', '']).slice(0, 2) : ['', ''];
    const recuento = `<span class="d-recuento">${der ? '· ' : ''}${m.orden.length} NODOS · ${m.flechas.length} FLECHAS</span>`;
    const vacio = der ? '' : ' class="d-vacio"';
    const pie = `<div class="d-pie${izq || der ? '' : ' d-pie-vacio'}"><span>${esc(izq)}</span>`
      + `<span${vacio}>${esc(der)}${der ? ' ' : ''}${recuento}</span></div>`;
    const nuevo = m.orden.some(n => m.nodos[n].clases.has('nuevo')) || m.flechas.some(f => f.clases.has('nuevo'));
    let attr = hayFichas || pasos.length || nuevo || conVistas ? ' data-diagrama' : '';
    // cuántas carpetas: todas abiertas es «todo»; y la vista con que empieza
    if (conVistas) attr += ` data-carpetas="${m.zonas.length}" data-vista-inicial="${vistaInicial(m)}"`;
    if (pasos.length) attr += ' data-modo="recorrer"';
    let no = Object.keys(CASILLAS).filter(k => !op[k]).map(k => `d-no-${k}`).join(' ');
    let datos = SELECTORES.map(k => ` data-d-${k}="${op[k]}"`).join('');
    if (tema) datos += ` data-d-tema="${esc(tema)}"`;
    if (hueco && m.notas.length) no += ' d-hueco';
    for (const e of errores) avisos.push(`sin horizontal: ${e}`);
    let avisoH = '';
    if (sinH) {
      datos += ` data-sin-h="${sinH}" data-sin-horizontal="${esc(errores.length ? errores[0] : '')}"`;
      avisoH = '<p class="d-aviso-h" role="note">No cabe en horizontal a este ancho: se ve en vertical.</p>';
    }
    const leyenda = (m.cauces || []).length >= 2 ? '<p class="d-cauces" role="note">' + m.cauces.map(([n, c]) =>
      `<span class="d-cauce"><span class="d-cauce-m d-c-${c}" aria-hidden="true"></span>${esc(n)}</span>`).join('') + '</p>' : '';
    if ((m.puntos_clave || []).length) {
      const zn = m.zona_nombre || {};
      const pk = m.puntos_clave.map(p => ({
        texto: p.texto,
        nodos: p.donde.filter(x => x.length === 1 && x[0] in m.nodos).map(x => x[0]),
        zonas: p.donde.filter(x => x.length === 1 && Object.prototype.hasOwnProperty.call(zn, x[0])).map(x => zn[x[0]]),
        flechas: p.donde.flatMap(x => pares(x).map(([a, b]) => [a, b]))
      }));
      datos += ` data-puntos-clave="${esc(pyJson(pk))}"`;
      // de cada nodo, su bloque cerrado: una flecha entre bloques se ve en las vistas de los bloques
      if (conVistas) datos += ` data-bloque-de="${esc(pyJson(new Map([...zonaDeCada(m)].map(([n, k]) => [n, `_b${k}`]))))}"`;
    }
    return `<figure class="diagrama d-gen ${no}" id="${m.id}"${attr}${datos} data-marca-on="auto">`
      + `<div class="d-cabecera">${cab.join('')}</div>` + leyenda + ayuda + avisoH + svgs.join('') + pie + fichas + pasosHtml + '</figure>';
  }

  // ───────────────────────── el modelo que incrusta Python ─────────────────────────
  // El modelo llega como lo dicen los datos, validado y en su orden (generar_diagrama.modelo_json). Lo que se deduce para
  // dibujarlo sale de aquí: las carpetas con todos sus nodos, el orden, las flechas a una zona, el color de los cauces
  // y el recorrido de una figura que no trae el suyo.
  function preparar(datos) {
    const m = Object.assign({}, datos);
    const conClases = x => Object.assign({}, x, { clases: new Set(x.clases) });
    m.nodos = Object.create(null);
    for (const n of datos.nodos) m.nodos[n.id] = conClases(n);
    m.orden = datos.nodos.map(n => n.id);
    m.flechas = datos.flechas.map(conClases);
    m.exterior = (datos.exterior || []).map(e => Object.assign({}, e, { flecha: conClases(e.flecha) }));
    for (const f of m.flechas) {
      if (!f.linea && (f.clases.has('principal') || f.clases.has('flujo'))) f.linea = 'acento';
      if (f.clases.has('claude')) f.clases.add('cursiva').add('vuelta');
    }
    ponerCauces(m);
    const arbol = arbolDeZonas(m, datos.zonas);
    if (CON_CAMINO.has(m.tipo)) [m.orden, m.vuelven] = ordenTopologico(m, arbol);
    else { m.orden = zonasSeguidas(m); m.vuelven = []; }
    // una flecha a una zona (decisión 420) actúa sobre sus pasos (sin las acciones) y llega a su carpeta
    m.corchetes = {};
    for (const { a } of m.flechas) {
      if (a !== 'inicio' && !(a in m.nodos)) m.corchetes[a] = [m.zona_nombre[a], arbol.nodos(a).filter(n => !m.nodos[n].clases.has('accion'))];
    }
    // los carriles (decisión 439), entre los bloques de dos carpetas de primer nivel (o un nodo fuera de ellas)
    const bloque = x => { const k = m.zona_ids.indexOf(x); return k < 0 ? x : `_b${k}`; };
    m.carriles = new Map((datos.carriles || []).map(([a, b, texto]) => [bloque(a) + '\u0000' + bloque(b), texto]));
    if (!m.recorrido.length) {               // sin recorrido, el del concepto que fluye: los nodos de sus flechas «flujo»
      const fl = m.flechas.filter(f => f.clases.has('flujo') && f.de !== 'inicio');
      const ids = new Set(fl.flatMap(f => [f.de, f.a]));
      m.recorrido = [...ids].filter(n => n in m.nodos).map(nodo => ({ nodo, texto: '' }));
    }
    return m;
  }

  // Cauces (cauce=X en las flechas): el del flujo, en el color del camino (acento); los demás, en segundo, morado, verde y
  // gris, por orden; la línea que dan los datos manda.
  function ponerCauces(m) {
    const todos = [...new Set(m.flechas.filter(f => f.cauce).map(f => f.cauce))];
    const fl = m.flechas.find(f => f.cauce && f.clases.has('flujo')), delFlujo = fl && fl.cauce;
    const colores = ['segundo', 'morado', 'verde', 'gris'];
    m.cauces = (delFlujo ? [[delFlujo, 'acento']] : []).concat(todos.filter(c => c !== delFlujo).map((c, i) => [c, colores[i] || 'gris']));
    const color = new Map(m.cauces);
    for (const f of m.flechas) if (f.cauce && !f.linea) f.linea = color.get(f.cauce);
  }

  // Las zonas como las escriben los datos ([id, nombre, lo que nombra: nodos y zonas de dentro]) → en m.zonas las de
  // primer nivel y en m.subzonas las de dentro, cada una con todos sus nodos en orden. Devuelve el árbol: sus raíces, los
  // hijos de cada zona y los nodos de cada unidad (un nodo o una zona).
  function arbolDeZonas(m, zonas) {
    const esZona = new Set(zonas.map(z => z[0]).filter(id => id && !(id in m.nodos)));
    const clave = ([id], k) => (esZona.has(id) ? id : `_z${k}`);
    const hijos = new Map(zonas.map((z, k) => [clave(z, k), z[2]]));
    const nodos = u => (u in m.nodos ? [u] : hijos.get(u).flatMap(nodos));
    m.zona_madre = {};
    for (const [id, , ids] of zonas) for (const x of ids) if (esZona.has(x)) m.zona_madre[x] = id;
    const dentro = ([id]) => Object.prototype.hasOwnProperty.call(m.zona_madre, id);
    const conNodos = z => [z[1], z[2].flatMap(nodos)];
    m.zonas = zonas.filter(z => !dentro(z)).map(conNodos);
    m.subzonas = zonas.filter(dentro).map(conNodos);
    m.zona_ids = zonas.filter(z => !dentro(z)).map(z => z[0]);
    m.zona_ids_todas = zonas.map(z => z[0]).filter(id => id);
    m.zona_nombre = Object.fromEntries(zonas.filter(z => z[0]).map(z => [z[0], z[1]]));
    return { raices: zonas.map(clave).filter((_, k) => !dentro(zonas[k])), hijos, nodos };
  }

  // Los tipos sin camino: el orden de los datos, cada zona seguida.
  function zonasSeguidas(m) {
    let orden = m.orden;
    for (const [, ids] of m.subzonas.concat(m.zonas)) {
      const grupo = new Set(ids), nuevo = new Set();
      for (const n of orden) {
        if (grupo.has(n)) orden.filter(x => grupo.has(x)).forEach(x => nuevo.add(x));
        else nuevo.add(n);
      }
      orden = [...nuevo];
    }
    return orden;
  }

  // Las unidades, por los arcos; a igualdad, por prioridad; un ciclo se rompe por la de menor prioridad que quede.
  function porArcos(unidades, arcos, prioridad) {
    const pre = new Map(unidades.map(u => [u, arcos.filter(([, b]) => b === u).map(([a]) => a)]));
    const out = new Set();
    let quedan = unidades;
    while (quedan.length) {
      const libres = quedan.filter(u => pre.get(u).every(a => out.has(a)));
      const u = minKey(libres.length ? libres : quedan, prioridad);
      out.add(u);
      quedan = quedan.filter(x => x !== u);
    }
    return [...out];
  }

  // El orden de los nodos (decisión 428): las carpetas de primer nivel y los nodos sueltos, por las flechas de ida (sin
  // las vueltas; de un par con flechas en los dos sentidos, la que lleva más ida o, a igualdad, la que sale de lo que va
  // antes en los datos); el primero, lo de «inicio». Dentro de cada carpeta, lo mismo con sus nodos y sus zonas de dentro
  // (cada una, seguida). El orden de los datos solo desempata. Devuelve [orden, lo que vuelve: los nodos de las flechas
  // que van de una carpeta a otra de antes].
  function ordenTopologico(m, { raices, hijos, nodos }) {
    const datos = new Map(m.orden.map((n, i) => [n, i]));
    const dentro = new Map();
    for (const u of raices) for (const n of nodos(u)) if (!dentro.has(n)) dentro.set(n, u);
    const fIni = m.flechas.find(f => f.de === 'inicio'), ini = fIni ? fIni.a : null;
    const ida = m.flechas.filter(f => f.de in m.nodos && f.a in m.nodos && !esVuelta(f) && f.de !== f.a);

    const ordena = todas => {
      const unidades = todas.filter(u => nodos(u).length), de = new Map();
      for (const u of unidades) for (const n of nodos(u)) de.set(n, u);
      const primero = new Map(unidades.map(u => [u, minL(nodos(u).map(n => datos.get(n)))]));
      const cuenta = new Map();              // de → a → cuántas flechas de ida
      for (const f of ida) {
        const a = de.get(f.de), b = de.get(f.a);
        if (a === undefined || b === undefined || a === b) continue;
        if (!cuenta.has(a)) cuenta.set(a, new Map());
        cuenta.get(a).set(b, (cuenta.get(a).get(b) || 0) + 1);
      }
      const arcos = [];
      for (const [a, ds] of cuenta) for (const [b, c] of ds) {
        const r = (cuenta.get(b) || new Map()).get(a) || 0;
        if (!r || cmp([c, -primero.get(a)], [r, -primero.get(b)]) > 0) arcos.push([a, b]);
      }
      return porArcos(unidades, arcos, u => [!nodos(u).includes(ini), primero.get(u)])
        .flatMap(u => (u in m.nodos ? [u] : ordena(hijos.get(u))));
    };
    const orden = [...new Set(ordena(raices.concat(m.orden.filter(n => !dentro.has(n)))).concat(m.orden))];
    const primero = new Map();               // dónde empieza cada carpeta
    orden.forEach((n, i) => { const u = dentro.get(n) || n; if (!primero.has(u)) primero.set(u, i); });
    const vuelven = new Set();
    for (const { de, a } of m.flechas) {
      if (dentro.has(de) && dentro.has(a) && primero.get(dentro.get(de)) > primero.get(dentro.get(a))) vuelven.add(de).add(a);
    }
    return [orden, [...vuelven]];
  }

  // ───────────────────────── en la página ─────────────────────────
  // Cada contenedor (figure.d-motor) se sustituye por su figura. Lo que el documento cambió en el contenedor al
  // generarse (estilo_proyecto.aplicar_diagramas: los ajustes data-d-*, el tema y la tarjeta) pasa a la figura.
  // Al lector no se le enseña ningún error, ni en la página ni en la consola: si la figura no se puede dibujar, el
  // contenedor se queda oculto con el motivo en data-motor-error; los avisos, en data-motor-avisos (una lista JSON). Los
  // dos los lee comprobar_diagramas.py.
  // Una figura con carpetas, de entrada, dibuja solo lo que se ve; cada combinación, la primera vez que se abre (ponerVista).
  // Para eso el contenedor lleva en data-motor-vistas los hechos que dependen de todas, que escribe el generador al abrir
  // la página. Sin ellos, o con sfMotorEntero (el comprobador), se dibujan todas al cargar, y quedan en la figura.
  function ponerVista(div) {
    const hace = div._vista;
    if (!hace) return !div.hasAttribute('data-motor-error');
    div._vista = null;
    try {
      div.innerHTML = hace();
    } catch (e) {
      div.setAttribute('data-motor-error', String(e && e.message || e));
      return false;
    }
    div.removeAttribute('data-pendiente');
    const fig = div.parentElement;
    if (fig && fig._alDibujar) fig._alDibujar(div);
    return true;
  }
  // Lo que falta por dibujar dentro de algo (o solo una de las combinaciones): para buscar, anotar, guardar o imprimir.
  function completar(raizDom, vista) {
    (raizDom || document).querySelectorAll('.d-vista[data-pendiente]').forEach(d => { if (!vista || d.dataset.vista === vista) ponerVista(d); });
  }

  function montar(cont) {
    const fuente = cont.querySelector('script.d-modelo');
    if (!fuente || cont.hasAttribute('data-motor-error')) return;
    let m;
    const avisos = [], vistas = {}, anotado = cont.getAttribute('data-motor-vistas');
    let html;
    try {
      if (anotado && !raiz.sfMotorEntero) vistas.dados = JSON.parse(anotado);
      m = preparar(JSON.parse(fuente.textContent));
      m.id = cont.id || m.id;
      html = figura(m, cont.getAttribute('data-d-tema') || '', avisos, vistas);
    } catch (e) {
      cont.setAttribute('data-motor-error', String(e && e.message || e));
      cont.style.display = 'none';
      return;
    }
    const t = cont.ownerDocument.createElement('template');
    t.innerHTML = html;
    const fig = t.content.firstElementChild;
    for (const a of [...cont.attributes]) {
      if (a.name.startsWith('data-d-')) fig.setAttribute(a.name, a.value);
    }
    if (!cont.hasAttribute('data-d-tema')) fig.removeAttribute('data-d-tema');
    for (const k of Object.keys(CASILLAS)) fig.classList.toggle(`d-no-${k}`, cont.classList.contains(`d-no-${k}`));
    if (avisos.length) fig.setAttribute('data-motor-avisos', JSON.stringify([...new Set(avisos)]));
    if (vistas.pendientes.length) {
      fig.querySelectorAll(':scope > .d-vista[data-pendiente]').forEach((d, k) => { d._vista = vistas.pendientes[k]; });
      // el orden en que salen las cajas con todas las combinaciones dibujadas: las sueltas y, carpeta a carpeta, las suyas
      const zona = zonaDeCada(m), deZona = k => m.orden.filter(n => zona.get(n) === k);
      fig._orden = deZona(undefined).concat(m.zonas.flatMap((_, k) => deZona(k)));
    }
    if (vistas.hechos) {
      const hechos = JSON.stringify(vistas.hechos);
      fig.setAttribute('data-motor-vistas', hechos);
      if (anotado && anotado !== hechos) fig.setAttribute('data-motor-error', 'lo que el documento trae anotado de sus carpetas no es de este motor: hay que volver a generarlo');
    }
    cont.replaceWith(fig);
  }

  function iniciar(raizDom) {
    (raizDom || document).querySelectorAll('figure.d-motor').forEach(montar);
  }

  // interno: piezas sueltas, para las pruebas (tests/motor_lienzo.js)
  const interno = { R, esqueleto, verificar, vistasNiveles, porNiveles, grafoCarpetas, capasCarpetas, ramasLaterales,
    ramasFinales, fueraDelCamino, pasosSecuencia, requiebros, aLoLargo };
  const api = { figura, preparar, dibujar, medidas, Error: Error_, fg, f1, f0, pyRound, iniciar, montar, ponerVista, completar, interno };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document !== 'undefined') {
    raiz.sfMotor = api;
    // Antes de que diagramas.js monte las figuras: las que ya están en la página, ahora; las demás, al acabar de cargar
    // (este listener se registra antes que el de diagramas.js, que se carga después); y la sección nueva al ponerse al
    // día la página, antes que diagramas.js (se registra antes).
    iniciar();
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => iniciar());
    // Al imprimir se ve todo abierto.
    const imprimir = () => completar(document, 'todo');
    addEventListener('beforeprint', imprimir);
    matchMedia('print').addEventListener('change', e => { if (e.matches) imprimir(); });
    (raiz.sfAlActualizar = raiz.sfAlActualizar || []).push({ nombre: 'motor-diagramas', reiniciar: nueva => iniciar(nueva) });
  }
})(typeof window !== 'undefined' ? window : globalThis);
