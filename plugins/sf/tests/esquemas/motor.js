// Arnés de pruebas del motor de esquemas (assets/esquemas.js) en Node, con un documento falso: lee una descripción
// validada (JSON de esquemas.py) por la entrada y escribe lo dibujado en cada estado de plegado pedido.
//   node motor.js < spec.json   (spec con «estados»: [[nombre, [ids]], …]; sin ellos, desplegada, plegada y cada una sola)
"use strict";
const path = require("path");
function nodo(nombre) {
  return {
    nodeName: nombre, hijos: [], attrs: {}, style: {}, textContent: "",
    setAttribute(k, v) { this.attrs[k] = String(v); }, getAttribute(k) { return this.attrs[k] === undefined ? null : this.attrs[k]; },
    appendChild(h) { this.hijos.push(h); h.padre = this; return h; },
    removeChild(h) { this.hijos.splice(this.hijos.indexOf(h), 1); },
    get lastChild() { return this.hijos[this.hijos.length - 1] || null; },
    addEventListener() {}, get firstChild() { return this.hijos[0] || null; }, focus() {}, blur() {}, querySelector() { return null; }, querySelectorAll() { return []; },
  };
}
const doc = { createElementNS: (ns, t) => nodo(t), querySelectorAll: () => [], readyState: "complete" };
const motor = require(path.resolve(__dirname, "../../skills/diagramas/assets/esquemas.js"));
motor.usarDocumento(doc);
let entrada = "";
process.stdin.on("data", (d) => { entrada += d; });
process.stdin.on("end", () => {
  const spec = JSON.parse(entrada);
  const svg = nodo("svg"), lienzo = { innerHTML: "" };
  const fig = Object.assign(nodo("figure"), {
    querySelector: (s) => (s === "script.esq-spec" ? { textContent: JSON.stringify(spec) } : s === "svg.esq-svg" ? svg : s === ".esq-lienzo" ? lienzo : null),
  });
  const F = motor.crear(fig);
  const pleg = F.plegables();
  const estados = spec.estados || [["desplegada", []], ["plegada", pleg]].concat(pleg.map((id) => ["solo " + id, [id]]));
  if (F.geometrias) {          // por niveles: las dos formas de cada estado
    const out = { plegables: pleg, inicio: Object.keys(F.plegadas), html: lienzo.innerHTML, estados: [] };
    estados.forEach(([nombre, ids]) => { F.estado(ids); out.estados.push({ nombre, ids, geos: F.geometrias(), html: lienzo.innerHTML }); });
    process.stdout.write(JSON.stringify(out));
    return;
  }
  const inicio = Object.keys(F.plegadas);
  const textos = [];
  (function recoger(n) { if (n.nodeName === "text") textos.push(n.textContent); n.hijos.forEach(recoger); })(svg);
  const out = { colocadas: F.spec.cajas.map((c) => ({ id: c.id, tipo: c.tipo, x: c.x, y: c.y, w: c.w, h: c.h, padre: c.padre || null, frontera: Array.isArray(c.frontera) ? c.frontera : null, sobre: c.sobre || null })),
    regiones: F.spec.cajas.filter((c) => c.tipo === "region").map((c) => ({ id: c.id, y: c.y, h: c.h })), plegables: pleg, inicio, estados: [] };
  estados.forEach(([nombre, ids]) => {
    F.estado(ids);
    const t = [];
    (function recoger(n) { if (n.nodeName === "text" || n.nodeName === "tspan") t.push(n.textContent); n.hijos.forEach(recoger); })(svg);
    out.estados.push({ nombre, ids, geo: F.geometria(), textos: t, viewBox: svg.getAttribute("viewBox") });
  });
  process.stdout.write(JSON.stringify(out));
});
