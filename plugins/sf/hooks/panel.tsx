import { atom, read, update } from 'claude-code'
import type { Register, RenderChildren } from 'claude-code'
import type { Actualizacion, Cerrada, Estado, FuenteVersion, Incorporacion, Paso, Peticion, Prueba, Sesion, VistaIncorporacion, VistaPanel } from '../types'
import { aColaTarea, aparcable, conRamaGuardada, abrible, abrirCatalogoDecisiones, abrirDocumentoProyecto, abrirDocumentoTarea, actualizarPlugin, aPropuestaTarea, devolvible, avisoComprobacion, avisoRefresco, esRefresco, cerrable, observable, cerrarTarea, cerrarObservada, reobservarTarea, comprobarActualizacion, convertirPropuesta, descartable, descartarTarea, pedirIncorporar, elegirPasos, refrescar, eliminable, eliminarTarea, enCursoOObservando, enCursoTarea, esperaAlPropietario, listaParaProbar, ponibleEnCurso, explicarTarea, enCursoRecientes, limpiarCerradas, porCambio, pasoQuitable, pedirRedescripcion, pedirTurbo, preguntarPaso, probable, probarTarea, publicarVersion, revertibleEnObservacion, siguientesVersiones, versionActual, quitarPaso, revertirTarea, separablePendientes, tareaPrincipal } from './cola'
import { CLAVE_PLEGADO, COLORES, FASES, FONDO_BLOQUE, PANEL, PLEGADAS_DE_INICIO, RGB } from './constantes'
import { COLOR_MARCA, COLOR_MARCA_CLARO, DESPUES, RELLENO_MARCA, LEMA, LETRA_MARCA, NOMBRE, NOMBRE_ANCHO, ORDEN_EMPEZAR, PARA_EMPEZAR, bienvenida, sangriaOrden } from './bienvenida'
import { ANCHO_LOGO, coloresLogo, logoSvg, logoTexto } from './logo'
import { modoLogo } from './tema'
import { COLOR_ACTUALIZAR, COLOR_AVISO, COLOR_ORDEN_DESTRUCTIVA, COLOR_RELEASE, FONDO_AVISO, FONDO_AVISO_ALTERNO, FONDO_ORDEN, MARCA_SUBAGENTE, MARCA_SUBAGENTE_PARADO, COLOR_TURBO, COLOR_TAREA, colorTareaDe, COLOR_LISTA, COLOR_ESPERA, FONDO_ETIQUETA, LETRA, anchoComun, centrar, huecos, TEXTO_PASO, TEXTO_TAREA, hueco, puntosDe } from './estilo'
import { atrasada, commitsDe, cuentaPasos, esperaAbierta, texto, ultimoCierre } from './lectura'
import { AVISO_PANTALLA, anotarPantalla, sinPantallaCompleta } from './pantalla'
import { ORDEN_CONTINUAR, borrarIncorporacion, terminada } from './contexto'
import { COLOR_PRUEBA, cambiarPrueba, desdeCopia, enLaFuente } from './prueba'
import type { $ } from './lectura'
import { emergente, emergenteError, emergenteRespuesta } from './emergentes'
import { actualizarPendientes, subirDevelop } from './cola'
import { sfApagada } from './latido'
import { arbolDocumentos } from './documentos'
import { diceLaPrevia, previsualizacion, recuperarAlCargar } from './proxy'
import type { PropsPulsable, TextoDatos } from './pulsable'

// Valores de estado del mod: el motor exige declararlos en el archivo que los usa; con el mismo
// plugin y clave, son el mismo valor en todos los archivos.
// Cambiar la etiqueta si cambian los campos de Estado.
const estado = atom({ plugin: 'sf', key: 'estado' } as const, null, {
  shape: 'estado-20',
})
// Propuestas añadidas en esta sesión de la SF: títulos nuevos respecto a los del inicio.
// Prompts enviados por el propietario en esta sesión.
const prompts = atom({ plugin: 'sf', key: 'prompts' } as const, 0)
// Inicio de la sesión (ms) y último minuto contado: la duración de la cabecera. Viven en $.state: sobreviven a
// /reload-plugins y acaban con la sesión.
const inicioSesion = atom({ plugin: 'sf', key: 'inicioSesion' } as const, 0)
const minuto = atom({ plugin: 'sf', key: 'minuto' } as const, 0)
// La hora de la última comprobación del latido en la red (la del latido, /sf o RELEASE; al empezar, la del arranque): la escriben register.tsx y cola.ts, y la lee
// el panel para decir, al pulsar la etiqueta de la versión, cuánto falta para la próxima (tarea 238).
const comprobadaEn = atom({ plugin: 'sf', key: 'comprobadaEn' } as const, null as number | null)
// disponible: el catálogo local está registrado en este proyecto; pedido: los ajustes piden la copia de trabajo.
const prueba = atom({ plugin: 'sf', key: 'prueba' } as const, { disponible: false, pedido: false } as Prueba)
const sesion = atom({ plugin: 'sf', key: 'sesion' } as const, { limpiadas: {} } as Sesion)
// El propietario cerró el panel a mano: vuelve la caja sobre el prompt hasta que lo reabra con /sf.
const panelCerrado = atom({ plugin: 'sf', key: 'panelCerrado' } as const, false)
// El panel se abre solo una vez por carga del módulo; después manda lo que haga el propietario.
// Secciones del panel plegadas (true) o abiertas (false) por el propietario; las que no ha tocado siguen
// PLEGADAS_DE_INICIO. Se recuerdan entre sesiones en $.store.
const plegado = atom({ plugin: 'sf', key: 'plegado' } as const, {} as Record<string, boolean>)
// Filas que el cuerpo del panel ha subido con el scroll, con la última medida del motor: la cabecera queda fija encima.
const VISTA_ARRIBA: VistaPanel = { filas: 0, contenido: null, lista: '', estructura: '' }
const vistaPanel = atom({ plugin: 'sf', key: 'vistaPanel' } as const, VISTA_ARRIBA)
// La lista de tareas y la estructura del cuerpo del último dibujo, para el scroll, que no las ve (tarea 406); y lo último
// que el panel pidió medir, para no pedirlo dos veces.
let listaDibujada = ''
let estructuraDibujada = ''
let medidaPedida = ''
// Si el panel se dibujó por última vez en una superficie gráfica (la app de escritorio, VS Code, el móvil): allí el scroll
// es de la app, que mueve su ventana sola, con la cabecera (tarea 429). El evento de scroll no dice la superficie.
let scrollDeLaApp = false
// Lo pulsable de la app de escritorio dibujado como Client (pulsable.tsx, tarea 432): por la clave de cada uno, lo que
// hace su clic, del último dibujo. El módulo de superficie solo avisa (ui.message); el panel responde con esto.
const pulsables = new Map<string, () => void>()

// Un Text del panel como datos, para dárselo a un Client, cuyas props tienen que serlo: el mismo árbol, con los estilos
// que tienen valor y sus hijos; lo que no es texto (null, false) no queda.
export const textoDatos = (n: unknown): TextoDatos[] => {
  if (n === null || n === undefined || n === false || n === true || n === '') return []
  if (typeof n === 'string' || typeof n === 'number') return [String(n)]
  if (Array.isArray(n)) return n.flatMap(textoDatos)
  const nodo = n as { props?: Record<string, unknown> | null; children?: unknown }
  const estilo: Record<string, string | number | boolean> = {}
  for (const [k, v] of Object.entries(nodo.props ?? {}))
    if (k !== 'children' && (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean')) estilo[k] = v
  return [{ estilo, hijos: textoDatos(nodo.children ?? nodo.props?.children) }]
}
const unTexto = (n: unknown): TextoDatos => {
  const t = textoDatos(n)
  return t.length === 1 ? t[0] : { estilo: {}, hijos: t }
}

// Un clic en cualquier otro botón del panel deja Eliminar o Descartar pendiente como estaba, sin eliminar ni descartar
// (decisión del propietario, 2026-10-29). Lo usan los botones (ui.press) y lo pulsable de la app (ui.message).
const SIN_ANULAR = ['eliminar-tarea:', 'descartar-tarea:', 'revertir-tarea:', 'quitar-paso:', 'release', 'actualizar', 'refrescar']
const anularConfirmacion = async ($: $, elemento: string) => {
  if (SIN_ANULAR.some(x => elemento.startsWith(x))) return
  turnoConfirmar++
  await update($, porConfirmar, v => (v === null ? v : null)).catch(() => undefined)
}

// La lista de tareas tal como el panel la enseña: cada una con su estado. Si cambia, el cuerpo vuelve arriba (tarea 406).
export const firmaLista = (cola: readonly Peticion[]) => cola.map(p => `${String(p.id)}:${p.estado}${p.observando ? '*' : ''}`).join(',')

// La forma del cuerpo sin sus textos: cada elemento por su tipo y sus hijos. Cambia al añadir o quitar filas (una
// sección plegada, un paso), no al cambiar una duración (tarea 406).
export function firmaEstructura(n: unknown): string {
  if (Array.isArray(n)) return n.map(firmaEstructura).join('')
  if (typeof n !== 'object' || n === null) return ''
  const x = n as { type?: unknown; props?: { children?: unknown }; children?: unknown }
  const tipo = typeof x.type === 'string' ? x.type.slice(0, 1) : '?'
  return `${tipo}(${firmaEstructura(x.children ?? x.props?.children)})`
}

// Lo que se ve del cuerpo (tarea 406): las filas subidas, que valen solo con la misma lista y nunca pasan del final del
// árbol medido, y las que quedan fuera de la vista abajo, que se saben solo con una medida de la misma estructura.
// `ventana`, las filas que el motor da al panel (sin ella, nada abajo).
export function vistaCuerpo(v: VistaPanel, lista: string, estructura: string, ventana: number | null) {
  if (v.lista !== lista) return { filas: 0, abajo: 0, medida: false }
  const contenido = ventana === null ? null : v.contenido
  const filas = Math.max(0, contenido === null ? v.filas : Math.min(v.filas, contenido - ventana!))
  const medida = contenido !== null && v.estructura === estructura
  return { filas, abajo: medida ? Math.max(0, contenido - ventana! - filas) : 0, medida }
}
// Si el panel pide al motor llevar su ventana arriba (tarea 406): sin medida de este cuerpo o con la ventana movida (que
// lleva la cabecera consigo), y con la ventana conocida. En una superficie gráfica, nunca: la ventana es de la app, que la
// mueve con la rueda, y llevarla arriba en cada dibujo devolvía el panel arriba al bajar por él (tarea 429).
export const pedirArriba = (grafica: boolean, medida: boolean, movida: number, ventana: number | null) =>
  !grafica && (!medida || movida > 0) && ventana !== null
// La parte de la lista de la incorporación que se ve, movida a mano (tarea 333); null, la que sigue al paso actual.
const vistaIncorporacion = atom({ plugin: 'sf', key: 'vistaIncorporacion' } as const, null as VistaIncorporacion | null)
// En una superficie gráfica, los apartados del panel (cabecera, bienvenida, incorporación, tareas) y las secciones de
// las tareas, bien separados; los bloques con fondo, con un contorno tenue (tarea 356). En el terminal, como estaban.
export const HUECO_APARTADOS = 'lg'
export const HUECO_SECCIONES = 'md'
export const CONTORNO_BLOQUE = { borderStyle: 'round', borderDimColor: true } as const
// La respuesta de un paso de la incorporación en una superficie gráfica: gris claro, legible sobre FONDO_BLOQUE (tarea 356).
export const TEXTO_RESPUESTA = '#d4d4d4'
// Los pasos de la incorporación que se ven a la vez cuando no caben todos y no se sabe el alto del panel: los demás,
// con ▲ y ▼. Si se sabe, se pliegan solo los que no caben (tarea 333, a petición del propietario).
export const PASOS_VISIBLES = 6

// Cuántos pasos de la incorporación se ven a la vez: todos, si caben en `filas` (sin alto conocido, también todos: la
// superficie se desplaza sola); si no, los más que quepan con el actual a la vista y las flechas que hagan falta, al
// menos uno. `alto` da las filas de cada paso: la suya y las de su respuesta.
export function pasosQueCaben(inc: Incorporacion, vista: VistaIncorporacion | null, filas: number | null, alto: (p: Paso) => number): number {
  const n = inc.pasos.length
  if (filas === null) return n
  const suma = (a: number, b: number) => inc.pasos.slice(a, b).reduce((t, p) => t + alto(p), 0)
  if (suma(0, n) <= filas) return n
  for (let k = n - 1; k > 1; k--) {
    const desde = desdeIncorporacion(inc, vista, k)
    const flechas = (desde > 0 ? 1 : 0) + (desde + k < n ? 1 : 0)
    if (suma(desde, desde + k) + flechas <= filas) return k
  }
  return 1
}

// Desde qué paso (desde 0) se ve la lista de la incorporación: la movida a mano mientras el actual no cambie; si no, la
// que deja el actual en la segunda fila (con el anterior encima, para ver su respuesta), sin pasar del final.
export function desdeIncorporacion(inc: Incorporacion, vista: VistaIncorporacion | null, visibles = PASOS_VISIBLES): number {
  const n = inc.pasos.length
  const tope = Math.max(0, n - visibles)
  if (vista && vista.actual === inc.actual) return Math.min(Math.max(0, vista.desde), tope)
  const i = inc.actual > 0 ? inc.actual - 1 : n - 1
  return Math.min(Math.max(0, i - 1), tope)
}
// Turnos de la cabecera con avisos: par, la cabecera normal (también al abrir); impar, los avisos. Lo sube el reloj
// mientras el panel tiene avisos: la cabecera dura TURNO_CABECERA ms y los avisos, TURNO_AVISOS (decisión 164; los
// avisos, 10 s y no 5, tras probarlo el propietario, 2026-11-01).
const turnoAvisos = atom({ plugin: 'sf', key: 'turnoAvisos' } as const, 0)
const TURNO_CABECERA = 5000
const TURNO_AVISOS = 10_000
// Alto fijo de la cabecera: sus dos filas y la de relleno de abajo; con rama, una más, la tercera, para ella sola
// (petición del propietario, 2026-11-01, tarea 260). Los avisos ocupan dos, sin cambiarlo.
const ALTO_CABECERA = 3
// Filas del bloque blanco de los avisos, dentro de la cabecera (petición del propietario, 2026-11-01).
const ALTO_AVISOS = 2
// Si el último dibujo del panel tenía avisos: solo entonces el reloj cambia de turno y lo redibuja.
let conAvisos = false

// La cadena de temporizadores en marcha: un clic en los avisos empieza otra y la anterior se para.
let cadenaTurno = 0

// El turno entre avisos y cabecera, con el reloj del mod, como el latido: si el reloj no avanza (uno simulado), se
// para, para no repetirse sin fin. Se lanza al empezar la sesión.
export function turnarAvisos($: $, antes: number, cadena = cadenaTurno): void {
  void read($, turnoAvisos)
    .then(n => {
      $.clock.after(conAvisos && n % 2 === 1 ? TURNO_AVISOS : TURNO_CABECERA, () => {
        void (async () => {
          const t = await $.clock.now()
          if (t <= antes || cadena !== cadenaTurno) return
          if (conAvisos) await update($, turnoAvisos, k => k + 1)
          turnarAvisos($, t, cadena)
        })().catch(() => undefined)
      })
    })
    .catch(() => undefined)
}

// Un clic en los avisos los quita hasta su siguiente turno: vuelve la cabecera, con sus 5 s enteros (petición del
// propietario, 2026-11-01).
async function quitarAvisos($: $): Promise<void> {
  cadenaTurno++
  await update($, turnoAvisos, k => (k % 2 === 1 ? k + 1 : k))
  turnarAvisos($, await $.clock.now())
}

// El botón que espera el segundo clic: Eliminar, Descartar o la «×» que quita un paso, «eliminar:7»,
// «descartar:8» o «paso:7:2»; null, ninguno (decisión del propietario, 2026-10-29).
const porConfirmar = atom({ plugin: 'sf', key: 'porConfirmar' } as const, null as string | null)
// Cada primer clic lleva su turno: el temporizador que devuelve el botón a E o D solo actúa si sigue siendo el último.
let turnoConfirmar = 0
// RELEASE: la versión de la que se parte, leída en el primer clic (decisión del propietario, 2026-10-29). Su botón
// espera en porConfirmar: «release», con las versiones a elegir; «release:X.Y.Z», con la elegida por confirmar.
const fuenteRelease = atom({ plugin: 'sf', key: 'fuenteRelease' } as const, null as FuenteVersion | null)
// ACTUALIZAR: la versión publicada nueva y los scopes por actualizar, o null. La comprueba cola.ts, nunca al pintar.
// Su botón espera en porConfirmar como «actualizar»; sin scopes es REFRESCAR (decisión 177) y espera como «refrescar».
const actualizacion = atom({ plugin: 'sf', key: 'actualizacion' } as const, null as Actualizacion | null)
const ESPERA_CONFIRMAR = 5000
// La etiqueta de develop con commits sin subir (tarea 355): espera en porConfirmar como «subir-develop»; mientras sube,
// otro clic no hace nada. Su cifra y su contorno, en verde.
const MARCA_SUBIR = 'subir-develop'
let subiendoDevelop = false
const COLOR_SUBIR = '#4ade80'
// En una superficie gráfica, el botón nativo pinta solo su `label`, con la letra clara de la app, y no el color de sus
// hijos: el botón va lleno de su color, como la etiqueta de la versión (tarea 367). Cada color de letra del terminal
// tiene aquí su relleno, del mismo tono y lo bastante oscuro para que la letra clara se lea (contraste de 4,5:1 o más
// con el blanco). Los discretos (sin color, la letra
// atenuada de Separar pasos y Paso +, el amarillo pálido de Abandonar), con un fondo apagado; uno sin relleno propio, con
// su color tal cual.
const GRIS_APAGADO = '#52525b'
const RELLENO_BOTON: Record<string, string> = {
  error: '#dc2626',
  success: '#15803d',
  [COLOR_ORDEN_DESTRUCTIVA]: '#dc2626',
  [COLOR_ACTUALIZAR]: '#dc2626',
  [COLOR_SUBIR]: '#15803d',
  [COLOR_TURBO]: '#0e7490',
  [COLOR_RELEASE]: '#9333ea',
  [COLOR_PRUEBA]: '#c2410c',
  [TEXTO_TAREA]: GRIS_APAGADO,
  [COLOR_MARCA_CLARO]: '#5c4813',
}
const rellenoBoton = (color?: string) => (color === undefined ? GRIS_APAGADO : (RELLENO_BOTON[color] ?? color))
// Los párrafos de una descripción, separados por una línea en blanco: cada uno se pinta aparte.
const parrafos = (d: string) => d.split(/\r?\n\s*\n/).map(x => x.trim()).filter(x => x !== '')
// Las órdenes con confirmación: el texto de su etiqueta, su color y el prefijo de la clave de su botón. Al confirmar,
// la etiqueta dice «¿Cerrar? sí», en su mismo color; la de Revertir se parte en dos, una por destino (decisiones 134 y
// 168). Las que destruyen, en rojo; Cerrar, en verde, como las demás órdenes de la tarea.
const ACCIONES = {
  eliminar: { nombre: 'Eliminar', color: COLOR_ORDEN_DESTRUCTIVA, clave: 'eliminar-tarea' },
  descartar: { nombre: 'Descartar', color: COLOR_ORDEN_DESTRUCTIVA, clave: 'descartar-tarea' },
  cerrar: { nombre: 'Cerrar', color: 'success', clave: 'cerrar-tarea' },
  // A observación, en la en curso que se cierra: cierra y la deja en observación; Cerrar en observación la saca: va
  // bien (241, 204).
  aObservacion: { nombre: 'A observación', color: 'success', clave: 'a-observacion-tarea' },
  cerrarObservada: { nombre: 'Cerrar', color: 'success', clave: 'cerrar-observada-tarea' },
  revertir: { nombre: 'Revertir', color: COLOR_ORDEN_DESTRUCTIVA, clave: 'revertir-tarea' },
  propuesta: { nombre: 'A propuesta', color: 'success', clave: 'propuesta-tarea' },
  // A observación, en las cerradas: la cerrada por error vuelve a observación con su commit de develop (296).
  reobservar: { nombre: 'A observación', color: 'success', clave: 'reobservar-tarea' },
} as const
const DESTINOS_REVERTIR = ['eliminar', 'pendiente'] as const
const TEXTO_DESTINO = { eliminar: 'eliminar', pendiente: 'a Pendientes' } as const
type Accion = keyof typeof ACCIONES

export let panelIntentado = false
// En pantalla completa, el panel se abre solo, salvo en un proyecto sin SF que aún no ha empezado a incorporarse: ahí,
// como fuera de ella, la bienvenida es la caja flotante sobre el prompt, y el panel se abre solo al empezar la
// incorporación (cuando hay progreso que enseñar) o con /sf (tarea 440).
export const abrirPanelSolo = (est: Pick<Estado, 'tipo' | 'incorporacion'>): boolean => est.tipo !== 'sin-sf' || !!est.incorporacion
export function recortar(t: string, n: number): string {
  return t.length > n ? `${t.slice(0, n - 1)}…` : t
}

// Un aviso, en las dos filas del bloque blanco de la cabecera, de w columnas cada una: partido por palabras; lo que
// no cabe, recortado con «…».
export function lineasAviso(aviso: string, w: number): string[] {
  const lineas: string[] = []
  for (const palabra of `⚠ ${aviso}`.split(' ')) {
    const ultima = lineas.at(-1)
    if (ultima !== undefined && (ultima + ' ' + palabra).length <= w) lineas[lineas.length - 1] = `${ultima} ${palabra}`
    else lineas.push(palabra)
  }
  if (lineas.length <= 2) return lineas.map(l => recortar(l, w))
  return [recortar(lineas[0]!, w), recortar(lineas.slice(1).join(' '), w)]
}

export function lineaEstado(e: Estado): string {
  if (e.tipo === 'sin-sf') return 'Sin SF'
  const partes = [`SF${e.versionSf ? ' ' + e.versionSf : ''}${atrasada(e) ? ` → ${e.versionPlugin}` : ''}`, e.proyecto]
  // Sin metodología no hay fase: solo tareas, repositorio y decisiones (informe «Configuración inicial»).
  if (e.error) partes.push('⚠ revisar .sf/')
  else if (e.metodologia !== false) partes.push(e.fase !== null ? `${e.fase + 1}/${FASES.length} ${FASES[e.fase]?.nombre ?? ''}` : 'fase sin declarar')
  if (e.devslice) partes.push(`devslice ${e.devslice}`)
  if (e.aviso) partes.push('⚠ mover a .sf/')
  return partes.join(' · ')
}

export function registrarPanel(on: Parameters<Register>[0]): void {
  // Centro de control: en pantalla completa, el panel lateral (se abre solo, salvo sin SF antes de incorporar: tarea
  // 440); si no hay panel (pantalla normal, terminal estrecho, panel cerrado a mano o sin SF y sin incorporación en
  // marcha), una caja pequeña sobre el prompt con el estado y la cola, o la bienvenida.
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    anotarPantalla(e)
    recuperarAlCargar($)
    const est = await read($, estado)
    // Con la SF apagada en la sesión, ni caja ni panel (decisión 296).
    if (e.props.hasSurvey || est === null || (await sfApagada($).catch(() => false))) return next(e)
    // La caja no sale mientras el panel se ve: colocado y al frente. Sale con el panel cerrado, detrás de otra
    // pestaña o sin colocar (decisión 164, corregida tras probarla: verse siempre la repetía junto al panel).
    if (e.viewport?.isFullscreen === true) {
      const cerrado = await read($, panelCerrado)
      const panel = (await $.ui.panes()).find(p => p.id === PANEL)
      if (panel?.isPlaced && panel.isShown) return next(e)
      if (!panel && !panelIntentado && !cerrado && abrirPanelSolo(est)) {
        panelIntentado = true
        const r = await $.ui.open({ id: PANEL, title: 'Software Factory' })
        if (r.isPlaced) return next(e)
        $.ui.log(`panel sin colocar: ${r.reason}`, { to: 'debug' })
      }
    }
    const { Box, Text, Button } = $.ui.resolve(e)
    const cola = est.peticiones
    const porRevisar = est.realimentacion?.porRevisar.length ?? 0
    const cuenta = (x: Peticion['estado']) => cola.filter(p => p.estado === x).length
    const curso = cola.filter(enCursoOObservando)

    const cuentas: string[] = []
    if (cuenta('en-cola')) cuentas.push(`en cola ${cuenta('en-cola')}`)
    if (cuenta('en-observacion')) cuentas.push(`observación ${cuenta('en-observacion')}`)
    if (porRevisar) cuentas.push(`propuestas ${porRevisar}`)
    // Sin pantalla completa, los clics no llegan: se dice en texto (tarea 264).
    const sinSf = est.tipo === 'sin-sf'
    // Sin SF no hay botones: sin el aviso de la pantalla completa; en su lugar, qué escribir para empezar (tarea 289).
    const avisos = [sinPantallaCompleta(e) && !sinSf ? AVISO_PANTALLA : null, est.error || est.aviso || est.avisosConfiguracion?.length ? 'revisar .sf/' : null, est.errorPeticiones ? 'revisar .sf/peticiones.json' : null]
      .filter((x): x is string => x !== null)

    // Sin SF, un mini splash a la izquierda (tarea 323): el logo «/SF» de la bienvenida (tarea 339), la barra en blanco
    // roto y las letras en el amarillo de la SF; en una superficie gráfica, en SVG pequeño (los bloques se descuadran en su
    // fuente); en el terminal, en texto, a su lado el contenido, sin hacer la caja más alta.
    const tabla = $.ui.resolve(e)
    const Svg = e.surface !== 'terminal' && 'Svg' in tabla ? tabla.Svg : null
    // Con un tema claro, los colores del logo claro (tarea 395).
    const colorLogo = coloresLogo(await modoLogo($))
    const miniLogo = !sinSf ? null : Svg ? (
      <Box flexShrink={0} marginRight={2}>
        <Svg source={logoSvg(5)} alt="/SF" />
      </Box>
    ) : (
      <Box flexDirection="column" flexShrink={0} marginRight={2}>
        {logoTexto(ANCHO_LOGO).map((fila, i) => (
          <Box key={`mini-logo:${String(i)}`} flexDirection="row">
            <Text color={colorLogo.barra}>{fila.barra}</Text>
            <Text color={colorLogo.letras}>{fila.letras}</Text>
          </Box>
        ))}
      </Box>
    )
    return (
      <Box flexDirection="row" alignSelf="flex-end" borderStyle="round" borderDimColor paddingX={1}>
      {miniLogo}
      <Box flexDirection="column" flexShrink={1}>
        <Text weight="bold">{lineaEstado(est)}</Text>
        {curso.map(p => (
          <Text>▶ {recortar(p.texto, 56)}</Text>
        ))}
        {cuentas.length > 0 && <Text dimColor>{cuentas.join(' · ')}</Text>}
        {/* Los avisos, como en el panel: fondo blanco y letra oscura (decisión 164). */}
        {avisos.length > 0 && (
          <Box flexDirection="column" backgroundColor={FONDO_AVISO}>
            {avisos.map(t => (
              <Text color={COLOR_AVISO}>⚠ {t}</Text>
            ))}
          </Box>
        )}
        {sinSf && (
          <Box flexDirection="column">
            {/* Qué es la SF y qué pasa al incorporar, como en la bienvenida del panel (tarea 323). */}
            <Text>{LEMA}</Text>
            <Text>{PARA_EMPEZAR}</Text>
            {/* Un botón, como en el panel: la pasa a Claude (decisión 248). */}
            {/* En una superficie gráfica, la pastilla es la caja, en el ámbar oscuro de la marca: el botón nativo no pinta el fondo de su texto (tarea 337). */}
            <Box flexDirection="row" alignSelf={e.surface !== 'terminal' ? 'flex-start' : undefined} backgroundColor={e.surface !== 'terminal' ? RELLENO_MARCA : undefined} paddingX={e.surface !== 'terminal' ? 1 : undefined}>
              <Button key="incorporar-caja" label={ORDEN_EMPEZAR} plain onPress={() => pedirIncorporar($, ORDEN_EMPEZAR)}>
                <Text backgroundColor={COLOR_MARCA} color={LETRA_MARCA} weight="bold">
                  {` ${ORDEN_EMPEZAR} `}
                </Text>
              </Button>
            </Box>
            <Text dimColor>{DESPUES}</Text>
          </Box>
        )}
        <Text dimColor>/sf abre el panel</Text>
      </Box>
      </Box>
    )
  })

  // Un clic en cualquier otro botón del panel deja Eliminar o Descartar pendiente como estaba (anularConfirmacion).
  on('ui.press', async ($, e, next) => {
    if (e.plugin === 'sf') await anularConfirmacion($, e.element)
    return next(e)
  })
  // El clic en algo pulsable de la app dibujado como Client (pulsable.tsx, tarea 432): lo mismo que el botón del
  // terminal con su misma clave. Lo que el módulo manda es solo el aviso; qué hacer sale de la clave.
  on('ui.message', async ($, e, next) => {
    const pulsar = pulsables.get(e.element)
    if (pulsar === undefined) return next(e)
    await anularConfirmacion($, e.element)
    pulsar()
    return {}
  })

  // Cerrado a mano: se recuerda para no volver a abrirlo solo y para enseñar la caja en su lugar.
  // La caja se vuelve a pintar al cerrarse el panel: la banda no se entera sola de que $.ui.panes() ha cambiado.
  on('ui.close', async ($, e, next) => {
    if (e.id !== PANEL) return next(e)
    $.ui.log(`panel cerrado: ${e.origin.kind}`, { to: 'debug' })
    if (e.origin.kind === 'person') await update($, panelCerrado, () => true).catch(() => undefined)
    // Al volver a abrirse, arriba del todo (tarea 406).
    await update($, vistaPanel, () => VISTA_ARRIBA).catch(() => undefined)
    medidaPedida = ''
    const r = await next(e)
    $.ui.invalidate('ui.render')
    return r
  })

  // Cabecera fija: el panel no deja mover su ventana; sube el cuerpo bajo la cabecera, como pide el motor
  // para un árbol que se desplaza solo bajo una cabecera. El tope sale del alto del árbol, que el cuerpo
  // no cambia al subir (decisión del propietario, 2026-10-29). Cada movimiento deja también la medida del árbol, con
  // la lista y la estructura del cuerpo de entonces; con otra lista, el cuerpo parte de arriba (tarea 406).
  // El del propio panel (al dibujarse, para medir) no sube el cuerpo: solo deja la medida y la ventana arriba.
  // En una superficie gráfica, el scroll es de la app: pasa tal cual. Quedarse la rueda y subir el cuerpo dejaba el
  // final fuera de alcance y la ventana de la app volvía arriba sola al bajar por el panel (tarea 429).
  on('ui.scroll', { component: 'Pane', requestId: PANEL }, async ($, e, next) => {
    if (scrollDeLaApp) return next(e)
    const v = await read($, vistaPanel)
    const k = v.lista === listaDibujada ? v.filas : 0
    const medir = e.origin.kind === 'plugin'
    const filas = Math.min(Math.max(0, k + (medir ? 0 : e.by)), Math.max(0, e.contentRows - e.bodyRows))
    const nueva: VistaPanel = { filas, contenido: e.contentRows, lista: listaDibujada, estructura: estructuraDibujada }
    if (JSON.stringify(nueva) !== JSON.stringify(v)) await update($, vistaPanel, () => nueva)
    return medir ? next({ ...e, offset: 0 }) : {}
  })

  on('ui.render', { component: 'Pane', requestId: PANEL }, async ($, e) => {
    recuperarAlCargar($)
    anotarPantalla(e)
    const { Box, Text, Button, Markdown } = $.ui.resolve(e)
    const est = await read($, estado)

    if (est === null) return <Text dimColor>Leyendo el estado…</Text>
    // El dorado de la tarea en curso, en el tono del tema de Claude Code (tarea 383).
    const colorEnCurso = colorTareaDe(await modoLogo($))
    // Con la SF apagada en la sesión no hay panel (decisión 296): si queda uno abierto, se cierra.
    if (await sfApagada($).catch(() => false)) {
      void $.ui.close({ id: PANEL }).catch(() => undefined)
      return <Text dimColor>SF apagada en esta sesión.</Text>
    }

    const plegadas = await read($, plegado)
    const desde = await read($, inicioSesion)
    const enCola = new Map(est.peticiones.map(p => [p.id, p] as const))
    const fuera = new Map(est.salidas.map(t => [t.id, t] as const))
    // Cerrada: ya fuera de la cola y sin haber salido descartada ni revertida (estas dos, solo las salidas anteriores
    // a la decisión 134: ahora una revertida sale eliminada o vuelve a Pendientes). Su número va en verde.
    const cerrada = (id: number) => {
      if (enCola.has(id)) return false
      const e = fuera.get(id)?.estado
      return e !== 'descartada' && e !== 'revertida'
    }
    // El número, en verde si es de una tarea cerrada y, si no, con el color normal; el de la tarea en curso, en dorado. El
    // rojo, solo en las reabiertas, como fondo del número, en todos los apartados.
    const reabierta = (id: number) => enCola.get(id)?.reabierta === true
    const fondoNumero = (id: number) => (reabierta(id) ? 'error' : undefined)
    const colorNumero = (id: number, enCurso = false) =>
      enCurso ? colorEnCurso : reabierta(id) ? TEXTO_TAREA : cerrada(id) ? 'success' : TEXTO_TAREA
    // Las peticiones (pet:<sección>:<id>), los commits (hecho:<hash>) y las propuestas (prop:<título>) empiezan plegados.
    const abierta = (clave: string) =>
      !(
        plegadas[clave] ??
        (PLEGADAS_DE_INICIO.includes(clave) || /^(pet|hecho|prop|pasos|desc|prueba|arriba|doctema):/.test(clave))
      )
    // `ahora`: si se ve abierta, cuando no lo dice solo su clave; `fijar`: otras claves que se guardan con su estado de
    // ahora, si el propietario aún no las ha tocado (la Descripción abierta por defecto, decisión del propietario,
    // 2026-11-01).
    const alternar = (clave: string, ahora = abierta(clave), fijar: Record<string, boolean> = {}) => () => {
      const plegar = ahora
      void update($, plegado, v => ({ ...fijar, ...v, [clave]: plegar }))
        .then(() => read($, plegado))
        .then(v => $.store.set(CLAVE_PLEGADO, v))
        .catch(() => undefined)
    }

    // Sección plegable: la cabecera es un botón (clic, o Tab y Enter con el panel enfocado) con su cuenta.
    // La cuenta, atenuada; una sección puede dar la suya ya dibujada (Cerradas, con el número en verde).
    // La cabecera, el nombre en mayúsculas y el icono de desplegar a su derecha, antes de la cuenta: «PENDIENTES ▸ 17»;
    // el cuerpo, sin sangría: el número de una tarea de sección, en la misma columna que el de las de arriba
    // (decisiones del propietario, 2026-10-31).
    // En una superficie gráfica, una cuenta ya dibujada (con su color) va fuera del botón, que no pinta colores (tarea 337).
    const seccion = (clave: string, titulo: string, cuenta: RenderChildren, cuerpo: RenderChildren) => (
      <Box flexDirection="column">
        {grafica && cuenta !== null && cuenta !== undefined && typeof cuenta !== 'string' ? (
          <Box flexDirection="row">
            <Button key={`sec:${clave}`} plain onPress={alternar(clave)}>
              <Text weight="bold">{titulo.toUpperCase()}</Text>
              {abierta(clave) ? ' ▾' : ' ▸'}
            </Button>
            <Text> {cuenta}</Text>
          </Box>
        ) : (
        <Button key={`sec:${clave}`} plain onPress={alternar(clave)}>
          <Text weight="bold">{titulo.toUpperCase()}</Text>
          {abierta(clave) ? ' ▾' : ' ▸'}
          {cuenta === null || cuenta === undefined ? '' : typeof cuenta === 'string' ? <Text dimColor> {cuenta}</Text> : <Text> {cuenta}</Text>}
        </Button>
        )}
        {abierta(clave) && (
          <Box flexDirection="column">
            {cuerpo}
          </Box>
        )}
      </Box>
    )

    // Niveles: cabecera de sección y una línea por elemento, sin sangría; su detalle, con la suya.
    // Las líneas de nivel 1 no se parten: se recortan al ancho del panel y el texto entero va en el detalle. Los
    // títulos de las tareas, no: van enteros, partidos con sangría colgante (filaTitulo).
    // Una columna de margen a la derecha: lo último de cada línea no toca el borde (decisión del propietario, 2026-10-30).
    const ancho = e.props.bodyColumns - 1
    // En una superficie gráfica (la app de escritorio, VS Code, el móvil), los anchos se cuentan en celdas de su fuente
    // de código, pero el texto va en fuente proporcional y cada Button es un botón nativo, con su relleno: un ancho
    // fijo en columnas recorta («3…», «ACTUALI…») y un título largo se sale del panel (tarea 323). Allí, las cajas
    // toman el ancho de su contenido, las filas de la cabecera se parten entre etiquetas y los títulos plegados se
    // cortan con puntos suspensivos. El terminal sigue como estaba.
    const grafica = e.surface !== 'terminal'
    scrollDeLaApp = grafica
    // La separación entre dos botones de una fila (la cabecera y las órdenes de una tarea): en el terminal, una columna;
    // en una superficie gráfica, el paso más pequeño de la suya, no una celda entera (tarea 397).
    const separa: 1 | 'xs' = grafica ? 'xs' : 1
    const enLinea = (t: string, ocupado: number) => recortar(t, Math.max(12, ancho - ocupado))
    // En una superficie gráfica, cada Button es un botón nativo que pinta solo su `label`: ni el color ni el fondo de sus
    // hijos (tarea 337). Allí, el botón va en una caja con contorno redondeado, en el color que en el terminal lleva su
    // letra (atenuado, sin color), y con el fondo que allí lleva su texto; lo que tiene que verse en color (el número y
    // el título de una tarea) va fuera del botón. En el terminal, el botón tal cual.
    // Desde la tarea 367, la caja va llena, como la etiqueta de la versión: su fondo (y su contorno, del mismo color,
    // que la redondea) es `fondo` o, sin él, el relleno del color de su letra (rellenoBoton), un tono más oscuro que
    // ese color, legible con la letra clara del botón nativo; sin color, un gris apagado.
    // Desde la tarea 397, sin relleno a los lados: el botón nativo ya trae el suyo, que es lo que se pulsa, y la columna
    // de más a cada lado hacía que, con el panel estrecho, la cabecera y las órdenes de una tarea pasaran a dos filas.
    // Y sin contorno ni relleno arriba y abajo: en la app, el contorno redondeado se dibuja a la medida de la superficie,
    // no de la celda, y sumaba su alto y sus esquinas al del botón nativo (dos líneas y media por botón); la caja queda
    // del alto del botón, con su color de fondo. El alto del botón nativo no se puede cambiar desde el mod. Arriba y
    // abajo, el paso más pequeño de la superficie, para que el fondo asome un poco (propietario, 1.9.7: «un pelín más
    // altos»).
    const enCaja = (boton: RenderChildren, color?: string, fondo?: string) => {
      if (!grafica) return boton
      return (
        <Box flexShrink={0} backgroundColor={fondo ?? rellenoBoton(color)} paddingX={0} paddingY="xs">
          {boton}
        </Box>
      )
    }
    // El texto de un botón: en el terminal, centrado en su ancho de columnas; en una superficie gráfica, tal cual, sin
    // los espacios que lo rellenan, que allí solo ensanchan el botón nativo (tarea 397).
    const rotulo = (t: string, w: number) => (grafica ? t : centrar(t, w))
    // En la app de escritorio, lo que el botón nativo no sabe pintar (la línea entera de una tarea, las órdenes de la
    // tarea y la marca del subagente) va como Client (pulsable.tsx): la app lo dibuja con su color y su fondo, y su clic
    // llega por ui.message con la clave del Client, la misma que la del botón del terminal (tarea 432). VS Code y el
    // móvil no tienen Client: allí, los botones nativos de siempre.
    const tabla = $.ui.resolve(e)
    const Client = e.surface === 'desktop' && 'Client' in tabla ? tabla.Client : null
    const pulsable = (key: string, props: PropsPulsable, pulsar: () => void, crece = false) => {
      if (Client === null) return null
      pulsables.set(key, pulsar)
      return <Client key={key} module="./pulsable.tsx" props={props} width={crece ? '100%' : undefined} flexGrow={crece ? 1 : undefined} />
    }
    // Un marcador pulsable en línea, para una superficie gráfica: un enlace de una Markdown cuyo clic responde el panel
    // (onLinkPress), sin el botón nativo, que agrandaba la fila (tarea 397). La dirección no se abre: solo identifica el
    // enlace, y .invalid no existe.
    const enlace = (key: string, glifo: string, pulsar: () => void) => {
      const href = `https://sf.invalid/${encodeURIComponent(key)}`
      return (
        <Box flexShrink={0} marginLeft="xs">
          <Markdown key={key} text={`[${glifo}](${href})`} pressableLinks={[href]} onLinkPress={() => pulsar()} />
        </Box>
      )
    }
    // Fuera del botón, en una superficie gráfica, nada de fondo: las cajas de las etiquetas de la cabecera llevan en el
    // terminal el gris de su texto, que en la app asomaba como un cuadrado de esquinas rectas tras el botón (tarea 367).
    const fondoFuera = (c?: string) => (grafica ? undefined : c)

    // El paso en curso, sin dorado, también arriba: el dorado es solo para la tarea (decisión del propietario,
    // 2026-10-28).
    // El primer clic de un botón con confirmación: lo deja esperando el segundo; a los 5 s vuelve a ser el símbolo.
    const aConfirmar = await read($, porConfirmar)
    const pedirConfirmar = (marca: string) => {
      const turno = ++turnoConfirmar
      void update($, porConfirmar, () => marca).catch(() => undefined)
      $.clock.after(ESPERA_CONFIRMAR, () => {
        if (turno === turnoConfirmar) void update($, porConfirmar, v => (v === marca ? null : v)).catch(() => undefined)
      })
    }

    // Un paso pendiente lleva al final la «×» que lo quita de la tarea: roja y con dos clics, «¿Quitar? sí»
    // (decisiones del propietario, 2026-10-29, y 168; antes, una E). Los de cierre, «Activar rama para poder probar» y «Cerrar la tarea», no la llevan (174).
    // Cada paso lleva «?», que pide a Claude que lo explique (decisión del propietario, 2026-10-28).
    const botonQuitarPaso = (x: Paso, id: number, i: number, donde: string) => {
      const marca = `paso:${id}:${i}`
      const confirmando = aConfirmar === marca
      const pulsar = () => {
        if (!confirmando) return pedirConfirmar(marca)
        turnoConfirmar++
        void update($, porConfirmar, () => null)
          .then(() => quitarPaso($, id, i, x.texto))
          .then(aviso => {
            if (aviso) emergenteError($, aviso)
          })
          .catch(() => undefined)
      }
      // En una superficie gráfica, un enlace en línea, como el «?» del paso (tarea 397).
      if (grafica) return enlace(`quitar-paso:${donde}:${id}:${i}`, confirmando ? '¿Quitar? sí' : '×', pulsar)
      return enCaja(
        <Button key={`quitar-paso:${donde}:${id}:${i}`} label={confirmando ? '¿Quitar? sí' : '×'} plain onPress={pulsar}>
          <Text color="error" weight={confirmando ? 'bold' : undefined}>
            {confirmando ? ' ¿Quitar? sí' : ' ×'}
          </Text>
        </Button>,
        'error',
      )
    }
    // El texto de un paso, partido por palabras en líneas de `w` columnas, con sus botones («?» y «×», de `botones`
    // columnas) como una palabra más al final: van tras la última palabra, en la última línea, y si no caben, en una
    // propia. El motor no deja un Button dentro de un Text, así que el partido lo hace el panel.
    const partirPaso = (texto: string, w: number, botones: number): string[] => {
      const lineas: string[] = []
      for (const palabra of texto.split(' ')) {
        const ultima = lineas.at(-1)
        if (ultima !== undefined && (ultima + ' ' + palabra).length <= w) lineas[lineas.length - 1] = `${ultima} ${palabra}`
        else lineas.push(palabra)
      }
      if (lineas.length === 0) lineas.push('')
      if (lineas.at(-1)!.length + botones > w && lineas.at(-1) !== '') lineas.push('')
      return lineas
    }
    const lineaPaso = (x: Paso, id: number, i: number, donde: string) => {
      const color = x.estado === 'hecho' ? LETRA.neutra : TEXTO_PASO
      const quitable = pasoQuitable(x)
      const botones = 2 + (quitable ? (aConfirmar === `paso:${id}:${i}` ? ' ¿Quitar? sí'.length : 2) : 0)
      // Una ayuda de prueba lleva «(opcional)» tras su texto: no se exige para cerrar (decisión 184).
      const lineas = partirPaso(x.ayuda ? `${x.texto} (opcional)` : x.texto, Math.max(12, ancho - 4), botones)
      return (
        <Box flexDirection="row" alignItems="flex-start">
          {/* Numerados en lugar de marcas (decisión del propietario, 2026-10-31): hecho, en gris; en curso, el número
              en negrita; pendiente, normal. El número, sin punto, en tres columnas alineado a su derecha, y un espacio;
              el texto, a su derecha y con sangría colgante, como los títulos: «  1 Elegir», « 12 Probar». */}
          <Box width={4} flexShrink={0}>
            <Text color={color} weight={x.estado === 'en-curso' ? 'bold' : 'regular'}>
              {String(i + 1).padStart(3)}
            </Text>
          </Box>
          {/* Los botones siguen a la última palabra, también si el paso ocupa varias líneas (petición del propietario,
              2026-11-01). */}
          <Box flexDirection="column" flexShrink={1}>
            {lineas.slice(0, -1).map(l => (
              <Text color={color} weight="regular">
                {l}
              </Text>
            ))}
            <Box flexDirection="row">
              {lineas.at(-1) !== '' && (
                <Text color={color} weight="regular">
                  {lineas.at(-1)}
                </Text>
              )}
              {/* En una superficie gráfica, un «?» en línea, pequeño, que no agranda la fila (tarea 397). */}
              {grafica ? (
                enlace(`info-paso:${donde}:${id}:${i}`, '?', () => void preguntarPaso($, id, x))
              ) : (
                <Button key={`info-paso:${donde}:${id}:${i}`} label="?" plain onPress={() => preguntarPaso($, id, x)}>
                  {/* En verde, como Activar rama y Cerrar: así se ve que es un botón (decisión del propietario, 2026-10-30). */}
                  <Text color="success">{lineas.at(-1) === '' ? '?' : ' ?'}</Text>
                </Button>
              )}
              {quitable && botonQuitarPaso(x, id, i, donde)}
            </Box>
          </Box>
        </Box>
      )
    }

    // La marca del subagente de una tarea, a la derecha de su línea plegada: la única que queda en ella (decisión 168).
    // Sale de los subagentes vistos, no de los worktrees; su descripción, para el aviso. Siempre verde: llena (●)
    // mientras trabaja y vacía (○) parado, haya terminado y espere instrucciones o se haya detenido, solo con la tarea
    // en curso (petición del propietario, tarea 383; antes, roja si esperaba y sin marca si se detenía, decisión 162).
    const subagenteDe = (p: Peticion): { descripcion: string; trabaja: boolean; esperando: boolean } | undefined => {
      const trabajando = est.subagentes[p.id]
      if (trabajando !== undefined) return { descripcion: trabajando, trabaja: true, esperando: false }
      if (p.estado !== 'en-curso') return undefined
      const esperando = est.subagentesEsperando?.[p.id]
      if (esperando !== undefined) return { descripcion: esperando, trabaja: false, esperando: true }
      const parado = est.subagentesParados?.[p.id]
      return parado !== undefined ? { descripcion: parado, trabaja: false, esperando: false } : undefined
    }
    const marcaSubagente = (p: Peticion, donde: string) => {
      const subagente = subagenteDe(p)
      if (subagente === undefined) return null
      const glifo = subagente.trabaja ? MARCA_SUBAGENTE : MARCA_SUBAGENTE_PARADO
      const aviso = subagente.trabaja
        ? `${glifo}: un subagente trabaja en la ${String(p.id)} (${subagente.descripcion})`
        : subagente.esperando
          ? `${glifo}: el subagente de la ${String(p.id)} espera instrucciones (${subagente.descripcion})`
          : `${glifo}: el subagente de la ${String(p.id)} está detenido (${subagente.descripcion})`
      const avisar = () => emergente($, aviso, false)
      // En la app de escritorio, como en el terminal: el ● o el ○ en verde, como texto, sin botón nativo ni caja llena,
      // en un Client (pulsable.tsx) que avisa con un clic (tarea 432).
      const enApp = pulsable(`subagente-tarea:${donde}:${p.id}`, { forma: 'texto', texto: unTexto(<Text color="success">{glifo}</Text>) }, avisar)
      if (enApp !== null)
        return (
          <Box flexShrink={0} marginLeft={1}>
            {enApp}
          </Box>
        )
      // En VS Code y el móvil, el botón nativo pinta su label con la letra clara (tarea 397): el ● o el ○, con su forma,
      // sobre la caja verde, que no lo tapa.
      const boton = (
        <Button key={`subagente-tarea:${donde}:${p.id}`} label={glifo} plain onPress={avisar}>
          <Text color="success">{grafica ? glifo : ` ${glifo} `}</Text>
        </Button>
      )
      // En una superficie gráfica, en su caja llena de verde, como las órdenes de la tarea: el botón nativo no pinta el
      // color de su texto, y sin caja el ● o el ○ salían en blanco (tarea 397). Siempre verde (tarea 383).
      return enCaja(boton, 'success')
    }

    // Las órdenes de una tarea, en un menú de etiquetas en la primera fila de la tarea desplegada (decisión 168;
    // antes, letras a la derecha de la línea plegada). Cada una, con el estilo de las etiquetas de la cabecera: su
    // nombre, con mayúscula inicial, sin negrita (las de la cabecera, sí), sobre su fondo propio (FONDO_ORDEN); las de la tarea en verde, salvo las
    // que destruyen, en rojo. Si no caben en una fila, siguen en la siguiente. Primero las de la tarea: Poner en curso
    // (373), Activar rama, Abrir (396),
    // Cerrar, A observación (o Cerrar en observación, 241), Redescribir, «?» (254), A propuesta (243) y la que destruye (Eliminar, Descartar o Revertir); después, las de sus pasos: Separar pasos
    // y Paso +, al final y con la letra atenuada, para distinguirlas de las de la tarea (decisión 168, precisada por el
    // propietario el 2026-11-01).
    // En la app de escritorio, como en el terminal: el texto de su color sobre una etiqueta negra (FONDO_ORDEN),
    // redondeada y de altura mínima, en un Client (pulsable.tsx) que se pulsa con un clic, sin botón nativo (tarea 432;
    // decisión del propietario sobre el aspecto).
    // En VS Code y el móvil, sin Client, en su caja llena de su color (enCaja), del tamaño reducido de la 397, como las
    // de la cabecera: el botón nativo pinta solo su `label`, con la letra clara de la app, y sin la caja todas salían en
    // blanco (tarea 397, que las había dejado sin caja).
    type Tarea = { id: number; texto: string; rama?: string | null }
    const etiquetaOrden = (key: string, color: string | undefined, nombre: string, pulsar: () => void) => (
      <Box marginRight={separa} flexShrink={0}>
        {pulsable(key, { forma: 'etiqueta', texto: unTexto(<Text color={color} weight="regular">{nombre}</Text>), fondo: FONDO_ORDEN }, pulsar) ??
          enCaja(
            <Button key={key} label={nombre} plain onPress={pulsar}>
              <Text color={color} weight="regular" backgroundColor={grafica ? undefined : FONDO_ORDEN}>
                {grafica ? nombre : ` ${nombre} `}
              </Text>
            </Button>,
            color,
          )}
      </Box>
    )
    // Eliminar, en las eliminables: en cola o en curso y sin rama. Descartar, en las descartables: con rama, en cola o
    // en curso. En observación, Revertir en su lugar: ya entró en develop al cerrarla (decisión 115, 4). Nunca dos: una
    // tarea con rama no es eliminable.
    const accionDe = (p: Peticion, conEliminar: boolean): Accion | null =>
      conEliminar && eliminable(p)
        ? 'eliminar'
        : descartable(p)
          ? 'descartar'
          : revertibleEnObservacion(p, est.mergeadas)
            ? 'revertir'
            : null
    // Las de dos clics: el primero cambia la etiqueta por «¿Cerrar? sí» y el segundo actúa. A los 5 s, o con un clic
    // en otro botón del panel, vuelve a ser la etiqueta.
    const botonAccion = (p: Tarea, donde: string, accion: Accion) => {
      const { nombre, color, clave } = ACCIONES[accion]
      const marca = `${accion}:${p.id}`
      const confirmando = aConfirmar === marca
      const pulsar = () => {
        if (!confirmando) return pedirConfirmar(marca)
        turnoConfirmar++
        // Eliminar quita la tarea de la cola; descartar borra la rama y la pasa a descartada; cerrar la pasa a
        // develop por squash y la saca de la cola; A observación, igual, pero la deja en observación; Cerrar en observación
        // la saca, porque va bien; A propuesta la devuelve a sf/propuestas.md y la saca; A observación devuelve una cerrada a la cola, en observación. Todas, sin Claude («Comandos antes
        // que inferencia»).
        void update($, porConfirmar, () => null)
          .then(async () => {
            if (accion === 'eliminar') {
              const aviso = await eliminarTarea($, p.id, p.texto)
              if (aviso) emergenteError($, aviso)
              return
            }
            const r =
              accion === 'descartar'
                ? await descartarTarea($, p.id, p.texto)
                : accion === 'propuesta'
                  ? await aPropuestaTarea($, p.id, p.texto)
                  : accion === 'cerrarObservada'
                    ? await cerrarObservada($, p.id, p.texto)
                    : accion === 'reobservar'
                      ? await reobservarTarea($, p.id)
                      : await cerrarTarea($, p.id, p.texto, p.rama, accion === 'aObservacion' ? 'a-observacion' : 'cerrar')
            emergenteRespuesta($, r)
          })
          .catch(err => emergenteError($, `No se pudo ${accion === 'aObservacion' ? 'pasar a observación' : accion === 'cerrarObservada' ? 'cerrar' : accion === 'propuesta' ? 'pasar a propuesta' : accion === 'reobservar' ? 'devolver a observación' : accion} la ${String(p.id)}: ${String(err)}`))
      }
      // Revertir, confirmando, se parte en «¿Revertir?» y dos etiquetas, [eliminar] y [a Pendientes]: el segundo clic,
      // en una de ellas, revierte y deja la tarea en ese destino, eliminada sin rastro o de vuelta en Pendientes
      // (decisión 134).
      if (accion === 'revertir' && confirmando) {
        const revertirA = (destino: (typeof DESTINOS_REVERTIR)[number]) => () => {
          turnoConfirmar++
          void update($, porConfirmar, () => null)
            .then(() => revertirTarea($, p.id, p.texto, est.mergeadas[String(p.id)] ?? [], destino))
            .then(r => emergenteRespuesta($, r))
            .catch(err => emergenteError($, `No se pudo revertir la ${String(p.id)}: ${String(err)}`))
        }
        return (
          <Box flexDirection="row" flexShrink={0}>
            <Box marginRight={separa} flexShrink={0}>
              <Text dimColor>¿Revertir?</Text>
            </Box>
            {DESTINOS_REVERTIR.map(d => etiquetaOrden(`${clave}:${donde}:${p.id}:${d}`, color, TEXTO_DESTINO[d], revertirA(d)))}
          </Box>
        )
      }
      return etiquetaOrden(`${clave}:${donde}:${p.id}`, color, confirmando ? `¿${nombre}? sí` : nombre, pulsar)
    }

    // Activar rama (antes Probar, y antes la letra T): activa la rama de la tarea con git para ponerla en prueba, sin darla por buena; con un clic (decisiones
    // del propietario, 2026-10-29). Solo si la rama existe y no es la activa; si lo es, la cabecera ya la muestra en
    // dorado. Si la rama está en otro worktree, sale igual: al pulsarla, probarTarea lo comprueba y no cambia de rama.
    const conProbar = (p: Peticion) => probable(p, est.ramas, est.rama)
    // Cerrar y A observación, en las tareas en curso que solo esperan probarse y cerrarse, con rama o sin ella (decisiones
    // del propietario, 2026-10-29, y 188). Con dos clics.
    const conCerrar = (p: Peticion) => cerrable(p, est.ramas)
    // Separar, en las tareas en cola o en curso con dos pasos pendientes o más: abre el diálogo de /sf_split con solo los
    // pendientes y separa sin Claude; con más de cuatro, recuerda la forma corta (decisión del propietario, 2026-10-29).
    const conSplit = (p: Peticion) => separablePendientes(p)
    // A propuesta (tarea 243), en Pendientes: en cola y sin rama, si el sf/propuestas.md del proyecto tiene
    // «Propuestas pendientes» (realimentacion). Con dos clics, antes de la que destruye.
    const conPropuesta = (p: Peticion, donde: string) => donde === 'cola' && est.realimentacion !== null && devolvible(p)
    const botonSplit = (p: Peticion, donde: string) =>
      etiquetaOrden(`split-tarea:${donde}:${p.id}`, TEXTO_TAREA, 'Separar pasos', () => {
        const t = elegirPasos($, p, true)
        if (t) emergente($, t, false)
      })
    const botonProbar = (p: Peticion, donde: string) =>
      etiquetaOrden(`probar-tarea:${donde}:${p.id}`, 'success', 'Activar rama', () => {
        void probarTarea($, p.id, p.rama ?? '')
          .then(r => emergenteRespuesta($, r))
          .catch(err => emergenteError($, `No se pudo activar la rama de la ${String(p.id)}: ${String(err)}`))
      })
    // Abrir (decisión 396), tras Activar rama, en las tareas con documento (abrible): abre su documento como Activar
    // rama, en la versión de su rama, sin activarla; con su rama activa, el de la copia de trabajo. Un clic, sin Claude.
    const botonAbrir = (p: Peticion, donde: string) =>
      etiquetaOrden(`abrir-tarea:${donde}:${p.id}`, 'success', 'Abrir', () => {
        void abrirDocumentoTarea($, p.id, p.rama ?? '')
          .then(r => emergenteRespuesta($, r))
          .catch(err => emergenteError($, `No se pudo abrir el documento de la ${String(p.id)}: ${String(err)}`))
      })
    // Poner en curso (tarea 373), en Pendientes, en las en cola: la pasa a en curso con cola.py, con un clic y sin
    // confirmar, como Activar rama (se deshace devolviéndola a la cola), y pide a Claude que lance su subagente.
    const botonEnCurso = (p: Peticion, donde: string) =>
      etiquetaOrden(`en-curso-tarea:${donde}:${p.id}`, 'success', 'Poner en curso', () => {
        void enCursoTarea($, p.id, p.texto)
          .then(r => emergenteRespuesta($, r))
          .catch(err => emergenteError($, `No se pudo poner en curso la ${String(p.id)}: ${String(err)}`))
      })
    // A Pendientes (602), en las en curso de arriba: la devuelve a la cola con cola.py, con un clic y sin confirmar, como
    // Poner en curso. Con commits en su rama, la rama se queda guardada con ellos; si su subagente tiene trabajo sin traer
    // o cambios sin commit, cola.py no hace nada y el aviso dice cómo traerlos.
    const botonACola = (p: Peticion, donde: string) =>
      etiquetaOrden(`a-cola-tarea:${donde}:${p.id}`, 'success', 'A Pendientes', () => {
        void aColaTarea($, p.id, p.texto)
          .then(r => emergenteRespuesta($, r))
          .catch(err => emergenteError($, `No se pudo pasar a Pendientes la ${String(p.id)}: ${String(err)}`))
      })
    // Redescribir y Paso +, las órdenes que antes solo eran comandos (decisión 168): las dos acaban en Claude. Redescribir, en las que tienen descripción: lo mismo que /sf_redescribir N. Paso +, en las en
    // curso o en prueba, las de arriba: deja «/sf_paso N » en el prompt para escribir el paso, como /sf_paso N texto.
    const botonRedescribir = (p: Peticion, donde: string) =>
      etiquetaOrden(`redescribir-tarea:${donde}:${p.id}`, 'success', 'Redescribir', () => {
        emergente($, pedirRedescripcion($, est.peticiones, String(p.id)).replace(/^\/sf_redescribir/, 'Redescribir'), false)
      })
    // «?», en todas las tareas desplegadas con menú (254): pide a Claude que explique la tarea al propietario, como el
    // «?» de los pasos; en verde, tras Redescribir y antes de la que destruye, que sigue al final.
    const botonExplicar = (p: Peticion, donde: string) =>
      etiquetaOrden(`explicar-tarea:${donde}:${p.id}`, 'success', '?', () => {
        emergente($, explicarTarea($, p.id, p.texto), false)
      })
    const botonPaso = (p: Peticion, donde: string) =>
      etiquetaOrden(`paso-tarea:${donde}:${p.id}`, TEXTO_TAREA, 'Paso +', () => {
        const orden = `/sf_paso ${String(p.id)} `
        const avisar = () => emergente($, `Paso +: escribe «${orden.trim()} texto del paso».`, false)
        // Desde un temporizador, como los prompts del panel: el motor no deja tocar el prompt desde su hook.
        $.clock.after(50, () => {
          void $.prompt
            .fill({ text: orden })
            .then(r => {
              if (!r.isFilled) avisar()
            })
            .catch(avisar)
        })
      })
    // Una fila de etiquetas de orden, a la izquierda y partida si no cabe; sin órdenes, no se pinta. La usan las
    // tareas y las propuestas (decisión 197).
    const filaOrdenes = (ordenes: RenderChildren[]) =>
      ordenes.length === 0 ? null : (
        <Box flexDirection="row" flexWrap="wrap">
          {ordenes}
        </Box>
      )
    // Las órdenes de una tarea de la cola, por sitio: arriba (en curso o en prueba), Pendientes (cola) y En observación
    // (observacion). Con «?» (254), toda tarea tiene al menos una; una fila sin órdenes no se pinta.
    const menuOrdenes = (p: Peticion, donde: string) => {
      const enCola = donde === 'cola' || donde === 'arriba'
      const accion = accionDe(p, enCola)
      // Dos filas: la de las órdenes de la tarea y, debajo, la de las de sus pasos (petición del propietario,
      // 2026-11-01). Una fila sin órdenes no se pinta.
      const deTarea = [
        donde === 'cola' && ponibleEnCurso(p) ? botonEnCurso(p, donde) : null,
        conProbar(p) ? botonProbar(p, donde) : null,
        abrible(p, est.ramas, est.documentos) ? botonAbrir(p, donde) : null,
        enCola && conCerrar(p) ? botonAccion(p, donde, 'cerrar') : null,
        enCola && conCerrar(p) && observable(p) ? botonAccion(p, donde, 'aObservacion') : null,
        p.estado === 'en-observacion' ? botonAccion(p, donde, 'cerrarObservada') : null,
        p.descripcion ? botonRedescribir(p, donde) : null,
        botonExplicar(p, donde),
        conPropuesta(p, donde) ? botonAccion(p, donde, 'propuesta') : null,
        donde === 'arriba' && aparcable(p) ? botonACola(p, donde) : null,
        accion !== null ? botonAccion(p, donde, accion) : null,
      ].filter(x => x !== null)
      const dePasos = [enCola && conSplit(p) ? botonSplit(p, donde) : null, donde === 'arriba' ? botonPaso(p, donde) : null].filter(x => x !== null)
      if (deTarea.length === 0 && dePasos.length === 0) return null
      return (
        <Box flexDirection="column">
          {filaOrdenes(deTarea)}
          {filaOrdenes(dePasos)}
        </Box>
      )
    }

    // Una línea del detalle, en la columna 0: sus partes, separadas por « · »; se parte si no cabe. Cada parte, hermana
    // de las demás: un color heredado no se puede anular dentro.
    const lineaDetalle = (partes: RenderChildren[]) => {
      const hay = partes.filter(x => x !== null && x !== undefined && x !== false && x !== '')
      if (hay.length === 0) return null
      if (hay.length === 1) return hay[0]
      return <Text>{hay.flatMap((x, i) => (i > 0 ? [<Text dimColor> · </Text>, x] : [x]))}</Text>
    }
    // La línea de la rama: «Rama: feature/NN-nombre», con « (no existe)» si no está en el repositorio (decisión del
    // propietario, 2026-10-29); tras ella, en la misma línea, «Commit: …» (tarea 237). Sin rama, la línea empieza por el commit. Igual
    // en todas las secciones: en observación o la que se mira, cómo probarla y el OK de Claude van aparte (tarea 237).
    const lineaRama = (p: Peticion) =>
      lineaDetalle([
        p.rama ? (
          <Text dimColor>
            Rama: {p.rama}
            {est.ramas[p.rama] === false ? ' (no existe)' : ''}
          </Text>
        ) : null,
        p.commit ? <Text dimColor>Commit: {p.commit}</Text> : null,
      ])
    // En observación o la que se mira, el OK de Claude y cómo probarla, en un desplegable propio, «Prueba», plegado al
    // empezar, con la cabecera subrayada como «Descripción» y «Pasos»; con «✓» en verde tras ella si Claude comprobó
    // algo (decisión 179 y peticiones del propietario en la tarea 237). Su clave, por sitio: prueba:<sitio>:<id>.
    // Desplegado, en la columna del título, dos apartados con su rótulo atenuado, «Comprobado por Claude» y «Qué
    // mirar»; debajo, un punto por línea, con guion y sangría colgante (puntosDe parte por «;»); el contexto del
    // principio («Tras publicar:»), antes de los puntos, atenuado.
    const apartadoPrueba = (rotulo: string, texto: string, color: string | undefined, columna: number) => {
      const { contexto, puntos } = puntosDe(texto)
      return (
        <Box flexDirection="column">
          <Box paddingLeft={columna}>
            <Text dimColor>{rotulo}</Text>
          </Box>
          {contexto !== null && (
            <Box paddingLeft={columna + 2}>
              <Text dimColor>{contexto}:</Text>
            </Box>
          )}
          {puntos.map(x => (
            <Box flexDirection="row" alignItems="flex-start" paddingLeft={columna + 2}>
              <Box width={2} flexShrink={0}>
                <Text dimColor>-</Text>
              </Box>
              <Box flexShrink={1}>
                <Text color={color ?? TEXTO_TAREA} weight="regular">{x}</Text>
              </Box>
            </Box>
          ))}
        </Box>
      )
    }
    const bloquePrueba = (p: Peticion, donde: string, columna: number, fijar: Record<string, boolean> = {}) => {
      if (!p.prueba) return null
      const k = `prueba:${donde}:${p.id}`
      return (
        <Box flexDirection="column">
          <Button key={k} plain onPress={alternar(k, abierta(k), fijar)}>
            <Text dimColor underline>
              Prueba
            </Text>
          </Button>
          {abierta(k) && p.prueba && apartadoPrueba('Qué mirar', p.prueba, undefined, columna)}
        </Box>
      )
    }
    // Los pasos, desplegable propio en la columna 0, plegado al empezar: su cabecera, «Pasos 3/5», el rótulo y los
    // hechos del total, sin el paso actual; desplegado, la lista, sin sangría (decisiones del propietario,
    // 2026-10-28 y 2026-10-31). Su clave, por sitio: pasos:<sitio>:<id>.
    const bloquePasos = (t: Peticion, donde: string, fijar: Record<string, boolean> = {}) => {
      const pasos = t.pasos
      if (pasos.length === 0) return null
      const k = `pasos:${donde}:${t.id}`
      return (
        <Box flexDirection="column">
          <Button key={k} plain onPress={alternar(k, abierta(k), fijar)}>
            {/* Con el brillo de la línea de la rama (decisión del propietario, 2026-10-31). */}
            <Text dimColor underline>
              Pasos
            </Text>
            <Text dimColor> {cuentaPasos(pasos)}</Text>
          </Button>
          {/* La lista, sin sangría: en la columna 0, como la rama (decisión del propietario, 2026-10-31). */}
          {abierta(k) && (
            <Box flexDirection="column">
              {pasos.map((x, i) => lineaPaso(x, t.id, i, donde))}
            </Box>
          )}
        </Box>
      )
    }

    // La descripción de una tarea desplegada empieza en la columna de su título (decisión del propietario,
    // 2026-10-31): tras el hueco, el número (tres columnas entre los dos) y un espacio.
    const columnaTitulo = (id: number) => hueco(id) + String(id).length + 1
    const bloqueDescripcion = (texto: string, columna: number) => (
      <Box flexDirection="column" paddingLeft={columna}>
        {parrafos(texto).map((x, i) => (
          <Box marginTop={i > 0 ? 1 : 0}>
            <Text color={TEXTO_TAREA} weight="regular">{x}</Text>
          </Box>
        ))}
      </Box>
    )
    // Desplegada, debajo del título y en este orden (decisión del propietario, 2026-10-31, con el orden precisado el
    // mismo día): la línea de la rama (rama y commit); en observación, «Prueba», desplegable propio plegado al empezar (prueba:<sitio>:<id>), con el OK de Claude y la prueba en la columna del título; «Descripción»,
    // desplegable propio plegado al empezar (desc:<sitio>:<id>), con el texto en la columna del título; y los pasos,
    // desplegable propio. Lo que la tarea no tiene, no sale.
    // Con órdenes, la primera fila es su menú (decisión 168): toda tarea con alguna orden se despliega.
    const hayDetalle = (p: Peticion, conPrueba: boolean, ordenes: RenderChildren = null) =>
      ordenes !== null || p.descripcion !== null || p.rama !== null || p.commit !== null || p.pasos.length > 0 || (conPrueba && p.prueba !== null)
    const detalleTarea = (p: Peticion, donde: string, conPrueba: boolean, columna: number, ordenes: RenderChildren = null) => {
      const kDesc = `desc:${donde}:${p.id}`
      // Con todas sus partes sin tocar, la Descripción sale desplegada; en cuanto el propietario despliega o pliega
      // una, manda lo guardado (decisión del propietario, 2026-11-01). Al tocar Pasos, la Descripción se guarda abierta.
      const sinTocar = plegadas[kDesc] === undefined && plegadas[`pasos:${donde}:${p.id}`] === undefined && plegadas[`prueba:${donde}:${p.id}`] === undefined
      const descAbierta = p.descripcion !== null && (sinTocar || abierta(kDesc))
      const fijar: Record<string, boolean> = p.descripcion !== null && sinTocar ? { [kDesc]: false } : {}
      return (
        <Box flexDirection="column">
          {ordenes}
          {lineaRama(p)}
          {conPrueba && bloquePrueba(p, donde, columna, fijar)}
          {p.descripcion && (
            <Box flexDirection="column">
              <Button key={kDesc} plain onPress={alternar(kDesc, descAbierta)}>
                {/* Con el brillo de la línea de la rama, como «Pasos» (decisión del propietario, 2026-10-31). */}
                <Text dimColor underline>
                  Descripción
                </Text>
              </Button>
              {descAbierta && bloqueDescripcion(p.descripcion, columna)}
            </Box>
          )}
          {bloquePasos(p, donde, fijar)}
        </Box>
      )
    }

    // La fila del título (decisión del propietario, 2026-10-31): a la izquierda, en una columna de ancho fijo
    // (columnaTitulo), lo que va antes del título (hueco, número y espacio); a su derecha, el título, que al partirse
    // sigue en su columna (sangría colgante). Con algo que desplegar, las dos partes despliegan: el título, con la
    // clave de la tarea; la izquierda, con <clave>:num (Button solo admite Text de hijos). El subrayado, solo en el número.
    // El tipo de la tarea, tras su título, entre paréntesis, en minúsculas y en el color de su título, sin atenuar: « (deliberar)» (decisión del
    // propietario, 2026-10-31). Sin tipo, nada.
    const sufijoTipo = (tipo: string | null | undefined) => (tipo ? ` (${tipo})` : '')
    // Detrás, atenuado, « · espera a la N» mientras la que espera siga abierta (tarea 436).
    const conTipo = (texto: string, tipo: string | null | undefined, p?: Peticion): RenderChildren[] => {
      const espera = p ? esperaAbierta(p, est.peticiones) : null
      return [
        texto,
        ...(tipo ? [<Text>{sufijoTipo(tipo)}</Text>] : []),
        ...(espera !== null ? [<Text dimColor>{` · espera a la ${String(espera)}`}</Text>] : []),
        // Una en cola con rama lleva trabajo guardado (602): al ponerla en curso sigue en esa rama.
        ...(p && conRamaGuardada(p) ? [<Text dimColor>{' · rama guardada'}</Text>] : []),
      ]
    }
    // Con `delante`, un margen de ese ancho antes de la cabeza, fuera de su botón: alinea los números a la derecha.
    // En una superficie gráfica (grafica), la columna del número crece con él (mínimo, su ancho más dos celdas por el
    // relleno del botón nativo) y el título, plegado, se corta con puntos suspensivos; desplegado, se parte.
    // Allí, además, el botón nativo no pinta el color del número ni del título, ni corta el título con «…» (tarea 337):
    // número y título van fuera del botón, como texto, y el botón que despliega es un «▸» (plegada) o «▾» (desplegada)
    // al final de la fila; el número sigue subrayado si se despliega.
    // En la app de escritorio, la línea que se despliega es un Client (pulsable.tsx) con lo mismo: número, título y
    // «▸» o «▾» como texto, sin botón nativo ni su contorno, y se pulsa entera, como en el terminal (tarea 432).
    const filaTitulo = (cabeza: RenderChildren, ancho: number, cuerpo: RenderChildren, clave: string | null, delante = 0) => {
      const titulo = grafica ? <Text wrap={clave && abierta(clave) ? 'wrap' : 'truncate-end'}>{cuerpo}</Text> : cuerpo
      const linea =
        clave === null
          ? null
          : pulsable(
              clave,
              { forma: 'linea', cabeza: cabeza === null ? null : unTexto(cabeza), ancho, delante, cuerpo: unTexto(cuerpo), abierta: abierta(clave), flecha: abierta(clave) ? '▾' : '▸' },
              alternar(clave),
              true,
            )
      if (linea !== null) return linea
      if (grafica)
        return (
          <Box flexDirection="row" alignItems="flex-start" minWidth={0}>
            {cabeza !== null && (
              <Box minWidth={ancho} flexShrink={0} paddingLeft={delante}>
                {cabeza}
              </Box>
            )}
            <Box flexShrink={1} flexGrow={1} minWidth={0} overflow="hidden">
              {titulo}
            </Box>
            {clave && (
              <Box flexShrink={0} marginLeft={1}>
                <Button key={clave} plain onPress={alternar(clave)}>
                  {abierta(clave) ? '▾' : '▸'}
                </Button>
              </Box>
            )}
          </Box>
        )
      return (
        <Box flexDirection="row" alignItems="flex-start">
          <Box width={ancho} flexShrink={0} paddingLeft={delante}>
            {clave ? (
              <Button key={`${clave}:num`} plain onPress={alternar(clave)}>
                {cabeza}
              </Button>
            ) : (
              cabeza
            )}
          </Box>
          <Box flexShrink={1}>
            {clave ? (
              <Button key={clave} plain onPress={alternar(clave)}>
                {titulo}
              </Button>
            ) : (
              titulo
            )}
          </Box>
        </Box>
      )
    }

    const peticion = (p: Peticion, conPrueba: boolean, donde: string) => {
      const id = String(p.id)
      // Las órdenes, en el menú de la tarea desplegada; en la línea plegada, solo el ● del subagente (decisión 168).
      const ordenes = donde === 'cola' || donde === 'observacion' ? menuOrdenes(p, donde) : null
      const agente = donde === 'cola' || donde === 'observacion' ? marcaSubagente(p, donde) : null
      const conEliminar = (fila: RenderChildren) =>
        agente ? (
          <Box flexDirection="row" alignItems="flex-start">
            <Box flexGrow={1} flexShrink={1} minWidth={grafica ? 0 : undefined}>
              {fila}
            </Box>
            {agente}
          </Box>
        ) : (
          fila
        )
      // Plegada, como arriba (decisión del propietario, 2026-10-31): solo «número título (tipo)», con el título
      // entero y sangría colgante. El OK de Claude va en la línea de la rama y la cuenta de pasos, en «Pasos N/M».
      // Cada fila, con su propia clave de despliegue por sección (norma del propietario, 2026-10-28).
      const k = `pet:${donde}:${p.id}`
      const hayMas = hayDetalle(p, conPrueba, ordenes)
      // Sin ▸/▾: el código de una tarea que se despliega va subrayado (norma del propietario, 2026-10-28).
      // El código, con el color de su letra; el de una tarea en curso, en dorado. Su texto, sin dorado: la línea en dorado solo va arriba (decisión del propietario,
      // 2026-10-28, precisada el 2026-10-29: se refería al texto). Subrayado si se despliega.
      const enCursoP = enCursoOObservando(p)
      const codigo = (
        <Text>
          <Text color={colorNumero(p.id, enCursoP)} backgroundColor={fondoNumero(p.id)} underline={hayMas}>
            {id}
          </Text>
        </Text>
      )
      const columna = columnaTitulo(p.id)
      const fila = filaTitulo(
        <Text>{codigo} </Text>,
        columna,
        <Text color={TEXTO_TAREA} weight="regular">{conTipo(p.texto, p.tipo, p)}</Text>,
        hayMas ? k : null,
        hueco(p.id),
      )
      if (!hayMas || !abierta(k)) return conEliminar(fila)
      // Desplegada: debajo del título, su detalle.
      return (
        <Box flexDirection="column">
          {conEliminar(fila)}
          {detalleTarea(p, donde, conPrueba, columna, ordenes)}
        </Box>
      )
    }

    const grupos: [Peticion['estado'], string, string, boolean][] = [
      ['en-curso', 'curso', 'En curso', true],
      ['en-cola', 'cola', 'Pendientes', false],
      ['en-observacion', 'observacion', 'En observación', true],
    ]
    const grupo = ([estadoP, clave, titulo, conPrueba]: (typeof grupos)[number], desde = 0) => {
      // Cada tarea, en una sola sección (decisión del propietario, 2026-10-31): las en curso y la que se está
      // mirando, solo arriba, ni en Pendientes ni en observación. La última que ha cambiado arriba (petición 166).
      const lista = porCambio(est.peticiones.filter(p => p.estado === estadoP && !enCursoOObservando(p))).slice(desde)
      // Pendientes y En observación se ven siempre, también con 0, como Cerradas (petición del propietario, 2026-10-31):
      // si desaparecen, parece un fallo.
      // La cuenta, sin reparto por letra (decisión del propietario, 2026-10-31).
      const cuenta = String(lista.length)
      return seccion(clave, titulo, cuenta, lista.map(p => peticion(p, conPrueba, clave)))
    }
    // Las en curso van arriba, en dorado; aquí, la cola. En observación va después, en el mismo bloque.
    // El error de la cola va con los demás avisos, bajo la cabecera.
    const secPeticiones = grupo(grupos[1])
    const secObservacion = grupo(grupos[2])

    // Propuestas: las por decidir del sf/propuestas.md del proyecto, la última sección, tras Cerradas (decisiones 194 y 197).
    const rf = est.realimentacion
    // La columna de los números de las propuestas: el más largo y un espacio; sin números, ninguna.
    const anchoNumProp = Math.max(0, ...(rf?.porRevisar ?? []).map(x => x.numero?.length ?? 0))
    const columnaProp = anchoNumProp > 0 ? anchoNumProp + 1 : 0
    const secPropuestas =
      rf === null
        ? null
        : seccion(
            'propuestas',
            'Propuestas',
            String(rf.porRevisar.length),
            <Box flexDirection="column">
              {/* Sin rótulo ni cuentas encima: la sección empieza por las propuestas; las por decidir, en su cabecera
                  (decisión del propietario, 2026-10-31). */}
              {rf.porRevisar.map(pr => {
                // Como las tareas (decisión del propietario, 2026-10-31): a la izquierda, en una columna de ancho fijo
                // común a todas, el número alineado a la derecha y un espacio; a su derecha, el título entero, con
                // sangría colgante. Plegada, solo número y título; desplegada, como una tarea de Pendientes:
                // el resumen en la columna del título y, tras todo el texto, su fila de etiquetas, a la izquierda (decisión 197).
                const k = `prop:${pr.titulo}`
                // «A Pendientes»: la pasa a tarea en cola del proyecto, sin Claude, como etiqueta de orden y con dos clics,
                // «¿A Pendientes? sí», como las demás que mueven una tarea (decisión 197; antes, la «→»).
                const marcaPendientes = `a-pendientes:${pr.numero ?? pr.titulo}`
                const confirmandoPendientes = aConfirmar === marcaPendientes
                const aTarea = etiquetaOrden(marcaPendientes, 'success', confirmandoPendientes ? '¿A Pendientes? sí' : 'A Pendientes', () => {
                  if (!confirmandoPendientes) return pedirConfirmar(marcaPendientes)
                  turnoConfirmar++
                  void update($, porConfirmar, () => null)
                    .then(() => convertirPropuesta($, pr))
                    .then(m => emergente($, m))
                    .catch(err => emergenteError($, `A Pendientes: ${String(err)}`))
                })
                // Sin ▸/▾: el número de la propuesta, subrayado, dice que se despliega.
                // Mismo estilo que las tareas: sin negrita y un punto menos de brillo.
                const cabeza = (
                  <Text color={TEXTO_TAREA} weight="regular">
                    {' '.repeat(anchoNumProp - (pr.numero?.length ?? 0))}
                    {pr.numero ? <Text underline>{pr.numero}</Text> : ''}{' '}
                  </Text>
                )
                const cuerpo = <Text color={TEXTO_TAREA} weight="regular">{pr.titulo}</Text>
                // Sin números en ninguna, sin columna: el título, en la columna 0.
                // En una superficie gráfica, también sin números, como las tareas: el título fuera del botón (tarea 337).
                const fila =
                  columnaProp > 0 || grafica ? (
                    filaTitulo(columnaProp > 0 ? cabeza : null, columnaProp, cuerpo, k)
                  ) : (
                    <Button key={k} plain onPress={alternar(k)}>
                      {cuerpo}
                    </Button>
                  )
                if (!abierta(k)) return fila
                return (
                  <Box flexDirection="column">
                    {fila}
                    {pr.resumen !== '' && (
                      <Box paddingLeft={columnaProp}>
                        <Text color={TEXTO_TAREA} weight="regular">
                          {pr.resumen}
                        </Text>
                      </Box>
                    )}
                    {filaOrdenes([aTarea])}
                  </Box>
                )
              })}
            </Box>,
          )

    // Documentos (decisión 468): los .html del proyecto que hay en develop, en un árbol de dos niveles, tema y documento
    // (arbolDocumentos), tras Cerradas y antes de Propuestas, que es la última (197). Plegada al empezar, como cada tema.
    // Un clic en un documento lo lee al momento de develop y lo abre con el tema del proyecto (abrirDocumentoProyecto),
    // sin Claude y sin cambiar la rama activa. Sin documentos, sin sección.
    const arbol = arbolDocumentos(est.documentosProyecto ?? [], est.titulosProyecto ?? {})
    // Los catálogos de decisiones (359 y 389) van en el tema Decisiones, con los .html de decisiones que haya en develop
    // (ninguno de los catálogos, que están fuera de git): sus dos enlaces, los que existan en el disco. Sin ellos, nada.
    const catalogos = (['vigentes', 'deprecadas'] as const).filter(c => est.catalogosDecisiones?.[c])
    const nDocumentos = arbol.reduce((n, t) => n + t.documentos.length, 0) + catalogos.length
    const abrirCatalogo = (cual: 'vigentes' | 'deprecadas') => () => {
      void abrirCatalogoDecisiones($, cual)
        .then(r => emergenteRespuesta($, r))
        .catch(err => emergenteError($, `No se pudo abrir las decisiones ${cual}: ${String(err)}`))
    }
    const abrirDelArbol = (ruta: string) => () => {
      void abrirDocumentoProyecto($, ruta)
        .then(r => emergenteRespuesta($, r))
        .catch(err => emergenteError($, `No se pudo abrir ${ruta}: ${String(err)}`))
    }
    const secDocumentos =
      nDocumentos === 0
        ? null
        : seccion(
            'documentos',
            'Documentos',
            String(nDocumentos),
            (catalogos.length && !arbol.some(t => t.tema === 'Decisiones') ? [...arbol, { tema: 'Decisiones', documentos: [] }] : arbol).map(t => {
              const k = `doctema:${t.tema}`
              const extra = t.tema === 'Decisiones' ? catalogos.length : 0
              const rotulo = `${t.tema} · ${String(t.documentos.length + extra)}`
              const fila = (
                <Button key={k} label={rotulo} plain onPress={alternar(k)}>
                  <Text color={TEXTO_TAREA} weight="regular">
                    {rotulo}
                  </Text>
                  {abierta(k) ? ' ▾' : ' ▸'}
                </Button>
              )
              if (!abierta(k)) return fila
              return (
                <Box flexDirection="column">
                  {fila}
                  <Box flexDirection="column" paddingLeft={2}>
                    {t.documentos.map(d => (
                      <Button key={`doc:${d.ruta}`} label={d.nombre} plain onPress={abrirDelArbol(d.ruta)}>
                        <Text color={TEXTO_TAREA} weight="regular">
                          {grafica ? d.nombre : enLinea(d.nombre, 2)}
                        </Text>
                      </Button>
                    ))}
                    {t.tema === 'Decisiones' &&
                      catalogos.map(c => (
                        <Button key={`catalogo:${c}`} label={c} plain onPress={abrirCatalogo(c)}>
                          <Text color={TEXTO_TAREA} weight="regular">
                            {c === 'vigentes' ? 'Vigentes' : 'Deprecadas'}
                          </Text>
                        </Button>
                      ))}
                  </Box>
                </Box>
              )
            }),
          )

    // Cerradas en esta sesión, la última arriba, con su código en verde si se probó.
    // Una línea por petición; un clic despliega el texto entero y el commit.
    // Salen del historial (tarea 145): las tareas con un evento de cierre en la sesión, por la fecha del último. Cada
    // tarea, en una sola sección (decisión del propietario, 2026-10-31): solo las que ya han salido de la cola y las
    // descartadas que siguen en ella; una en observación, reabierta o de vuelta en Pendientes sale en su sección, no
    // aquí. Las eliminadas y las absorbidas por /sf_fusionar no entran: salen sin cerrarse.
    const ms = await read($, sesion)
    const limpiadas = ms.limpiadas ?? {}
    const porId = new Map<number, Cerrada>()
    for (const t of [...est.salidas, ...est.peticiones]) {
      const enLaCola = enCola.get(t.id)
      if (enLaCola !== undefined && enLaCola.estado !== 'descartada') {
        porId.delete(t.id)
        continue
      }
      if (t.estado === 'eliminada' || t.estado === 'absorbida') {
        porId.delete(t.id)
        continue
      }
      const e = ultimoCierre(t.historial, desde)
      if (e === null) continue
      porId.set(t.id, { id: t.id, texto: t.texto, commit: t.commit ?? commitsDe(t.historial)[0] ?? null, fecha: e.fecha ?? 0, tipo: t.tipo ?? null })
    }
    // Las quitadas con «limpiar» no salen mientras sigan cerradas, descartadas o revertidas (estas, solo las de antes de
    // la decisión 134) y sin otro cierre después; si vuelven a cerrarse, vuelven. Una revertida ahora no queda en
    // Cerradas: eliminada, no entra; de vuelta en Pendientes, sale solo allí, como reabierta.
    const limpiable = (id: number) => {
      const p = enCola.get(id)
      return p === undefined || p.estado === 'descartada'
    }
    const visible = (c: Cerrada) => !(limpiadas[String(c.id)] === c.fecha && limpiable(c.id))
    // Lo último arriba: la fecha más reciente entre su último cierre y el último cambio de su historial (decisión 129).
    const tocada = new Map([...est.salidas, ...est.peticiones].map(t => [t.id, Math.max(0, ...t.historial.map(e => e.fecha ?? 0))] as const))
    const orden = (c: Cerrada) => Math.max(c.fecha, tocada.get(c.id) ?? 0)
    const cerradas: Cerrada[] = [...porId.values()].filter(visible).sort((x, y) => orden(y) - orden(x))
    const total = cerradas.length
    // Botón para limpiar Cerradas: quita de la lista las cerradas (C), las descartadas (D) y las revertidas (R), las
    // que ya no piden nada; las descartadas salen además de la cola, con cola.py. Se llama «limpiar» (decisiones del
    // propietario, 2026-10-29). Es una etiqueta de orden, con dos clics, «¿Limpiar? sí», en el color de las órdenes:
    // no destruye trabajo (282).
    const aQuitar = cerradas.filter(c => limpiable(c.id))
    const conDescartadas = aQuitar.some(c => enCola.get(c.id)?.estado === 'descartada')
    const confirmandoLimpiar = aConfirmar === 'limpiar'
    const quitarProbadas =
      aQuitar.length === 0
        ? null
        : etiquetaOrden('limpiar-cerradas', 'success', confirmandoLimpiar ? '¿Limpiar? sí' : `Limpiar (${aQuitar.length})`, () => {
            if (!confirmandoLimpiar) return pedirConfirmar('limpiar')
            turnoConfirmar++
            void update($, porConfirmar, () => null)
              .then(() => limpiarCerradas($, aQuitar, conDescartadas))
              .then(aviso => {
                if (aviso) emergenteError($, aviso)
              })
              .catch(() => undefined)
          })
    // El push de develop que falló al cerrar una tarea, hasta que origin/develop tenga su commit (decisión 115, 19).
    const sinPush = new Set(est.pushPendiente)
    const lineaPush =
      est.pushPendiente.length === 0 ? null : (
        <Text color="warning">{enLinea(`falta el push de develop (${[...est.pushPendiente].sort((a, b) => a - b).join(' ')})`, 0)}</Text>
      )
    // Cerradas se ve siempre, también con 0 al empezar la sesión (decisión del propietario, 2026-10-28).
    const idsCerradas = cerradas.map(c => c.id)
    const secHecho =
      seccion(
            'hecho',
            'Cerradas',
            <Text dimColor={total === 0}>{total}</Text>,
            // «Limpiar (N)», solo desplegada, en su fila de etiquetas, a la izquierda, encima de la lista (282).
            [quitarProbadas && filaOrdenes([quitarProbadas]), ...cerradas.map(c => {
              const k = `hecho:${c.id}`
              const id = String(c.id)
              // Sin led: el código de la tarea va en verde si está cerrada y en rojo si se ha reabierto
              // en observación para corregirla, con su mismo número (norma del propietario, 2026-10-28).
              const esCerrada = cerrada(c.id)
              // Desplegada, Revertir en su menú, en las cerradas que han entrado en develop: con su
              // commit «… (N)» en develop (decisión del propietario, 2026-10-29). El primer clic la parte en
              // «¿Revertir?» [eliminar] [a Pendientes]; el segundo, en uno de ellos, revierte (decisiones 134 y 168).
              const revertir = esCerrada && (est.mergeadas[id]?.length ?? 0) > 0
              // A observación, en todas las cerradas, antes de Revertir: la cerrada por error vuelve a observación
              // con su commit de develop, con dos clics (296).
              const reobservar = esCerrada
              // Plegada, como arriba: el título entero, con sangría colgante; se despliega si tiene commit u órdenes.
              const hayMas = c.commit !== null || revertir || reobservar
              const codigo = (
                <Text>
                  <Text color={colorNumero(c.id)} backgroundColor={fondoNumero(c.id)} underline={hayMas}>
                    {id}
                  </Text>
                </Text>
              )
              const fila = filaTitulo(<Text>{codigo} </Text>, columnaTitulo(c.id), <Text color={TEXTO_TAREA} weight="regular">{conTipo(c.texto, c.tipo)}</Text>, hayMas ? k : null, hueco(c.id))
              if (!hayMas || !abierta(k)) return fila
              return (
                <Box flexDirection="column">
                  {fila}
                  {(reobservar || revertir) && (
                    <Box flexDirection="row" flexWrap="wrap">
                      {reobservar && botonAccion(c, 'hecho', 'reobservar')}
                      {revertir && botonAccion(c, 'hecho', 'revertir')}
                    </Box>
                  )}
                  {/* Sin rama ni pasos: la línea empieza por el commit, en la columna 0. Sin commit ni push pendiente, no
                      sale: ni rótulos vacíos ni filas gastadas (decisión del propietario, 2026-10-31). */}
                  {lineaDetalle([
                    c.commit ? <Text dimColor>Commit: {c.commit}</Text> : null,
                    sinPush.has(c.id) ? <Text color="warning">falta el push</Text> : null,
                  ])}
                </Box>
              )
            }), lineaPush].filter(x => x !== null),
          )

    // Métricas de la sesión: los ceros, atenuados.
    const nPrompts = await read($, prompts)
    // Estilo marcador, compacto: solo los prompts (decisión del propietario, 2026-10-27), cada una con la cifra en negrita y en color
    // delante de su etiqueta; los ceros, atenuados. Las cerradas se cuentan en la cabecera de Cerradas.
    // «1 prompt», en singular (tarea 356).
    const etiquetaPrompts = nPrompts === 1 ? 'prompt' : 'prompts'
    const metricas: [number, string, string][] = [
      [nPrompts, etiquetaPrompts, 'suggestion'],
    ]
    // Cada casilla, una etiqueta con fondo, como todo lo de la cabecera (decisión del propietario, 2026-10-29); con
    // el ancho común de la cabecera (tarea 260) y sin encogerse, para que la rama no la parta en líneas.
    // Con el ancho común, «N prompts» se come su relleno antes que ensanchar la etiqueta.
    const casilla = ([n, etiqueta, color]: [number, string, string]) => {
      const t = `${String(n)} ${etiqueta}`
      const w = anchoDe(t, 0)
      const [i, d] = huecos(t.length, w)
      return (
        <Box flexShrink={0} marginRight={1} width={caja(w)} backgroundColor={FONDO_ETIQUETA}>
          <Text backgroundColor={FONDO_ETIQUETA}>
            {' '.repeat(i)}
            <Text weight="bold" color={n === 0 ? undefined : color} dimColor={n === 0}>
              {String(n)}
            </Text>{' '}
            <Text dimColor>{etiqueta}</Text>
            {' '.repeat(d)}
          </Text>
        </Box>
      )
    }
    // El marcador va fijo en la segunda fila de la cabecera, tras la duración, sin sección: siempre a la vista. Pasó
    // de la primera a la segunda para dejar sitio a RELEASE en un panel estrecho (decisión del propietario, 2026-10-29).
    // La duración de la sesión, en horas y minutos, en una etiqueta a la izquierda de la segunda fila (decisión del
    // propietario, 2026-10-29): cuenta desde que se abrió; /reload-plugins no la reinicia.
    const inicio = await read($, inicioSesion)
    const ultimo = await read($, minuto)
    const transcurrido = inicio > 0 ? Math.max(0, Math.max(ultimo, await $.clock.now()) - inicio) : null
    const duracion =
      transcurrido === null ? null : (() => {
        const min = Math.floor(transcurrido / 60_000)
        const h = Math.floor(min / 60)
        return h > 0 ? `${String(h)}h ${String(min % 60).padStart(2, '0')}m` : `${String(min)}m`
      })()
    // El ancho común de las etiquetas de la cabecera, salvo la rama (tarea 260; ANCHO_ETIQUETA, en estilo.ts): cuántas
    // salen en cada fila y sus textos. ACTUALIZAR o REFRESCAR se cuenta como ACTUALIZAR, la más larga de las dos.
    const hayActualizar = est.tipo !== 'sin-sf' && (await read($, actualizacion)) !== null
    // El modo prueba, solo en el repositorio fuente de la SF (enLaFuente, por su marca: hace falta allí y solo allí).
    const enFuente = await enLaFuente($)
    const hayPrueba = enFuente && ((await read($, prueba)).disponible || (await desdeCopia($)))
    const textoSf = est.versionPlugin ? `SF ${est.versionPlugin}` : 'SF'
    // Lo que necesita cada una como mínimo: su texto; el relleno se sacrifica antes que el ancho común.
    const fila1 = [hayActualizar && 'ACTUALIZAR'.length, est.tipo !== 'sin-sf' && 'RELEASE'.length, est.tipo !== 'sin-sf' && 'TURBO'.length, hayPrueba && 'PRUEBA'.length, textoSf.length]
    const fila2 = [duracion !== null && duracion.length, `${String(nPrompts)} ${etiquetaPrompts}`.length]
    const deFila = (f: (number | false)[]) => f.filter((n): n is number => typeof n === 'number')
    // En una superficie gráfica, sin ancho común: cada etiqueta, con su texto y un espacio a cada lado (tarea 323).
    const comun = grafica ? null : anchoComun(ancho, [
      { necesita: deFila(fila1), reserva: 0 },
      // La rama va sola en la tercera fila: no le quita sitio a la segunda.
      { necesita: deFila(fila2), reserva: 0 },
    ])
    // El ancho de una etiqueta de texto t: el común si su texto cabe en él (con el relleno que quepa); si no (las que
    // piden confirmar), el suyo con `relleno`; sin común, el suyo, con un espacio a cada lado.
    const anchoDe = (t: string, relleno = 2) => (comun === null ? t.length + 2 : t.length <= comun ? comun : t.length + relleno)
    // El ancho de la caja de una etiqueta: en el terminal, el calculado; en una superficie gráfica, el de su contenido.
    const caja = (w: number) => (grafica ? undefined : w)
    const marcador = (
      <Box flexDirection="row" flexShrink={0}>
        {metricas.map(casilla)}
      </Box>
    )
    const etiquetaDuracion =
      duracion === null ? null : (
        <Box flexShrink={0} marginRight={1} width={caja(anchoDe(duracion))} backgroundColor={FONDO_ETIQUETA}>
          <Text backgroundColor={FONDO_ETIQUETA} dimColor>
            {centrar(duracion, anchoDe(duracion))}
          </Text>
        </Box>
      )
    // TURBO, a la izquierda de la etiqueta del modo prueba, donde hay cola (decisión del propietario, 2026-10-29):
    // pide a Claude que ponga en curso las tareas que no necesitan al propietario (160). Fondo neutro y letra en
    // cian, en negrita: no se confunde con los fondos llenos de PRUEBA ni del nombre.
    const etiquetaTurbo =
      est.tipo !== 'sin-sf' ? (
        <Box marginRight={separa} flexShrink={0} width={caja(anchoDe('TURBO'))} backgroundColor={fondoFuera(FONDO_ETIQUETA)}>
          {enCaja(
            <Button key="turbo" label="TURBO" plain onPress={() => pedirTurbo($, est.peticiones)}>
              <Text color={COLOR_TURBO} weight="bold" backgroundColor={FONDO_ETIQUETA}>
                {rotulo('TURBO', anchoDe('TURBO'))}
              </Text>
            </Button>,
            COLOR_TURBO,
          )}
        </Box>
      ) : null

    // RELEASE, a la izquierda de TURBO, en todos los proyectos con SF (decisión del propietario, 2026-10-29). El primer
    // clic lee la versión (el último tag vX.Y.Z, también en la SF: decisión 226) y en su lugar
    // salen las siguientes: patch, minor y major, o, sin ninguna, «¿Primera versión?» con v0.1.0 y v1.0.0. Al elegir
    // una, pide confirmarla con otro clic. A los 5 s, o con un clic en otro botón, vuelve a ser RELEASE. Confirmada,
    // publica con git y sin Claude.
    const fuente = await read($, fuenteRelease)
    const enObservacion = est.peticiones.filter(p => p.estado === 'en-observacion').map(p => p.id)
    const abrirRelease = () => {
      turnoConfirmar++
      void versionActual($)
        .then(async f => {
          await update($, fuenteRelease, () => f)
          pedirConfirmar('release')
        })
        .catch(err => emergenteError($, `RELEASE: no se pudo leer la versión (${String(err)}).`))
    }
    const elegirVersion = (v: string) => () => {
      const marca = `release:${v}`
      if (aConfirmar !== marca) return pedirConfirmar(marca)
      turnoConfirmar++
      void update($, porConfirmar, () => null)
        .then(async () => {
          emergente($, `RELEASE: publicando v${v}…`)
          const r = await publicarVersion($, fuente!, v)
          emergenteRespuesta($, r)
          // Recién publicada, ACTUALIZAR la ofrece si lo instalado se ha quedado atrás.
          if (r.ok) await comprobarActualizacion($)
        })
        .catch(err => emergenteError($, `RELEASE: no se pudo publicar v${v} (${String(err)}).`))
    }
    // Con `w`, centrado en ese ancho; sin él (las versiones a elegir), con un espacio a cada lado.
    const textoRelease = (t: string, w = t.length + 2) => (
      <Text color={COLOR_RELEASE} weight="bold" backgroundColor={FONDO_ETIQUETA}>
        {rotulo(t, w)}
      </Text>
    )
    const elegida = aConfirmar?.startsWith('release:') && fuente ? aConfirmar.slice('release:'.length) : null
    const etiquetaRelease =
      est.tipo === 'sin-sf' ? null : elegida ? (
        <Box marginRight={separa} flexShrink={0} width={caja(anchoDe(`¿Publicar v${elegida}? sí`))} backgroundColor={fondoFuera(FONDO_ETIQUETA)}>
          {enCaja(
            <Button key={`release-v:${elegida}`} label={`¿Publicar v${elegida}? sí`} plain onPress={elegirVersion(elegida)}>
              {textoRelease(`¿Publicar v${elegida}? sí`, anchoDe(`¿Publicar v${elegida}? sí`))}
            </Button>,
            COLOR_RELEASE,
          )}
        </Box>
      ) : aConfirmar === 'release' && fuente ? (
        <Box flexDirection="row" marginRight={separa} flexShrink={0}>
          {fuente.actual === null && <Text dimColor>{'¿Primera versión? '}</Text>}
          {siguientesVersiones(fuente.actual).map(v => (
            <Box marginRight={separa} flexShrink={0}>
              {enCaja(
                <Button key={`release-v:${v}`} label={`v${v}`} plain onPress={elegirVersion(v)}>
                  {textoRelease(`v${v}`)}
                </Button>,
                COLOR_RELEASE,
              )}
            </Box>
          ))}
        </Box>
      ) : (
        <Box marginRight={separa} flexShrink={0} width={caja(anchoDe('RELEASE'))} backgroundColor={fondoFuera(FONDO_ETIQUETA)}>
          {enCaja(
            <Button key="release" label="RELEASE" plain onPress={abrirRelease}>
              {textoRelease('RELEASE', anchoDe('RELEASE'))}
            </Button>,
            COLOR_RELEASE,
          )}
        </Box>
      )
    // ACTUALIZAR, a la izquierda de todo, solo con una versión publicada mayor que la instalada de sf@softwarefactory
    // en algún scope que use el proyecto (decisión del propietario, 2026-10-29). El primer clic pide confirmarla; a
    // los 5 s, o con un clic en otro botón, vuelve. Confirmada, `claude plugin update` en cada scope, sin Claude.
    // REFRESCAR, en su sitio, cuando lo instalado está al día y la sesión corre una versión más vieja: confirmado,
    // recarga el plugin (decisión 177).
    const nueva = await read($, actualizacion)
    const refresco = nueva !== null && esRefresco(nueva)
    const boton = refresco ? 'refrescar' : 'actualizar'
    const pulsarActualizar = () => {
      if (!nueva) return
      if (aConfirmar !== boton) return pedirConfirmar(boton)
      turnoConfirmar++
      void update($, porConfirmar, () => null)
        .then(async () => {
          emergente($, refresco ? `REFRESCAR: recargando sf v${nueva.version}…` : `ACTUALIZAR: actualizando a v${nueva.version}…`)
          emergenteRespuesta($, await actualizarPlugin($, nueva))
        })
        .catch(err =>
          emergenteError($, 
            refresco
              ? `REFRESCAR: no se pudo recargar sf v${nueva.version} (${String(err)}).`
              : `ACTUALIZAR: no se pudo actualizar a v${nueva.version} (${String(err)}).`,
          ),
        )
    }
    const textoBoton = refresco
      ? aConfirmar === boton ? `¿Refrescar a v${nueva.version}? sí` : 'REFRESCAR'
      : aConfirmar === boton ? `¿Actualizar a v${nueva?.version ?? ''}? sí` : 'ACTUALIZAR'
    const etiquetaActualizar =
      est.tipo === 'sin-sf' || !nueva ? null : (
        <Box marginRight={separa} flexShrink={0} width={caja(anchoDe(textoBoton))} backgroundColor={fondoFuera(FONDO_ETIQUETA)}>
          {enCaja(
            <Button key={boton} label={textoBoton} plain onPress={pulsarActualizar}>
              <Text color={COLOR_ACTUALIZAR} weight="bold" backgroundColor={FONDO_ETIQUETA}>
                {rotulo(textoBoton, anchoDe(textoBoton))}
              </Text>
            </Button>,
            COLOR_ACTUALIZAR,
          )}
        </Box>
      )
    // Con una versión por confirmar, los avisos, sin bloquear: las «Actualizar…» con pasos pendientes, cuyos documentos
    // saldrían desfasados (decisión 394), y las tareas que quedan en observación. Una línea cada uno.
    const sinActualizar = actualizarPendientes(est.peticiones)
    const avisosRelease = !elegida ? [] : [
      ...(sinActualizar.length ? [`${String(sinActualizar.length)} «Actualizar…» con pasos pendientes: ${sinActualizar.join(', ')}`] : []),
      ...(enObservacion.length ? [`${String(enObservacion.length)} en observación: ${enObservacion.join(', ')}`] : []),
    ]

    // El proyecto se incorporó con una SF anterior: se dice y cómo ponerlo al día (decisión del propietario, 2026-10-28).
    // O, al día de versión, si su CLAUDE.md aún importa la copia .sf/claude-sf.md de las reglas, que ya entrega el mod
    // (decisión 187): el mismo remedio.
    const avisoVersion = atrasada(est)
      ? `incorporado con la SF ${est.versionSf}; va por la ${est.versionPlugin}: pide a Claude «pon el proyecto al día con la SF»`
      : est.tipo === 'proyecto' && est.importaCopia
        ? 'su CLAUDE.md importa la copia vieja de las reglas (.sf/claude-sf.md): pide a Claude «pon el proyecto al día con la SF»'
        : null
    // La sesión corre una SF más vieja que la instalada: se dice también en los avisos, que se ven aunque la cabecera,
    // con REFRESCAR, esté en su turno de avisos (decisión 177).
    const avisoRecarga = est.tipo === 'sin-sf' ? null : avisoRefresco(nueva)
    const avisos = [est.error, est.aviso, est.errorPeticiones, ...(est.avisosConfiguracion ?? []), avisoRecarga, avisoVersion].filter((x): x is string => x !== null)
    // Con avisos, se turnan con la cabecera en sus filas, unos 5 s cada uno (decisión 164). Mientras un botón de la
    // cabecera espera su segundo clic, la cabecera se queda: los botones no se mueven.
    conAvisos = avisos.length > 0
    const enBotonCabecera = aConfirmar === 'actualizar' || aConfirmar === 'refrescar' || (aConfirmar?.startsWith('release') ?? false) || aConfirmar === MARCA_SUBIR
    const turno = await read($, turnoAvisos)
    const verAvisos = conAvisos && !enBotonCabecera && turno % 2 === 1
    // Con varios, uno por turno blanco, en ciclo (petición del propietario, 2026-11-01).
    const avisoDelTurno = avisos[Math.floor(turno / 2) % Math.max(1, avisos.length)] ?? ''
    // Y el fondo, blanco y gris claro, un turno blanco cada uno: se nota que cambia; con uno solo, siempre blanco.
    const fondoAviso = avisos.length > 1 && Math.floor(turno / 2) % 2 === 1 ? FONDO_AVISO_ALTERNO : FONDO_AVISO
    // Modo prueba, solo en la SF y con el catálogo local registrado: «PRUEBA» en naranja si el panel viene de la
    // copia de trabajo; «prueba» atenuada si viene del publicado. Un clic cambia los ajustes; /reload-plugins aplica.
    const mp = await read($, prueba)
    const activo = await desdeCopia($)
    const etiquetaPrueba =
      enFuente && (mp.disponible || activo) ? (
        <Box marginRight={separa} flexShrink={0} width={caja(anchoDe('PRUEBA'))} backgroundColor={fondoFuera(activo ? COLOR_PRUEBA : undefined)}>
          {enCaja(
          <Button
            key="modo-prueba"
            label={activo ? 'PRUEBA' : 'prueba'}
            plain
            onPress={() => void cambiarPrueba($, !activo).catch(() => undefined)}
          >
            {activo ? (
              <Text color="#000000" backgroundColor={COLOR_PRUEBA}>
                {rotulo('PRUEBA', anchoDe('PRUEBA'))}
              </Text>
            ) : (
              <Text>
                {' '.repeat(huecos(6, anchoDe('prueba'))[0])}
                <Text dimColor underline>
                  prueba
                </Text>
                {' '.repeat(huecos(6, anchoDe('prueba'))[1])}
              </Text>
            )}
          </Button>,
          activo ? COLOR_PRUEBA : undefined,
          )}
        </Box>
      ) : null
    const avisoPrueba =
      enFuente && activo !== mp.pedido && (mp.disponible || activo) ? (
        <Text color={COLOR_PRUEBA}>
          /reload-plugins para {mp.pedido ? 'entrar en el' : 'salir del'} modo prueba
        </Text>
      ) : null
    // Arriba del todo, tras el proyecto, la tarea en la que se trabaja; con varias en curso, cuántas más hay.
    const enCurso = enCursoRecientes(est)
    const tarea = tareaPrincipal(est)
    // En dorado en todos los proyectos (decisión del propietario, 2026-11-25, tarea 383): el amarillo es de la SF. Antes,
    // azul (decisión 334) y, antes, amarillo (decisión del propietario, 2026-10-27).
    const colorTarea = colorEnCurso
    // Cada tarea en curso de arriba, en dorado y entera, en varias líneas si hace falta (decisión del propietario,
    // 2026-10-29; antes, solo la primera). Plegada, solo su título; con algo que desplegar, su número va subrayado y
    // un clic la despliega: debajo, su detalle, como en las secciones (decisión del propietario, 2026-10-31).
    const tareaArriba = (p: Peticion) => {
      const k = `arriba:${p.id}`
      // Arriba, también el menú de órdenes al desplegarla (decisión 168).
      const ordenes = menuOrdenes(p, 'arriba')
      const titulo = p.texto
      // Arriba, «Prueba» (cómo probarla y el OK de Claude, tarea 237), como en observación: la que se está mirando y
      // también las en curso, que el propietario prueba en su rama sin pasarlas a observación (tarea 266).
      const conPrueba = true
      const hayMas = hayDetalle(p, conPrueba, ordenes)
      const abiertaT = hayMas && abierta(k)
      // Lista para probar, en verde y no en dorado, número y título, mientras lo está; esperando al propietario, en
      // rojo. Si coinciden, el verde (tarea 383).
      const color = listaParaProbar(p) ? COLOR_LISTA : esperaAlPropietario(p) ? COLOR_ESPERA : colorTarea
      // El número y, a su derecha, el título, con sangría colgante (decisión del propietario, 2026-10-31).
      const linea = filaTitulo(
        <Text color={color} weight="regular">
          <Text backgroundColor={fondoNumero(p.id)} underline={hayMas}>
            {p.id}
          </Text>{' '}
        </Text>,
        columnaTitulo(p.id),
        <Text color={color} weight="regular">
          {conTipo(abiertaT ? p.texto : titulo, p.tipo, p)}
        </Text>,
        hayMas ? k : null,
        hueco(p.id),
      )
      return (
        <Box flexDirection="column">
          <Box flexDirection="row" alignItems="flex-start">
            <Box flexGrow={1} flexShrink={1} minWidth={grafica ? 0 : undefined}>
              {linea}
            </Box>
            {marcaSubagente(p, 'arriba')}
          </Box>
          {abiertaT && detalleTarea(p, 'arriba', conPrueba, columnaTitulo(p.id), ordenes)}
        </Box>
      )
    }
    const lineaTarea = tarea ? (
      <Box flexDirection="row" marginTop={1}>
        <Box flexDirection="column" flexShrink={1}>
          {/* Todo en dorado, número incluido, y sin negrita; las demás en curso, debajo, una línea cada una. */}
          {enCurso.length > 0 ? (
            enCurso.map(p => tareaArriba(p))
          ) : (
            <Text color={colorTarea} weight="regular">
              devslice {tarea}
            </Text>
          )}
        </Box>
      </Box>
    ) : (
      <Box marginTop={1}>
        <Text dimColor>▷ ninguna tarea en curso</Text>
      </Box>
    )
    // Con la web en caliente abierta (tarea 598), qué tareas se están viendo en ella y cuáles no, y por qué.
    const previa = previsualizacion()
    const dicePrevia = previa ? diceLaPrevia(previa) : null
    const lineaPrevia = dicePrevia ? (
      <Box flexDirection="column" marginTop={1}>
        <Text>Web en caliente: {dicePrevia.seVe}</Text>
        {dicePrevia.noSeVe ? <Text color="warning">Fuera: {dicePrevia.noSeVe}</Text> : null}
        {dicePrevia.ahora ? <Text dimColor>{dicePrevia.ahora}</Text> : null}
      </Box>
    ) : null
    // Un solo bloque, con su fondo y sin rótulo (282), en el orden del ciclo de las tareas (decisión del propietario,
    // 2026-10-28): Pendientes, En observación y Cerradas; Propuestas, la última (decisión 197). Sin propuestas.md, sin
    // Propuestas.
    // En una superficie gráfica, un hueco de una celda apenas se ve (tarea 356): los bloques con fondo llevan además un
    // contorno tenue (CONTORNO_BLOQUE) y los apartados, más aire entre ellos (HUECO_APARTADOS, HUECO_SECCIONES).
    const bloqueTareas = (
      <Box flexDirection="column" backgroundColor={FONDO_BLOQUE} paddingBottom={1} {...(grafica ? CONTORNO_BLOQUE : {})}>
        <Box flexDirection="column" gap={grafica ? HUECO_SECCIONES : 1}>
          {[secPeticiones, secObservacion, secHecho, secDocumentos, secPropuestas]}
        </Box>
      </Box>
    )
    // La rama activa de la carpeta del proyecto, sola en la tercera fila de la cabecera, a la izquierda (tarea 260; antes,
    // a la derecha de la segunda): fondo neutro; en el
    // dorado de la tarea si es la rama de una tarea en curso o en observación; en una cabeza separada, el commit corto
    // (decisión del propietario, 2026-10-29).
    // develop con commits sin subir a su remoto (tarea 355): «develop ↑N», con la cifra en verde. El primer clic avisa
    // de que lo subido se ve al momento si el repositorio es público y pide confirmarlo en la propia etiqueta; el
    // segundo sube develop sin Claude (cola.py subir, con la revisión de lo que sale) y avisa del resultado.
    const etiquetaDevelop = (remoto: string, n: number, libre: number) => {
      const confirmando = aConfirmar === MARCA_SUBIR
      const commits = `${String(n)} ${n === 1 ? 'commit' : 'commits'}`
      const t = confirmando ? `¿Subir ${String(n)} a ${remoto}? sí` : `develop ↑${String(n)}`
      const pulsar = () => {
        if (subiendoDevelop) return
        if (!confirmando) {
          emergente($, `develop: ${commits} sin subir a ${remoto}. Si el repositorio es público, lo subido se ve al momento. Pulsa otra vez para subirlo.`, false)
          return pedirConfirmar(MARCA_SUBIR)
        }
        turnoConfirmar++
        subiendoDevelop = true
        void update($, porConfirmar, () => null)
          .then(async () => {
            emergente($, `develop: subiendo ${commits} a ${remoto}…`, false)
            emergenteRespuesta($, await subirDevelop($))
          })
          .catch(err => emergenteError($, `develop: no se pudo subir a ${remoto} (${String(err)}).`))
          .finally(() => {
            subiendoDevelop = false
          })
      }
      return (
        <Box flexDirection="row" flexShrink={1} minWidth={grafica ? 0 : undefined}>
          {enCaja(
            <Button key="subir-develop" label={t} plain onPress={pulsar}>
              {confirmando ? (
                <Text color={COLOR_SUBIR} weight="bold" backgroundColor={FONDO_ETIQUETA} wrap="truncate-end">
                  {grafica ? recortar(t, Math.max(6, libre)) : ` ${recortar(t, Math.max(6, libre))} `}
                </Text>
              ) : (
                <Text backgroundColor={FONDO_ETIQUETA} wrap="truncate-end">
                  <Text dimColor>{grafica ? 'develop ' : ' develop '}</Text>
                  <Text color={COLOR_SUBIR} weight="bold">{`↑${String(n)}`}</Text>
                  {grafica ? '' : ' '}
                </Text>
              )}
            </Button>,
            COLOR_SUBIR,
          )}
        </Box>
      )
    }
    const ramaCabecera = () => {
      const r = est.rama
      if (!r) return null
      const deTarea = !r.separada && est.peticiones.some(p => p.rama === r.nombre && (p.estado === 'en-curso' || p.estado === 'en-observacion'))
      // A la izquierda, bajo la duración (petición del propietario, 2026-11-01): se recorta solo si no cabe en la fila, contando el
      // espacio de cada lado de la etiqueta.
      const libre = ancho - 2
      // develop, con commits sin subir: «develop ↑2», y un clic, confirmado, la sube (tarea 355).
      const subir = r.nombre === 'develop' && !r.separada ? (est.develop ?? null) : null
      if (subir && subir.porSubir > 0) return etiquetaDevelop(subir.remoto, subir.porSubir, libre)
      const nombre = recortar(r.separada ? `(${r.nombre})` : r.nombre, Math.max(6, libre))
      return (
        <Box flexDirection="row" flexShrink={1}>
          {/* Etiqueta con el estilo de la de los prompts (decisión del propietario, 2026-10-29): fondo neutro; la letra,
              en el dorado de la tarea si es la rama de una tarea (el del tema oscuro: el fondo gris es el mismo en los dos
              temas), y si no, atenuada. */}
          <Text color={deTarea ? COLOR_TAREA : undefined} dimColor={!deTarea} backgroundColor={FONDO_ETIQUETA} wrap="truncate-end">
            {` ${nombre} `}
          </Text>
        </Box>
      )
    }
    // Bajo la cabecera, el cuerpo: sube las filas desplazadas sin cambiar su alto y recorta lo que queda encima.
    // Las filas subidas valen con la misma lista de tareas: si cambia, o el panel se vuelve a abrir, o cabe entero, el
    // cuerpo vuelve arriba. Lo que queda fuera de la vista se marca sobre la primera fila y la última que se ven, sin
    // mover nada: arriba, «▲ N filas más», un botón que vuelve arriba; abajo, «▼ N filas más» (tarea 406).
    // Todo esto, en el terminal: en una superficie gráfica, el cuerpo no sube y la app desplaza el panel entero con su
    // propia barra, cabecera incluida (tarea 429).
    const vistaDelPanel = await read($, vistaPanel)
    const ventana = (e.props as { scroll?: { bodyRows?: number } }).scroll?.bodyRows ?? null
    const firmaDeLista = firmaLista(est.peticiones)
    const volverArriba = () => void update($, vistaPanel, v => ({ ...v, filas: 0 })).catch(() => undefined)
    const marcaFuera = (key: string, t: string, top: number, pulsar?: () => void) => (
      <Box key={key} position="absolute" top={top} left={0} flexDirection="row">
        {pulsar ? (
          <Button key={`${key}:boton`} label={t.trim()} plain onPress={pulsar}>
            <Text backgroundColor={FONDO_ETIQUETA}>{t}</Text>
          </Button>
        ) : (
          <Text backgroundColor={FONDO_ETIQUETA} dimColor>
            {t}
          </Text>
        )}
      </Box>
    )
    const filasMas = (n: number) => `${String(n)} ${n === 1 ? 'fila' : 'filas'} más`
    const cuerpo = (...hijos: RenderChildren[]) => {
      const estructura = firmaEstructura(hijos)
      listaDibujada = firmaDeLista
      estructuraDibujada = estructura
      // En una superficie gráfica, el cuerpo no sube ni se marca: la ventana es de la app (tarea 429).
      const { filas, abajo, medida } = grafica ? { filas: 0, abajo: 0, medida: true } : vistaCuerpo(vistaDelPanel, firmaDeLista, estructura, ventana)
      // Sin medida de este cuerpo, o con la ventana del motor movida (que lleva la cabecera consigo), se le pide llevarla
      // arriba: su scroll trae el alto del árbol, y con él, si hay algo abajo, y la devuelve a su sitio.
      const movida = (e.props as { scroll?: { offset?: number } }).scroll?.offset ?? 0
      const pedir = `${firmaDeLista}|${estructura}|${String(ventana)}|${String(movida)}`
      if (pedirArriba(grafica, medida, movida, ventana) && medidaPedida !== pedir) {
        medidaPedida = pedir
        void Promise.resolve()
          .then(() => $.ui.scroll({ in: PANEL, to: 'start' }))
          .catch(() => undefined)
      }
      // Abajo, sobre la última fila que se ve: en el terminal, donde la cabecera tiene alto fijo.
      const ultima = ventana !== null && !grafica ? ventana - altoCabecera - 1 : null
      return (
        <Box flexDirection="column" overflow="hidden">
          <Box flexDirection="column" gap={grafica ? HUECO_APARTADOS : 1} position="relative" top={filas > 0 ? -filas : 0}>
            {hijos}
          </Box>
          {filas > 0 ? marcaFuera('mas-arriba', ` ▲ ${filasMas(filas)} · arriba `, 0, volverArriba) : null}
          {abajo > 0 && ultima !== null && ultima > 0 ? marcaFuera('mas-abajo', ` ▼ ${filasMas(abajo)} `, ultima) : null}
        </Box>
      )
    }
    // La etiqueta de la derecha: «SF» y la versión del plugin que corre, en todos los proyectos, también sin SF
    // (decisión del propietario, 2026-10-30); sin versión legible, «SF» a secas.
    const etiquetaSf = est.versionPlugin ? `SF ${est.versionPlugin}` : 'SF'
    const avisarComprobacion = () =>
      void (async () => emergente($, avisoComprobacion(await read($, comprobadaEn), await $.clock.now()), false))().catch(() => undefined)
    // La cabecera, de alto fijo: sus dos filas, la de la rama si la hay y la de relleno de abajo. Con avisos, en su
    // turno, los avisos, en un bloque blanco de dos filas (decisión 164), con el mismo alto.
    const filaRama = ramaCabecera()
    const altoCabecera = ALTO_CABECERA + (filaRama ? 1 : 0)
    const cabecera = () =>
      verAvisos && grafica ? (
        // En una superficie gráfica, el aviso como texto, que conserva su color (el botón nativo no lo pinta, y sobre el
        // fondo blanco no se leería), y a su derecha «×», que los quita hasta su siguiente turno (tarea 337).
        <Box flexDirection="row" flexShrink={0} backgroundColor={fondoAviso} paddingX={1} paddingTop="xs" marginBottom={1}>
          <Box flexDirection="column" flexGrow={1} flexShrink={1} minWidth={0}>
            {lineasAviso(avisoDelTurno, Math.max(8, ancho - 6)).map(l => (
              <Text color={COLOR_AVISO} wrap="truncate-end">
                {l}
              </Text>
            ))}
          </Box>
          {enCaja(
            <Button key="aviso:0" label="×" plain onPress={() => void quitarAvisos($).catch(() => undefined)}>
              ×
            </Button>,
            COLOR_AVISO,
          )}
        </Box>
      ) : verAvisos ? (
        // El bloque blanco, en las dos primeras filas; las demás, vacías, con el fondo del panel: la cabecera no cambia
        // de alto (petición del propietario, 2026-11-01). Un clic en un aviso los quita hasta su siguiente turno.
        <Box flexDirection="column" height={altoCabecera} flexShrink={0}>
          <Box flexDirection="column" height={ALTO_AVISOS} flexShrink={0} overflow="hidden" backgroundColor={fondoAviso} paddingX={1}>
            {lineasAviso(avisoDelTurno, Math.max(8, ancho - 3)).map((l, i) => (
              <Button key={`aviso:${String(i)}`} plain onPress={() => void quitarAvisos($).catch(() => undefined)}>
                <Text color={COLOR_AVISO} wrap="truncate-end">
                  {l}
                </Text>
              </Button>
            ))}
          </Box>
        </Box>
      ) : (
      <Box flexDirection="column" height={grafica ? undefined : altoCabecera} flexShrink={0} rowGap={grafica ? 'xs' : undefined} paddingTop={grafica ? 'xs' : undefined} paddingBottom={grafica ? HUECO_APARTADOS : undefined}>
        {/* Dos filas (decisión del propietario, 2026-10-29) y la de la rama (tarea 260). La primera: ACTUALIZAR, RELEASE, TURBO y el modo prueba a la
            izquierda y, a la derecha, la etiqueta de la SF con los colores de la etiqueta de la sesión (fondo del color
            de /color y letra negra); sin color, atenuada como los rótulos de los bloques. */}
        {/* En una superficie gráfica, las etiquetas de la izquierda se parten en su propia caja, que encoge, y la de la SF
            queda siempre a la vista, a la derecha: en una fila que se parte, se salía por el borde (tarea 337). */}
        <Box flexDirection="row" flexWrap={grafica ? 'nowrap' : undefined} minWidth={grafica ? 0 : undefined}>
          {grafica ? (
            <Box flexDirection="row" flexWrap="wrap" rowGap="xs" flexGrow={1} flexShrink={1} minWidth={0}>
              {etiquetaActualizar}
              {etiquetaRelease}
              {etiquetaTurbo}
              {etiquetaPrueba}
            </Box>
          ) : (
            [etiquetaActualizar, etiquetaRelease, etiquetaTurbo, etiquetaPrueba, <Box flexGrow={1} />]
          )}
          {/* Al pulsarla, cuánto falta para la próxima comprobación de versión (tarea 238). */}
          {grafica ? (
            enCaja(
              <Button key="version-sf" label={etiquetaSf} plain onPress={avisarComprobacion}>
                {etiquetaSf}
              </Button>,
              est.color ? RGB[est.color as (typeof COLORES)[number]] : undefined,
              est.color ? RGB[est.color as (typeof COLORES)[number]] : undefined,
            )
          ) : est.color ? (
            <Box backgroundColor={RGB[est.color as (typeof COLORES)[number]]} width={caja(anchoDe(etiquetaSf))} flexShrink={0}>
              <Button key="version-sf" plain onPress={avisarComprobacion}>
                <Text color="#000000">{centrar(etiquetaSf, anchoDe(etiquetaSf))}</Text>
              </Button>
            </Box>
          ) : (
            <Box flexShrink={0} width={caja(anchoDe(etiquetaSf))}>
              <Button key="version-sf" plain onPress={avisarComprobacion}>
                <Text dimColor>{centrar(etiquetaSf, anchoDe(etiquetaSf))}</Text>
              </Button>
            </Box>
          )}
        </Box>
        {/* La segunda: la duración y los prompts, a la izquierda. */}
        <Box flexDirection="row">
          <Box flexDirection="row" flexGrow={1} flexShrink={0} flexWrap={grafica ? 'wrap' : undefined} rowGap={grafica ? 'xs' : undefined}>
            {etiquetaDuracion}
            {marcador}
          </Box>
        </Box>
        {/* La tercera, si hay rama: la rama sola, a la izquierda, bajo la duración. */}
        {filaRama && <Box flexDirection="row">{filaRama}</Box>}
        {/* En la fila de relleno, con una versión por confirmar, las «Actualizar…» pendientes y las que quedan en observación, sin bloquear. */}
        {avisosRelease.map(aviso => (
          <Box backgroundColor={FONDO_AVISO} paddingX={1}>
            <Text color={COLOR_AVISO} wrap="truncate-end">
              ⚠ {aviso}
            </Text>
          </Box>
        ))}
      </Box>
      )
    // Lo que va bajo la cabecera y sube con el scroll: el aviso de prueba y la tarea en curso con sus pasos (decisión
    // del propietario, 2026-10-29). Los avisos van en la cabecera (decisión 164). La línea gris del proyecto (versión
    // de la SF, fase y devslice; «sin SF» sin SF), de momento, no sale aquí: solo en la caja sobre el prompt
    // (decisión 166).
    // Sin pantalla completa, arriba del todo: los botones no responden (tarea 264).
    const avisoPantalla = sinPantallaCompleta(e) ? (
      <Box backgroundColor={FONDO_AVISO} paddingX={1}>
        <Text color={COLOR_AVISO}>⚠ {AVISO_PANTALLA}</Text>
      </Box>
    ) : null
    // Con la incorporación a medias, tampoco las tareas en curso de arriba: la caja las sustituye (tarea 493).
    const bajoCabecera = () => {
      const lineaArriba = inc && !terminada(inc) ? null : lineaTarea
      return avisoPantalla || avisoPrueba || lineaArriba || lineaPrevia ? (
        <Box flexDirection="column">
          {avisoPantalla}
          {avisoPrueba}
          {lineaArriba}
          {lineaPrevia}
        </Box>
      ) : null
    }

    // Una columna libre a la derecha: un espaciador de una columna junto al contenido, que no depende de que el motor
    // respete el ancho o el margen de la caja raíz (decisión del propietario, 2026-10-30).
    const conMargen = (contenido: RenderChildren) => (
      <Box flexDirection="row">
        <Box flexDirection="column" flexGrow={1} flexShrink={1} minWidth={grafica ? 0 : undefined}>
          {contenido}
        </Box>
        <Box width={1} flexShrink={0} />
      </Box>
    )
    // La incorporación en marcha (tarea 333): sus pasos, numerados, con la respuesta de cada uno; el actual, resaltado en
    // el amarillo de la marca y negrita, como la cabecera de la lista; los que faltan, atenuados. Se ven todos si caben en el
    // alto del panel; si no, se pliegan los mínimos (pasosQueCaben), y ▲ y ▼ mueven la ventana, que vuelve a seguir al
    // actual en cuanto Claude pasa de paso. Sale bajo la bienvenida sin SF y, con SF (al actualizar, o
    // tras aplicar), arriba del cuerpo. Terminada y con el panel operativo, no se pinta: el panel normal sale en cuanto
    // Claude anota el último paso, sin esperar al turno siguiente, que es cuando el mod borra el progreso (tarea 443, a
    // petición del propietario). Sin panel operativo (simulada, o un diagnóstico sin SF), sigue, con «Hecho».
    const inc = est.incorporacion && !(est.tipo !== 'sin-sf' && terminada(est.incorporacion)) ? est.incorporacion : null
    const vista = inc ? await read($, vistaIncorporacion) : null
    const continuarIncorporacion = () => pedirIncorporar($, ORDEN_CONTINUAR)
    // Abandonar lo borra todo, sin guardar lo respondido (decisión 286).
    const abandonarIncorporacion = () => {
      void borrarIncorporacion($, { guardar: false })
        .then(() => refrescar($))
        .catch(err => emergenteError($, `No se pudo abandonar la incorporación: ${String(err)}`))
    }
    // Un botón de la incorporación sin fila propia, en su caja (enCaja, que en una superficie gráfica le da el fondo):
    // el principal, lleno del ámbar oscuro de la marca; el secundario, discreto, lleno de un ámbar apagado (tareas 356 y 367).
    const botonIncorporacion = (key: string, etiqueta: string, principal: boolean, pulsar: () => void) =>
      enCaja(
        <Button key={key} label={etiqueta.trim()} plain onPress={pulsar}>
          {principal ? (
            <Text backgroundColor={COLOR_MARCA} color={LETRA_MARCA} weight="bold">
              {etiqueta}
            </Text>
          ) : (
            <Text color={COLOR_MARCA_CLARO} weight="regular">
              {etiqueta}
            </Text>
          )}
        </Button>,
        principal ? COLOR_MARCA : COLOR_MARCA_CLARO,
        principal ? RELLENO_MARCA : undefined,
      )
    // Un botón de la incorporación, centrado en su fila: en el terminal, con espacios (su ancho, el del panel menos el
    // relleno); en una superficie gráfica, con la caja (tarea 333). En una superficie gráfica, la pastilla es la caja: el
    // botón nativo no pinta el fondo de su texto (tarea 337).
    const botonCentrado = (key: string, etiqueta: string, principal: boolean, pulsar: () => void) => (
      <Box key={`${key}:fila`} flexDirection="row" justifyContent={grafica ? 'center' : undefined}>
        {!grafica && <Text>{' '.repeat(sangriaOrden(etiqueta, ancho - 2))}</Text>}
        {botonIncorporacion(key, etiqueta, principal, pulsar)}
      </Box>
    )
    // `encima`: las filas del panel que ocupa lo que va sobre la lista (la bienvenida, sin SF).
    const listaIncorporacion = (encima = 0) => {
      if (!inc) return null
      const n = inc.pasos.length
      const columna = String(n).length + 2
      // Filas para los pasos: las del cuerpo, menos la cabecera del panel, lo de encima y lo fijo del bloque (relleno,
      // cabecera de la lista con su hueco y, en pausa, los dos botones con sus huecos).
      const cuerpoFilas = (e.props as { scroll?: { bodyRows?: number } }).scroll?.bodyRows
      // Terminada y sin panel operativo (simulada, o un diagnóstico sin SF): se queda, con un botón que la cierra; abandonar
      // no tiene sentido en algo terminado (tarea 333, a petición del propietario).
      const hecha = terminada(inc)
      const cerrable = !inc.pausa && hecha && est.tipo === 'sin-sf'
      const filas = typeof cuerpoFilas === 'number' ? cuerpoFilas - altoCabecera - encima - 4 - (inc.pausa ? 4 : cerrable ? 2 : 0) : null
      const anchoTexto = Math.max(8, ancho - 2 - columna)
      const alto = (p: Paso) => 1 + (p.respuesta ? Math.max(1, Math.ceil(p.respuesta.length / anchoTexto)) : 0)
      const visibles = pasosQueCaben(inc, vista, filas, alto)
      const desde = desdeIncorporacion(inc, vista, visibles)
      const hasta = Math.min(n, desde + visibles)
      const mover = (a: number) => () =>
        void update($, vistaIncorporacion, () => ({ desde: Math.min(Math.max(0, a), Math.max(0, n - visibles)), actual: inc.actual })).catch(() => undefined)
      const hechos = inc.pasos.filter(p => p.respuesta).length
      return (
        <Box key="incorporacion" flexDirection="column" backgroundColor={FONDO_BLOQUE} paddingX={1} paddingY={1} {...(grafica ? CONTORNO_BLOQUE : {})}>
          {/* La cabecera, en la línea de la marca (tarea 333, a petición del propietario): «INCORPORACIÓN» en el amarillo de
              la marca y negrita; el estado como etiqueta, letra negra en negrita sobre amarillo (En curso) o amarillo pálido (En
              pausa); y la cuenta, discreta. Sin paso actual (Claude aún no ha empezado o ya ha terminado), sin etiqueta. */}
          <Box key="incorporacion:cabecera" flexDirection="row" flexWrap={grafica ? 'wrap' : undefined} marginBottom={1}>
            <Text color={COLOR_MARCA} weight="bold">
              INCORPORACIÓN
            </Text>
            {(inc.pausa || inc.actual > 0 || hecha) && (
              <Box marginLeft={1} flexShrink={0}>
                <Text backgroundColor={inc.pausa ? COLOR_MARCA_CLARO : COLOR_MARCA} color={LETRA_MARCA} weight="bold">
                  {inc.recarga ? ' Recargando la SF ' : inc.pausa ? ' En pausa ' : hecha ? ' Terminada ' : ' En curso '}
                </Text>
              </Box>
            )}
            <Box marginLeft={1} flexShrink={1}>
              <Text dimColor wrap="truncate-end">
                {inc.pausa || inc.actual > 0 ? `paso ${String(inc.actual)} de ${String(n)}` : `${String(hechos)} de ${String(n)} pasos`}
              </Text>
            </Box>
          </Box>
          {desde > 0 && (
            <Button key="incorporacion:arriba" plain onPress={mover(desde - Math.max(1, visibles - 1))}>
              <Text dimColor>{`▲ ${String(desde)} ${desde === 1 ? 'paso' : 'pasos'} antes`}</Text>
            </Button>
          )}
          {/* Cada paso: el número arriba, alineado con el título; los hechos, con «✓» verde tras el título (tarea 356). En
              una superficie gráfica, además, aire entre pasos y la respuesta sangrada bajo su título, sin atenuar: sobre
              el fondo gris del bloque, el gris atenuado apenas se leía. */}
          <Box key="incorporacion:pasos" flexDirection="column" rowGap={grafica ? 'sm' : undefined}>
            {inc.pasos.slice(desde, hasta).map((p, j) => {
              const i = desde + j + 1
              const actual = i === inc.actual && !inc.pausa
              const falta = inc.pausa || (!actual && !p.respuesta)
              const hecho = !actual && Boolean(p.respuesta)
              return (
                <Box key={`incorporacion:${String(i)}`} flexDirection="row" alignItems="flex-start">
                  <Box width={columna} flexShrink={0}>
                    <Text color={actual ? COLOR_MARCA : hecho ? 'success' : undefined} weight={actual ? 'bold' : undefined} dimColor={falta}>
                      {`${String(i)}.`}
                    </Text>
                  </Box>
                  <Box flexDirection="column" flexShrink={1} flexGrow={1} minWidth={grafica ? 0 : undefined}>
                    <Box key={`incorporacion:${String(i)}:titulo`} flexDirection="row">
                      <Text color={actual ? COLOR_MARCA : undefined} weight={actual ? 'bold' : undefined} dimColor={falta}>
                        {actual ? `${p.nombre} ◂` : p.nombre}
                      </Text>
                      {hecho && <Text color="success">{' ✓'}</Text>}
                    </Box>
                    {p.respuesta && (
                      <Box paddingLeft={grafica ? 2 : undefined}>
                        <Text color={actual ? COLOR_MARCA_CLARO : grafica ? TEXTO_RESPUESTA : undefined} dimColor={!actual && !grafica}>
                          {p.respuesta}
                        </Text>
                      </Box>
                    )}
                  </Box>
                </Box>
              )
            })}
          </Box>
          {hasta < n && (
            <Button key="incorporacion:abajo" plain onPress={mover(desde + Math.max(1, visibles - 1))}>
              <Text dimColor>{`▼ ${String(n - hasta)} ${n - hasta === 1 ? 'paso' : 'pasos'} más`}</Text>
            </Button>
          )}
          {/* En pausa (decisión 258): seguir, pasándoselo a Claude, o abandonar, sin Claude. Centrados como la orden de la
              bienvenida y separados por una línea (tarea 333, a petición del propietario): Continuar, el principal, como
              aquella, fondo amarillo de la marca y letra negra en negrita; Abandonar, secundario, en el amarillo pálido,
              sin fondo. En el terminal se centran con espacios; en una superficie gráfica, con la caja. */}
          {inc.pausa && grafica && (
            // En una superficie gráfica, lado a lado y con el mismo estilo, una caja llena: Continuar, del ámbar oscuro de la
            // marca; Abandonar, más discreta, de un ámbar apagado. Si no caben
            // en una fila, se parten en dos, centradas (tarea 356).
            <Box key="incorporacion:botones" flexDirection="row" flexWrap="wrap" justifyContent="center" columnGap="sm" rowGap="xs" marginTop={1} minWidth={0}>
              {botonIncorporacion('incorporacion:continuar', ' Continuar incorporación a la SF ', true, continuarIncorporacion)}
              {botonIncorporacion('incorporacion:abandonar', ' Abandonar incorporación a la SF ', false, abandonarIncorporacion)}
            </Box>
          )}
          {inc.pausa && !grafica && (
            <Box flexDirection="column" marginTop={1}>
              {botonCentrado('incorporacion:continuar', ' Continuar incorporación a la SF ', true, continuarIncorporacion)}
              <Box marginTop={1} flexDirection="column">
                {botonCentrado('incorporacion:abandonar', ' Abandonar incorporación a la SF ', false, abandonarIncorporacion)}
              </Box>
            </Box>
          )}
          {/* Terminada sin panel operativo: un solo botón, el principal, que quita la lista y devuelve la bienvenida. */}
          {cerrable && (
            <Box flexDirection="column" marginTop={1}>
              {botonCentrado('incorporacion:cerrar', ' Hecho: cerrar la lista ', true, () => {
                void borrarIncorporacion($)
                  .then(() => refrescar($))
                  .catch(err => emergenteError($, `No se pudo cerrar la lista de la incorporación: ${String(err)}`))
              })}
            </Box>
          )}
        </Box>
      )
    }

    // Sin SF, la bienvenida (tarea 289): la marca, qué es la SF y qué escribir para empezar. Sin la línea de la tarea,
    // sin las secciones (vacías) y sin el aviso de la pantalla completa: aquí no hay botones que pulsar.
    if (est.tipo === 'sin-sf') {
      // Con una incorporación en marcha, sin la invitación a empezar: no compite con su lista ni con sus botones.
      const lineas = bienvenida(ancho, !inc)
      // La marca, siempre en el color de la SF, el amarillo (COLOR_MARCA), sin depender de la sesión (decisión 249, corregida).
      const marca = COLOR_MARCA
      // En una superficie gráfica, el logo va en SVG, centrado (los bloques ▄█▀ se descuadran en su fuente), y la orden, en
      // un solo botón centrado; en el terminal, como texto centrado con espacios (tarea 323).
      const tabla = $.ui.resolve(e)
      const Svg = grafica && 'Svg' in tabla ? tabla.Svg : null
      const primerLogo = lineas.findIndex(x => x.estilo === 'logo')
      const colorLogo = coloresLogo(await modoLogo($))
      const primeraOrden = lineas.findIndex(x => x.estilo === 'orden')
      // La pastilla de la orden es un botón: la pasa a Claude como si la escribiera el propietario (decisión 248).
      const incorporar = () => pedirIncorporar($, ORDEN_EMPEZAR)
      return conMargen(
        <Box flexDirection="column">
          {cabecera()}
          {cuerpo(
            avisoPrueba,
            <Box flexDirection="column">
              {lineas.map((x, i) =>
                x.estilo === 'logo' && Svg ? (
                  i === primerLogo ? (
                    <Box key="bienvenida:logo" flexDirection="row" justifyContent="center">
                      <Svg source={logoSvg()} alt="/SF" />
                    </Box>
                  ) : null
                ) : x.estilo === 'orden' && grafica ? (
                  i === primeraOrden ? (
                    <Box key="bienvenida:orden" flexDirection="row" justifyContent="center">
                      {/* La pastilla es la caja, en el ámbar oscuro de la marca: el botón nativo no pinta el fondo de su texto y su letra clara no se lee sobre el amarillo (tarea 337). */}
                      {enCaja(
                        <Button key="incorporar" label={ORDEN_EMPEZAR} plain onPress={incorporar}>
                          <Text backgroundColor={marca} color={LETRA_MARCA} weight="bold">
                            {` ${ORDEN_EMPEZAR} `}
                          </Text>
                        </Button>,
                        undefined,
                        RELLENO_MARCA,
                      )}
                    </Box>
                  ) : null
                ) : x.logo ? (
                  // En el terminal, el logo «/SF» con la barra en blanco roto y las letras en el amarillo de la SF (tarea 339, decisión 335).
                  <Box key={`bienvenida:${String(i)}`} flexDirection="row">
                    <Text>{' '.repeat(x.logo.sangria)}</Text>
                    {x.logo.barra ? <Text color={colorLogo.barra}>{x.logo.barra}</Text> : null}
                    <Text color={colorLogo.letras}>{x.logo.letras}</Text>
                  </Box>
                ) : x.estilo === 'orden' ? (
                  <Box key={`bienvenida:${String(i)}`} flexDirection="row">
                    <Text>{' '.repeat(sangriaOrden(x.texto, ancho))}</Text>
                    <Button key={`incorporar:${String(i)}`} plain onPress={incorporar}>
                      <Text backgroundColor={marca} color={LETRA_MARCA} weight="bold">
                        {x.texto}
                      </Text>
                    </Button>
                  </Box>
                ) : grafica ? (
                  // En una superficie gráfica, cada línea sin los espacios que la centran, centrada por su caja: con ellos, la
                  // app la toma por arte ASCII y la pinta en monoespaciada, y una línea partida sale desplazada. El nombre,
                  // sin espaciar las letras, en grande (tarea 337).
                  <Box key={`bienvenida:${String(i)}`} flexDirection="row" justifyContent="center" minWidth={0}>
                    <Text
                      color={x.estilo === 'logo' || x.estilo === 'nombre' ? marca : undefined}
                      weight={x.estilo === 'nombre' || x.estilo === 'normal' ? 'bold' : undefined}
                      size={x.estilo === 'nombre' ? 'heading' : undefined}
                      dimColor={x.estilo === 'tenue'}
                    >
                      {x.texto.trim() === '' ? ' ' : x.estilo === 'nombre' && x.texto.trim() === NOMBRE_ANCHO ? NOMBRE : x.texto.trim()}
                    </Text>
                  </Box>
                ) : (
                  <Text
                    key={`bienvenida:${String(i)}`}
                    color={x.estilo === 'logo' || x.estilo === 'nombre' ? marca : undefined}
                    weight={x.estilo === 'nombre' || x.estilo === 'normal' ? 'bold' : undefined}
                    dimColor={x.estilo === 'tenue'}
                    wrap="truncate-end"
                  >
                    {x.texto === '' ? ' ' : x.texto}
                  </Text>
                ),
              )}
            </Box>,
            listaIncorporacion(lineas.length),
          )}
        </Box>,
      )
    }

    // El mismo panel en todos los proyectos, la SF incluida, sin adaptaciones (decisión del propietario,
    // 2026-10-28): un solo bloque, sin rótulo (decisión 197).
    // Con una incorporación a medias, su caja en lugar de las tareas: el proyecto ya tiene .sf/proyecto.json desde
    // Aplicar, pero faltan CLAUDE.md, Pasar a sf/ y la Comprobación. El panel normal sale al terminarla (tareas 366 y 443).
    return conMargen(
      <Box flexDirection="column">
        {cabecera()}
        {cuerpo(listaIncorporacion(), bajoCabecera(), inc && !terminada(inc) ? null : bloqueTareas)}
      </Box>,
    )
  })
}
