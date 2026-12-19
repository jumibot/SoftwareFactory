// El motor de los diagramas (skill diagramas, assets/motor.js) para las pruebas que miran un dibujo suelto, no la figura
// entera: lee por la entrada una petición JSON por línea y contesta con una línea ({ok} o {error}). Lo usa motor_py.py.
'use strict';
const path = require('path');
const motor = require(path.join(__dirname, '..', 'skills', 'diagramas', 'assets', 'motor.js'));
const I = motor.interno;

// los ajustes que el motor pone al dibujar cada vista (el ancho, desde dónde empieza la horizontal…), con su nombre de aquí
const preparar = ({ modelo, extra }) => Object.assign(motor.preparar(modelo), { _medidas: new Map() }, extra);
const lienzos = [];
// el motor decide el margen de los carriles para todas las vistas de la figura: más cerca si en alguna no cabe algo (570)
const justas = new Map();
function conMargen(p) {
  const clave = JSON.stringify([p.modelo, p.cajas, p.forma]);
  if (!justas.has(clave)) {
    const m = preparar(p);
    let justo = false;
    try { for (const [, ab] of I.porNiveles(m) ? I.vistasNiveles(m) : []) I.esqueleto(m, 'v', p.cajas, p.forma, ab); } catch (e) {
      if (!(e instanceof motor.Error)) throw e;
      justo = true;
    }
    justas.set(clave, justo);
  }
  return Object.assign(preparar(p), { _justo: justas.get(clave) });
}
const rect = r => [r.x, r.y, r.w, r.h];
const deMapa = (mapa, valor = x => x) => Object.fromEntries([...mapa].map(([k, v]) => [k, valor(v)]));
const suelta = x => JSON.parse(JSON.stringify(x, (k, v) => (v instanceof Set ? [...v] : v instanceof Map ? [...v] : v)));

function contar(L) {
  const ids = new Map();                     // cada flecha, una vez: «la misma» sigue siendo la misma en Python
  const flecha = f => { if (!ids.has(f)) ids.set(f, ids.size); return ids.get(f); };
  const caminos = L.caminos.map(([f, p]) => [flecha(f), p]), rotulos = L.rotulos.map(([f, r]) => [flecha(f), rect(r)]);
  lienzos.push(L);
  return { id: lienzos.length - 1, H: L.H, W: L.W, scroll: L.scroll, extra: L.extra || 0, X0: L.X0 === undefined ? null : L.X0,
    cajas: deMapa(L.cajas, rect), marcos: deMapa(L.marcos, rect), zonas_rc: L.zonas_rc.map(rect), radio: deMapa(L.radio),
    pestanas: deMapa(L.pestanas), centradas: [...L.centradas], capa_zonas: [...L.capa_zonas.keys()], zid_de: deMapa(L.zid_de),
    flechas_svg: L.flechas, etiquetas: L.etiquetas, nodos_de: deMapa(L.nodos_de), nodos_svg: L.emitirNodos(),
    caminos, rotulos, flechas: [...ids.keys()].map(suelta),
    nodos: L.m.orden.map(n => suelta(L.m.nodos[n])), medidas: motor.medidas(L, L.m), svg: L.svg('vertical', 'x') };
}

const ordenes = {
  preparar: p => { const m = preparar(p); return suelta(Object.assign({}, m, { nodos: m.orden.map(n => m.nodos[n]), flechas: m.flechas })); },
  dibujar: p => {                            // por niveles, con todas las carpetas abiertas
    const m = conMargen(p);
    return contar(I.porNiveles(m) ? I.esqueleto(m, p.o, p.cajas, p.forma, m.zonas.map((_, z) => z)) : motor.dibujar(m, p.o, p.cajas, p.forma));
  },
  esqueleto: p => contar(I.esqueleto(conMargen(p), p.o, p.cajas, p.forma, p.abiertas)),
  // verifica un dibujo ya hecho, antes estropeado a propósito: sin una pieza, con una caja en otro sitio u otro camino
  verificar: ({ id, quita, cajas = {}, caminos = [] }) => {
    const L = lienzos[id];
    if (quita === 'flecha') L.planoF.delete([...L.planoF.keys()][0]);
    else if (quita) L.plano.delete(`nodo\u0000${quita}`);
    for (const [n, r] of Object.entries(cajas)) L.cajas.set(n, new I.R(...r));
    for (const [i, p] of caminos) L.caminos[i] = [L.caminos[i][0], p];
    I.verificar(L);
    return true;
  },
  vistas: p => I.vistasNiveles(preparar(p)),
  porNiveles: p => I.porNiveles(preparar(p)),
  carpetas: p => {
    const [nodos, orden, carriles] = I.grafoCarpetas(preparar(p));
    return { nodos: deMapa(nodos, suelta), orden, carriles: [...carriles].map(([k, fs]) => [k, fs.map(suelta)]), capas: deMapa(I.capasCarpetas(orden, [...carriles.keys()])) };
  },
  avisos: p => { const out = []; motor.figura(preparar(p), '', out); return out; },
  ramasLaterales: p => I.ramasLaterales(preparar(p)),
  ramasFinales: p => I.ramasFinales(preparar(p)),
  fueraDelCamino: p => I.fueraDelCamino(preparar(p)),
  pasosSecuencia: p => I.pasosSecuencia(preparar(p)).map(({ f, e }) => [suelta(f), e && e.id]),
  requiebros: p => I.requiebros(new Map(Object.entries(p.cajas).map(([n, r]) => [n, new I.R(...r)])), p.zonas.map(r => new I.R(...r)), p.flechas),
  aLoLargo: p => I.aLoLargo(p.camino, new I.R(...p.caja)),
};

let resto = '';
process.stdin.setEncoding('utf8').on('data', t => {
  const lineas = (resto + t).split('\n');
  resto = lineas.pop();
  for (const l of lineas) {
    const p = JSON.parse(l);
    let r;
    try {
      r = { ok: ordenes[p.orden](p) };
    } catch (e) {
      r = { error: e instanceof motor.Error ? e.message : String(e && e.stack || e), ajeno: !(e instanceof motor.Error) };
    }
    process.stdout.write(JSON.stringify(r) + '\n');
  }
});
