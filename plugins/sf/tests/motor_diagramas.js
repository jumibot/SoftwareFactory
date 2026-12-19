// Arnés de Node para el motor de los diagramas (skill diagramas, assets/motor.js): lee una lista JSON de
// {modelo, tema} (el modelo, el de generar_diagrama.modelo_json) y escribe en la salida una lista JSON con la figura
// de cada uno ({html}) o su error ({error}). Lo usan las pruebas de equivalencia (test_motor_diagramas.py).
//   node motor_diagramas.js entrada.json [salida.json]
'use strict';
const fs = require('fs');
const path = require('path');
const motor = require(path.join(__dirname, '..', 'skills', 'diagramas', 'assets', 'motor.js'));

const [entrada, salida] = process.argv.slice(2);
const casos = JSON.parse(fs.readFileSync(entrada, 'utf8'));

// La misma figura como la ve el lector (con «abriendo» en el caso): solo lo del principio y, cada combinación, al abrirla,
// de la última a la primera. «html» es la de después de abrirlas todas; de los hechos, los que viajan en el documento.
function abriendo(c, entera, hechos) {
  const vistas = { dados: JSON.parse(JSON.stringify(hechos)) }, hueco = / data-pendiente="(\w*)"><\/div>/g;
  const html = motor.figura(motor.preparar(c.modelo), c.tema || '', [], vistas), nuevo = [...html.matchAll(hueco)].map(x => x[1]);
  const trozos = vistas.pendientes.map(f => f).reverse().map(f => f()).reverse();
  let k = 0;
  return { html: html.replace(hueco, () => `>${trozos[k++]}</div>`), entera, pendientes: nuevo.length, nuevo: [...new Set(nuevo)].join(),
    conNuevo: /class="d-nodo [^"]*\bnuevo\b|class="d-fl[^"]*\bd-nuevo\b/.test(entera) };
}

const out = casos.map(c => {
  const t0 = Date.now();
  try {
    const vistas = {}, html = motor.figura(motor.preparar(c.modelo), c.tema || '', [], vistas);
    return Object.assign({ html, ms: Date.now() - t0 }, c.abriendo && vistas.hechos ? abriendo(c, html, vistas.hechos) : {});
  } catch (e) {
    return { error: e instanceof motor.Error ? e.message : String(e && e.stack || e), ms: Date.now() - t0 };
  }
});
const texto = JSON.stringify(out);
if (salida) fs.writeFileSync(salida, texto, 'utf8'); else process.stdout.write(texto);
