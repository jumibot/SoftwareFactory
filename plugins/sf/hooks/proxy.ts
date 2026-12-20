import { CARPETA_COPIAS, CLI_PROXY } from './constantes'
import { encargarAClaude } from './avisos'
import type { Entrega } from './avisos'
import { abrirArchivo } from './cola'
import { sfApagada } from './latido'
import { normal } from './control'
import { absoluta, carpetaClaude, carpetaGit, claveIncorporacion, nombreCarpeta, raizSesion } from './lectura'
import { configuracion } from './configuracion'
import type { $ } from './lectura'
import { detectarPython } from './python'

// ── sf_proxy, el servidor local de la sesión (tarea 475, decisiones 416 y 417) ──
// Las páginas interactivas que genera la SF hablan con la sesión de Claude por tools/sf_proxy.py, un hijo del mod
// lanzado con $.process.spawn: escucha solo en 127.0.0.1, sirve la página registrada con un token nuevo en cada
// apertura y atiende sus peticiones numeradas. Es de esta sesión: lo que le llega va a su chat, y muere con ella.
// Se enciende al abrir la primera página interactiva (abrirPagina) y sigue hasta cerrar la sesión, un /clear o
// /sf_forzar_inactiva (pararProxy); /reload-plugins lo mata con el módulo, y la siguiente apertura lo levanta.
// Solo en la sesión que tiene la SF (decisión 193). El mod le habla por las rutas /_mod/ con la clave que el hijo
// escribe en su primera línea, que solo lee el mod; cada petición de una página llega como una línea, y el mod la
// pone en el chat como mensaje del propietario con el nombre de la página (encargarAClaude) y acusa dónde quedó.

// Los puertos de cada proyecto, por su clave de carpeta: se pide el mismo la vez siguiente (en $.store).
export const CLAVE_PUERTOS = 'sfProxyPuertos'
// Las páginas abiertas (tokens y últimos números), que sf_proxy manda tras cada cambio: un /reload-plugins lo mata, y el
// siguiente las recibe y escucha en el mismo puerto, así que las páginas abiertas reconectan solas. $.store es común a
// todas las sesiones y proyectos: se guardan por sesión y proyecto (clave «sesión|proyecto»), para que otra sesión no
// pise ni borre las de esta (tarea 548). La entrada antigua, una sola para todas, se pasa a su sitio al leerla.
export const CLAVE_PAGINAS = 'sfProxyPaginas'
type Guardadas = { sesion: string; clave: string; puerto?: number; instantanea: Record<string, unknown>; fecha?: number }
type PorSesion = Record<string, Guardadas>
// Lo guardado de una sesión que no se cerró con /clear (Claude cerrado, por ejemplo) se olvida pasado este plazo.
export const CADUCAN_PAGINAS = 7 * 24 * 3600_000
export const entradaPaginas = (sesion: string, clave: string) => `${sesion}|${clave}`

const esGuardadas = (v: unknown): v is Guardadas =>
  !!v && typeof v === 'object' && typeof (v as Guardadas).sesion === 'string' && typeof (v as Guardadas).clave === 'string' && !!(v as Guardadas).instantanea && typeof (v as Guardadas).instantanea === 'object'

// Lo guardado, por sesión y proyecto. La forma antigua (una sola entrada con sesion y clave) se convierte.
export function leerGuardadas(v: unknown): PorSesion {
  if (!v || typeof v !== 'object' || Array.isArray(v)) return {}
  if (esGuardadas(v)) return { [entradaPaginas(v.sesion, v.clave)]: v }
  const r: PorSesion = {}
  for (const [k, g] of Object.entries(v as Record<string, unknown>)) if (esGuardadas(g) && k === entradaPaginas(g.sesion, g.clave)) r[k] = g
  return r
}

async function guardadasDe($: $): Promise<PorSesion> {
  return leerGuardadas(await $.store.get(CLAVE_PAGINAS).catch(() => undefined))
}

// Cambia solo la entrada de esta sesión y proyecto (null la quita) y, de paso, olvida las caducadas.
// Las escrituras de este módulo van de una en una: leer, cambiar y escribir no se pisan entre sí.
let escrituras: Promise<void> = Promise.resolve()
function guardarPaginas($: $, sesion: string, clave: string, g: Guardadas | null): Promise<void> {
  const esta = escrituras.then(() => escribirPaginas($, sesion, clave, g))
  escrituras = esta.catch(() => undefined)
  return esta
}
async function escribirPaginas($: $, sesion: string, clave: string, g: Guardadas | null): Promise<void> {
  const ahora = await $.clock.now().catch(() => Date.now())
  const todas = await guardadasDe($)
  const k = entradaPaginas(sesion, clave)
  const r: PorSesion = {}
  for (const [x, v] of Object.entries(todas)) if (x !== k && !(typeof v.fecha === 'number' && ahora - v.fecha > CADUCAN_PAGINAS)) r[x] = v
  if (g) r[k] = { ...g, fecha: ahora }
  await $.store.set(CLAVE_PAGINAS, r)
}

// Lo guardado de esta sesión en este proyecto, o null.
async function paginasDeEstaSesion($: $, clave: string): Promise<Guardadas | null> {
  const sesion = await $.session.id().catch(() => '')
  if (!sesion) return null
  return (await guardadasDe($))[entradaPaginas(sesion, clave)] ?? null
}
// Lo que espera el mod a que el hijo diga que escucha.
export const ESPERA_PROXY = 10_000

type Vivo = { puerto: number; clave: string; cerrar: () => Promise<void> }
// Las líneas que escribe sf_proxy.py (su docstring tiene la lista).
export type LineaProxy =
  | { tipo: 'listo'; puerto: number; clave: string }
  | { tipo: 'peticion'; id: number; pagina: string; ruta: string; metodo: string; camino: string; n: number; tipoContenido?: string; cuerpo: string; aplicacion?: string }
  | { tipo: 'paginas'; paginas: unknown[] }
  | { tipo: 'previsualizacion'; previsualizacion: Previsualizacion | null }
  | { tipo: 'latido' | 'parado' }

// Qué enseña la web en caliente (tarea 598, decisión 609), como lo da previsualizacion.py: develop con las tareas en curso
// que tocan la web, las que se han quedado fuera y por qué, y las que cambian también la API.
export type EnLaWeb = { id: number; texto: string; retoques?: boolean; nota?: string; motivo?: string }
export type Previsualizacion = { estado: string; mensaje: string; tareas: EnLaWeb[]; fuera: EnLaWeb[]; api: { id: number; carpetas: string[] }[]; aviso?: string; deOtra?: boolean }
let previa: Previsualizacion | null = null
export const previsualizacion = () => (vivo ? previa : null)
const LISTAS = ['lista', 'ajena']

// En dos frases como mucho: qué se ve y qué no. `corta`, para el panel.
export function diceLaPrevia(p: Previsualizacion): { seVe: string; noSeVe: string; ahora: string } {
  return {
    seVe: `develop${p.tareas.length ? ` + ${p.tareas.map(t => t.id).join(', ')}` : ''}`,
    noSeVe: p.fuera.map(t => `la ${String(t.id)} ${t.motivo ?? 'no se ve'}`).join('; '),
    ahora: LISTAS.includes(p.estado) ? (p.aviso ?? '') : p.mensaje,
  }
}

// Del módulo: el hijo muere con él, así que tras /reload-plugins se empieza de cero.
let vivo: Vivo | null = null
let encendiendo: Promise<Vivo | null> | null = null
// Las peticiones ya en el chat que Claude aún no ha empezado (id → la primera línea de su mensaje), y las que está
// atendiendo, por turno: la página lo enseña como aviso de Claude (decisión 419).
const enElChat = new Map<number, string>()
const atendiendo = new Map<string, number[]>()
export const AVISO_EMPIEZA = 'Claude está con lo que enviaste.'
export const AVISO_ACABA = 'Claude ha acabado con lo que enviaste: si lo ha registrado en el documento, aquí te ofrecerá la versión nueva.'

// Los comentarios de las páginas abiertas, de la última instantánea de sf_proxy, para saber cuál atiende cada subagente
// (pasos.ts, tarea 535). `tarea`, la del documento, que manda la página con cada comentario; `citado`, si una versión ya le responde.
export type ComentarioVisto = { pagina: string; ref: string; estado: string; enviado: number; citado: boolean; aplicacion: string | null; tarea: number | null }
let instantaneaViva: Record<string, unknown> | null = null
const tareasDePagina = new Map<string, number>()
let avisarDeComentarios: () => void = () => undefined
export const alVerComentarios = (f: () => void): void => { avisarDeComentarios = f }
function ponerInstantanea(i: Record<string, unknown> | null): void {
  instantaneaViva = i
  avisarDeComentarios()
}
export function comentariosAbiertos(): ComentarioVisto[] {
  const { paginas, comentarios } = (instantaneaViva ?? {}) as { paginas?: unknown; comentarios?: Record<string, Record<string, Record<string, unknown>>> }
  if (!Array.isArray(paginas) || !comentarios) return []
  const vistas = new Map<string, string | null>()
  for (const p of paginas as { nombre?: unknown; aplicacion?: unknown }[]) if (typeof p?.nombre === 'string') vistas.set(p.nombre, typeof p.aplicacion === 'string' ? p.aplicacion : null)
  return [...vistas].flatMap(([pagina, aplicacion]) =>
    Object.entries(comentarios[pagina] ?? {}).map(([ref, c]) => ({
      pagina, ref, aplicacion, estado: String(c.estado), enviado: typeof c.enviado === 'number' ? c.enviado : 0, citado: !!c.cita, tarea: tareasDePagina.get(pagina) ?? null,
    })),
  )
}
function apuntarTarea(p: { camino: string; ruta: string; cuerpo: string }): void {
  if (p.camino !== '/api/comentarios') return
  try {
    const n = Number((JSON.parse(p.cuerpo) as { tarea?: unknown }).tarea)
    if (Number.isInteger(n) && n > 0) tareasDePagina.set(p.ruta, n)
  } catch {
    // Sin datos del documento: no se sabe su tarea.
  }
}
// El paso de un comentario en curso (null lo quita). Si sf_proxy no contesta, false, sin más.
export async function mandarPaso($: $, pagina: string, ref: string, paso: string | null): Promise<boolean> {
  if (!vivo) return false
  return (await alMod($, vivo, 'paso', { pagina, ref, paso }, 3000).catch(() => null))?.ok === true
}

export const proxyEncendido = () => (vivo ? { puerto: vivo.puerto } : null)

// Una línea de sf_proxy, o null si no se entiende.
export function leerLinea(linea: string): LineaProxy | null {
  try {
    const v = JSON.parse(linea) as Record<string, unknown>
    if (!v || typeof v !== 'object' || typeof v.tipo !== 'string') return null
    if (v.tipo === 'listo') return typeof v.puerto === 'number' && typeof v.clave === 'string' ? (v as LineaProxy) : null
    if (v.tipo === 'peticion') return typeof v.id === 'number' && typeof v.cuerpo === 'string' ? (v as LineaProxy) : null
    if (v.tipo === 'previsualizacion') {
      const p = v.previsualizacion as Partial<Previsualizacion> | null
      return p === null || (!!p && typeof p.estado === 'string' && Array.isArray(p.tareas) && Array.isArray(p.fuera)) ? (v as LineaProxy) : null
    }
    if (v.tipo === 'paginas') return Array.isArray(v.paginas) ? (v as LineaProxy) : null
    return v.tipo === 'latido' || v.tipo === 'parado' ? (v as LineaProxy) : null
  } catch {
    return null
  }
}

// El mensaje que llega al chat por una petición de una página (decisión 417: como mensaje del propietario, con el
// nombre de la página). Si el cuerpo es un objeto JSON con un campo «texto», ese texto: así cada front compone su
// mensaje (las respuestas de un informe, por ejemplo); si no, el cuerpo tal cual.
export function mensajePeticion(p: Extract<LineaProxy, { tipo: 'peticion' }>): string {
  let cuerpo = p.cuerpo.trim()
  try {
    const v = JSON.parse(p.cuerpo) as unknown
    if (v && typeof v === 'object' && !Array.isArray(v) && typeof (v as { texto?: unknown }).texto === 'string') cuerpo = ((v as { texto: string }).texto).trim()
  } catch {
    // No es JSON: el cuerpo tal cual.
  }
  // De una aplicación (tarea 557, decisión 580): el nombre del proyecto y su dirección, que es lo que la identifica.
  const origen = p.aplicacion ? `Desde la aplicación «${p.pagina}» (${p.aplicacion})` : `Desde la página «${p.pagina}» (${p.ruta})`
  const cabecera = `${origen}, enviado por sf_proxy (petición ${String(p.n)}, ${p.metodo} ${p.camino}):`
  return `${cabecera}\n\n${cuerpo || '(sin contenido)'}`
}

async function alMod($: $, v: Vivo, orden: string, datos: unknown, timeoutMs?: number): Promise<{ ok: boolean; status: number; datos: Record<string, unknown> }> {
  const r = await $.http.fetch(`http://127.0.0.1:${String(v.puerto)}/_mod/${orden}`, {
    method: 'POST',
    headers: { 'X-SF-Clave': v.clave, 'Content-Type': 'application/json' },
    body: JSON.stringify(datos),
    ...(timeoutMs ? { timeoutMs } : {}),
  })
  let leido: Record<string, unknown> = {}
  try {
    leido = JSON.parse(r.text) as Record<string, unknown>
  } catch {
    // Sin JSON: solo cuenta el estado.
  }
  return { ok: r.ok, status: r.status, datos: leido }
}

// Pasa al chat una petición de una página y acusa a sf_proxy dónde ha quedado, para que la página lo enseñe.
export async function entregarPeticion($: $, p: Extract<LineaProxy, { tipo: 'peticion' }>): Promise<Entrega> {
  apuntarTarea(p)
  const entrega = await encargarAClaude($, mensajePeticion(p)).catch((err: unknown) => {
    $.ui.log(`sf_proxy: no se pudo pasar al chat la petición ${String(p.id)}: ${String(err)}`, { to: 'debug' })
    return 'no-entregada' as const
  })
  if (entrega === 'en-el-chat') enElChat.set(p.id, mensajePeticion(p).split('\n')[0] ?? '')
  if (vivo) await alMod($, vivo, 'acuse', { id: p.id, estado: entrega }).catch(() => undefined)
  return entrega
}

// Un aviso para la página de la petición `id` (sin id, para todas las abiertas). Sin sf_proxy, nada.
export async function avisarPagina($: $, id: number | null, texto: string): Promise<boolean> {
  if (!vivo) return false
  const r = await alMod($, vivo, 'aviso', id === null ? { texto } : { id, texto }).catch(() => null)
  return !!r?.ok
}

// Empieza un turno de Claude: si su texto trae peticiones de una página, la página lo sabe.
export async function alEmpezarTurno($: $, texto: string, turno: string): Promise<void> {
  const ids = [...enElChat].filter(([, cabecera]) => texto.includes(cabecera)).map(([id]) => id)
  if (!ids.length) return
  for (const id of ids) enElChat.delete(id)
  atendiendo.set(turno, ids)
  await Promise.all(ids.map(id => avisarPagina($, id, AVISO_EMPIEZA)))
}

// Acaba ese turno: la página lo sabe, y verá la versión nueva si Claude ha regenerado el documento.
export async function alAcabarTurno($: $, turno: string): Promise<void> {
  const ids = atendiendo.get(turno)
  if (!ids) return
  atendiendo.delete(turno)
  await Promise.all(ids.map(id => avisarPagina($, id, AVISO_ACABA)))
}

function ponerPrevia($: $, p: Previsualizacion | null): void {
  if (p === previa) return
  previa = p
  try { void Promise.resolve($.ui.invalidate('ui.render')).catch(() => undefined) } catch { /* sin interfaz */ }   // el panel la enseña
}

// Enciende sf_proxy si no lo está, y espera a que escuche. null si no se puede: la SF apagada en esta sesión, sin
// Python o sin respuesta del hijo.
export function encenderProxy($: $): Promise<Vivo | null> {
  if (vivo) return Promise.resolve(vivo)
  if (!encendiendo)
    encendiendo = lanzar($).finally(() => {
      encendiendo = null
    })
  return encendiendo
}

async function lanzar($: $): Promise<Vivo | null> {
  if (await sfApagada($).catch(() => false)) return null
  const python = await detectarPython($)
  if (!python) return null
  const raiz = await raizSesion($)
  const clave = claveIncorporacion(raiz)
  const puertos = ((await $.store.get(CLAVE_PUERTOS).catch(() => undefined)) ?? {}) as Record<string, number>
  const claude = await carpetaClaude($)
  const guardadas = await paginasDeEstaSesion($, clave)
  const previas = guardadas ? guardadas.instantanea : null
  // El puerto de las páginas abiertas (el de la instantánea) manda sobre el último que se usó: si el anterior no se pudo tomar, el guardado ya es otro.
  const puerto = previas && typeof guardadas?.puerto === 'number' ? guardadas.puerto : typeof puertos[clave] === 'number' ? puertos[clave]! : 0
  const entrada = {
    puerto,
    ...(puerto ? { esperar: true } : {}),
    ...(previas ? { paginas: previas } : {}),
    registro: claude ? `${claude}/${CARPETA_COPIAS}/sf_proxy-${clave}.jsonl` : null,
    proyecto: raiz,
  }
  const hijo = $.process.spawn({ argv: [python, '-I', '-X', 'utf8', `${normal($.plugin.root)}/${CLI_PROXY}`], input: JSON.stringify(entrada) })
  const lector = hijo[Symbol.asyncIterator]()
  return new Promise<Vivo | null>(resolver => {
    let listo: Vivo | null = null
    let acabado = false
    const cerrar = async () => {
      if (acabado) return
      acabado = true
      await lector.return?.(undefined as never).catch(() => undefined)
    }
    const plazo = $.clock.after(ESPERA_PROXY, () => {
      if (listo) return
      $.ui.log('sf_proxy: no dijo que escuchaba a tiempo; se cierra.', { to: 'debug' })
      void cerrar()
      resolver(null)
    })
    // El bucle es la vida del hijo: sigue tras devolver la promesa y acaba con él o con cerrar().
    void (async () => {
      let resto = ''
      try {
        for (;;) {
          const pieza = await lector.next()
          if (pieza.done) break
          if (pieza.value.stream === 'stderr') {
            $.ui.log(`sf_proxy: ${pieza.value.text.trim()}`, { to: 'debug' })
            continue
          }
          resto += pieza.value.text
          let i: number
          while ((i = resto.indexOf('\n')) >= 0) {
            const linea = leerLinea(resto.slice(0, i).trim())
            resto = resto.slice(i + 1)
            if (linea?.tipo === 'listo' && !listo) {
              if (puerto && linea.puerto !== puerto) $.ui.log(`sf_proxy: pidió el puerto ${String(puerto)} y escucha en el ${String(linea.puerto)}: las páginas abiertas no reconectarán`, { to: 'debug' })
              else if (puerto) $.ui.log(`sf_proxy: escucha en el puerto de antes, ${String(puerto)}${previas ? ' (con las páginas guardadas)' : ''}`, { to: 'debug' })
              listo = { puerto: linea.puerto, clave: linea.clave, cerrar }
              vivo = listo
              ponerInstantanea(previas)
              plazo.cancel()
              await $.store.set(CLAVE_PUERTOS, { ...puertos, [clave]: linea.puerto }).catch(() => undefined)
              resolver(listo)
            } else if (linea?.tipo === 'peticion' && listo) void entregarPeticion($, linea)
            else if (linea?.tipo === 'previsualizacion' && listo) {
              if (vivo === listo) ponerPrevia($, linea.previsualizacion)
            } else if (linea?.tipo === 'paginas' && listo) {
              const { tipo: _tipo, ...instantanea } = linea
              if (vivo === listo) ponerInstantanea(instantanea)
              const puertoVivo = listo.puerto
              void $.session.id().then(sesion => guardarPaginas($, sesion, clave, { sesion, clave, puerto: puertoVivo, instantanea })).catch(() => undefined)
            }
          }
        }
      } catch (err) {
        $.ui.log(`sf_proxy: ${String(err)}`, { to: 'debug' })
      } finally {
        acabado = true
        if (vivo && vivo === listo) {
          vivo = null
          ponerInstantanea(null)
          ponerPrevia($, null)
        }
        if (!listo) resolver(null)
      }
    })()
  })
}

// Para sf_proxy, si está encendido: al cerrar la sesión, tras /clear y con /sf_forzar_inactiva. Las páginas abiertas
// dejan de estar conectadas; sus tokens no valen en el siguiente.
// Con olvidar, se borran las páginas guardadas de esta sesión en este proyecto (las de otras sesiones siguen); `sesion`,
// la que acaba, si el evento la trae.
export async function pararProxy($: $, olvidar = true, sesion?: string): Promise<void> {
  const v = vivo ?? (encendiendo ? await encendiendo.catch(() => null) : null)
  enElChat.clear()
  atendiendo.clear()
  // Las páginas guardadas se olvidan al acabar la conversación (/clear, /sf_forzar_inactiva), no en cualquier parada.
  if (olvidar) {
    await (async () => {
      const id = sesion || (await $.session.id())
      if (id) await guardarPaginas($, id, claveIncorporacion(await raizSesion($)), null)
    })().catch(() => undefined)
  }
  if (!v) return
  vivo = null
  ponerInstantanea(null)
  ponerPrevia($, null)
  await alMod($, v, 'parar', {}).catch(() => undefined)
  await v.cerrar()
}

// ── Abrir una página conectada y mandarle avisos (decisión 434) ──
// Una página conectada nunca se abre desde el disco: siempre por sf_proxy, con su token nuevo. Claude la abre con la
// herramienta del mod (mcp__sf__abrir_pagina), y /sf_abrir y Abrir del panel usan el mismo camino (abrirDesde).

// Lo que sale de abrir una página o de mandarle un aviso: si se ha hecho, qué decir, su nombre y su dirección.
export type Apertura = { ok: boolean; mensaje: string; nombre: string; url?: string }

// Por qué no hay sf_proxy: la SF apagada aquí, sin Python o sin respuesta del hijo.
async function motivoSinProxy($: $): Promise<string> {
  if (await sfApagada($).catch(() => false)) return 'la SF está apagada en esta sesión'
  if (!(await detectarPython($).catch(() => null))) return 'no hay Python 3.9 o posterior'
  return 'sf_proxy no ha respondido'
}

// Una ruta de página como la escribe Claude o el propietario: sin comillas, con barras /, y absoluta (si es relativa,
// al proyecto). Vacía si no hay ruta.
export async function rutaDePagina($: $, texto: string): Promise<string> {
  const limpia = texto.trim().replace(/^["']|["']$/g, '').trim().replace(/\\/g, '/')
  if (!limpia) return ''
  return normal(absoluta(limpia) ? limpia : `${await raizSesion($)}/${limpia}`)
}

// La carpeta común de un worktree llega como «…/.git/worktrees/x/../..»: se compara ya resuelta, sin mayúsculas.
function sinPuntos(ruta: string): string {
  const r: string[] = []
  for (const p of normal(ruta).toLowerCase().split('/')) if (p === '..') r.pop(); else if (p !== '.') r.push(p)
  return r.join('/')
}

// Cómo se nombra una página en el chat, que es también la ruta con la que Claude le contesta: su ruta relativa al
// proyecto, también si está en otra carpeta de trabajo (worktree) del mismo repositorio (tarea 531: sf_proxy reconoce el
// documento por ella y sigue al que se regenera), o el nombre del archivo si está fuera.
async function nombreDe($: $, ruta: string): Promise<string> {
  const proyecto = await raizSesion($).catch(() => '')
  const repo = proyecto ? await carpetaGit($, proyecto) : null
  const partes = ruta.split('/')
  for (let n = partes.length - 1; repo && n > 0; n--) {
    const git = await carpetaGit($, partes.slice(0, n).join('/'))
    if (!git) continue
    if (sinPuntos(git.comun) === sinPuntos(repo.comun)) return partes.slice(n).join('/')
    break
  }
  const dentro = proyecto && ruta.toLowerCase().startsWith(`${proyecto.toLowerCase()}/`)
  return dentro ? ruta.slice(proyecto.length + 1) : ruta.split('/').pop()!
}

// Abre una página de la SF por sf_proxy, con un token nuevo (decisiones 416 y 434): lo enciende si hace falta,
// registra la página y abre su dirección en el navegador. Sin sf_proxy no la abre: desde el disco no se conecta.
// `archivo`, absoluto; `raiz`, la carpeta de la que puede cargar sus recursos (por omisión, la del archivo);
// `nombre`, cómo se nombra en el chat (nombreDe); `titulo`, por omisión el <title> de la página; `documento`, si el archivo
// es una copia temporal, la ruta en el proyecto del documento que copia (tarea 531: la página lo sigue si se regenera).
export async function abrirPagina($: $, archivo: string, opciones: { raiz?: string; nombre?: string; titulo?: string; documento?: string } = {}): Promise<Apertura> {
  const ruta = normal(archivo)
  const nombre = opciones.nombre ?? (await nombreDe($, ruta))
  const v = await encenderProxy($).catch(() => null)
  let motivo = v ? '' : await motivoSinProxy($)
  if (v) {
    const r = await alMod($, v, 'registrar', { archivo: ruta, raiz: opciones.raiz, nombre, titulo: opciones.titulo, ...(opciones.documento ? { documento: opciones.documento } : {}) }).catch((err: unknown) => {
      motivo = String(err)
      return null
    })
    const url = r?.ok && typeof r.datos.url === 'string' ? r.datos.url : null
    if (r && !url) motivo = typeof r.datos.error === 'string' ? r.datos.error : `sf_proxy respondió ${String(r.status)}`
    const antigua = (url ? avisoKitAnadido(r?.datos.kitAnadido) : '') + (typeof r?.datos.ensena === 'string' ? ` Enseña la última versión regenerada, la de ${normal(r.datos.ensena)}.` : '')
    // Ya abierta y con su pestaña viva (decisión 462): no se abre otra; sf_proxy le dice a la viva que navegue a la
    // dirección nueva en su próxima consulta, y lo elegido y lo enviado sigue marcado.
    if (url && r?.datos.reutilizada === true) {
      return { ok: true, nombre, url, mensaje: `Esa página ya estaba abierta y viva: no he abierto otra pestaña. Se recarga en su sitio, con la dirección nueva, en unos segundos: ${nombre}.${antigua}` }
    }
    if (url) {
      const error = await abrirArchivo($, url)
      if (error === null) return { ok: true, nombre, url, mensaje: `Abierta conectada a esta sesión: ${nombre}.${antigua}` }
      return { ok: false, nombre, url, mensaje: `sf_proxy sirve ${nombre} en ${url}, pero no se ha podido abrir el navegador: ${error}.` }
    }
  }
  return { ok: false, nombre, mensaje: `No se ha podido abrir ${nombre} conectada (${motivo}). Una página conectada solo se abre por sf_proxy, nunca desde el disco.` }
}

// Abre una aplicación web en marcha por sf_proxy (tarea 557, decisión 537): la registra por su dirección (la de su
// servidor de desarrollo, por ejemplo http://localhost:5173) y abre la de sf_proxy, http://127.0.0.1:<puerto>/, que la
// reenvía y le mete el kit de comentarios. La aplicación sigue donde está; solo cambia por qué dirección se entra.
// Se registra con el nombre del proyecto de la sesión (decisión 580): el de .sf/proyecto.json o, sin él, el de su carpeta.
export async function abrirAplicacion($: $, direccion: string): Promise<Apertura> {
  return registrarYAbrir($, direccion.trim(), { aplicacion: direccion.trim() })
}

// Abre la web en caliente del proyecto (tarea 598, decisión 609): sf_proxy prepara su carpeta, arranca Vite en ella y la
// mantiene al día. Se abre ya: la página dice lo que falta y se pone sola. `carpeta`, si el proyecto tiene varias.
export async function abrirPrevisualizacion($: $, carpeta?: string): Promise<Apertura> {
  return registrarYAbrir($, 'la web en caliente', { previsualizacion: true, ...(carpeta ? { carpeta } : {}) })
}

function comoEstaLaPrevia(v: unknown): string {
  const p = v as Previsualizacion | undefined
  if (!p || !Array.isArray(p.tareas) || !Array.isArray(p.fuera)) return ''
  const d = diceLaPrevia(p)
  if (!LISTAS.includes(p.estado)) return ` ${d.ahora} La página se pone sola en cuanto esté; las tareas que se ven salen al pie del kit y en el panel.`
  const api = (p.api ?? []).map(t => `la ${String(t.id)} cambia también ${t.carpetas.join(', ')}`).join('; ')
  return ` Se ve ${d.seVe}.${d.noSeVe ? ` Fuera: ${d.noSeVe}.` : ''}${api ? ` No se ve aquí, hasta publicar su rama: ${api}.` : ''}${d.ahora ? ` ${d.ahora}.` : ''}${p.deOtra ? ' Esta web la lleva otra sesión de Claude de este proyecto.' : ''}`
}

async function registrarYAbrir($: $, como: string, que: Record<string, unknown>): Promise<Apertura> {
  let nombre = como
  const raiz = await raizSesion($).catch(() => '')
  const proyecto = (raiz ? (await configuracion($, raiz).catch(() => null))?.proyecto : null) ?? (raiz ? nombreCarpeta(raiz) : '')
  const v = await encenderProxy($).catch(() => null)
  let motivo = v ? '' : await motivoSinProxy($)
  if (v) {
    const r = await alMod($, v, 'registrar', { ...que, ...(proyecto ? { nombre: proyecto } : {}) }).catch((err: unknown) => {
      motivo = String(err)
      return null
    })
    const url = r?.ok && typeof r.datos.url === 'string' ? r.datos.url : null
    if (r && !url) motivo = typeof r.datos.error === 'string' ? r.datos.error : `sf_proxy respondió ${String(r.status)}`
    if (url && typeof r?.datos.aplicacion === 'string') nombre = r.datos.aplicacion
    const previsto = comoEstaLaPrevia(r?.datos.previsualizacion)
    // La dirección de Vite no es la que se abre: en la web en caliente, lo que se dice es la de sf_proxy.
    const cual = que.previsualizacion && url ? `${como}, en ${url}` : nombre
    if (url && r?.datos.reutilizada === true) {
      return { ok: true, nombre, url, mensaje: `Esa aplicación ya estaba abierta y viva por sf_proxy: no he abierto otra pestaña. Está en ${url}.${previsto}` }
    }
    if (url) {
      const error = await abrirArchivo($, url)
      if (error === null) return { ok: true, nombre, url, mensaje: `Abierta por sf_proxy, con el kit de comentarios, conectada a esta sesión: ${cual}.${previsto}` }
      return { ok: false, nombre, url, mensaje: `sf_proxy sirve ${nombre} en ${url}, pero no se ha podido abrir el navegador: ${error}.` }
    }
  }
  return { ok: false, nombre, mensaje: `No se ha podido abrir ${nombre} por sf_proxy (${motivo}).` }
}

// Una página antigua, sin comentarios (tarea 517, normas 495 y 488): sf_proxy le añade al servirla lo que le falta del
// kit (kitAnadido, las piezas). Lo que se le dice a Claude: que se sirve con ellas y que, al tocarla, se regenera.
export function avisoKitAnadido(piezas: unknown): string {
  if (!Array.isArray(piezas) || !piezas.length) return ''
  const que = piezas.includes('respuestas.js') ? 'los comentarios y las respuestas' : 'los comentarios'
  return ` Es un documento antiguo, sin ${que}: sf_proxy se los añade al servirlo, sin cambiar el archivo; al tocarlo, regenéralo con el kit actual (decisión 488).`
}

// Manda un aviso a una página ya abierta por sf_proxy, sin abrirla otra vez: abrirla le daría un token nuevo y dejaría
// sin conexión la que está abierta. La página lo enseña en su barra al ponerse al día (decisión 419).
// Con `aplicacion`, `archivo` es la dirección de una aplicación abierta con abrirAplicacion (tarea 557), y el aviso va
// a ella por su dirección.
export async function avisarPaginaAbierta($: $, archivo: string, texto: string, para?: string, ref?: string, estado?: string, aplicacion = false, estimacion?: string): Promise<Apertura> {
  const ruta = aplicacion ? archivo.trim() : normal(archivo)
  const nombre = aplicacion ? ruta : await nombreDe($, ruta)
  if (!vivo) await recuperarProxy($).catch(() => false)
  if (!vivo) return { ok: false, nombre, mensaje: `${nombre} no está abierta: sf_proxy no está encendido en esta sesión.` }
  const r = await alMod($, vivo, 'aviso', { ...(aplicacion ? { aplicacion: ruta } : { archivo: ruta }), texto, para, ref, estado, estimacion }).catch(() => null)
  if (!r?.ok) return { ok: false, nombre, mensaje: `No se ha podido mandar el aviso a ${nombre}: ${typeof r?.datos.error === 'string' ? r.datos.error : 'sf_proxy no ha respondido'}.` }
  if (!r.datos.paginas) return { ok: false, nombre, mensaje: `${nombre} no está abierta en esta sesión: ábrela antes, sin aviso.` }
  // Los comentarios que siguen en curso sin que ninguna versión los cite (tarea 529): se recuerdan aquí, que es cuando se citan los demás.
  const faltan = Array.isArray(r.datos.sinCitar) ? r.datos.sinCitar.filter(x => typeof x === 'string') : []
  const recuerdo = faltan.length ? ` Siguen en curso sin citar: ${faltan.join(', ')}; si la versión nueva también les responde, manda un aviso con cada «ref».` : ''
  return { ok: true, nombre, mensaje: `Aviso mandado a ${nombre}: ${aplicacion ? 'la aplicación lo enseña en el kit de comentarios' : 'la página lo enseña en su barra'}.${recuerdo}` }
}

// Lo que hacen la herramienta y /sf_abrir, y lo que llamará el botón Abrir del panel (tarea 452, decisión 456): abrir la página de `ruta` o, con `aviso`, mandárselo a la abierta.
export async function abrirDesde($: $, ruta: string, aviso?: string, para?: string, ref?: string, estado?: string, estimacion?: string): Promise<Apertura> {
  const archivo = await rutaDePagina($, ruta)
  return aviso?.trim() ? avisarPaginaAbierta($, archivo, aviso.trim(), para, ref, estado, false, estimacion) : abrirPagina($, archivo)
}

// La herramienta del mod (decisión 434): Claude la llama con la ruta de la página; se sirve en tool.run (register.tsx).
export const HERRAMIENTA_PAGINA = 'abrir_pagina'
export const TOOL_PAGINA = `mcp__sf__${HERRAMIENTA_PAGINA}` as const
export const ESPEC_PAGINA = {
  name: HERRAMIENTA_PAGINA,
  description:
    'Abre en el navegador una página HTML de la Software Factory conectada a esta sesión: enciende sf_proxy si hace falta, registra la página con un token nuevo y abre su dirección (http://127.0.0.1:…). Úsala siempre para abrir una página conectada (un informe o un documento con preguntas abiertas, una página de decisión; un documento antiguo se sirve con los comentarios del kit actual): nunca se abre desde el disco. Con «aplicacion» = true, abre la web en caliente del proyecto, con develop y todas las tareas en curso a la vez y el kit de comentarios: es lo que se abre con «ábreme la aplicación» o «para anotar» (la instalada, solo si se pide). La SF prepara su carpeta, arranca y vigila Vite, y la dirección no cambia; no arranques Vite a mano ni cambies nada en esa carpeta. Llamarla otra vez dice qué tareas se ven y cuáles no. Con «url», abre una aplicación en marcha en esta máquina que no lleva la SF (la dirección de su servidor de desarrollo, por ejemplo http://localhost:5173): sf_proxy la reenvía desde su propia dirección y le mete el kit. Solo una aplicación a la vez. Devuelve el nombre y la dirección de la página, y dice si abrió una pestaña nueva o recargó la que ya estaba abierta y viva (en ese caso no abre otra). Una página con preguntas abiertas solo se contesta abierta así: desde el disco se lee, pero dice «Para contestar, ábrela desde Claude». Con «aviso», no la abre: manda ese texto a la página (o a la aplicación de esa «url») ya abierta (abrirla otra vez le daría un token nuevo y dejaría sin conexión la abierta). La página lo enseña en la herramienta que corresponde: con «para» = comentario y «ref» = la referencia del comentario (el mensaje que recibes la trae: «Comentario c3»), junto a ese comentario y apagando su «Claude está con ello…»; con «para» = respuestas, en «Respuestas»; sin «para», en la herramienta del último envío pendiente de la página. A un comentario que pide un cambio, contesta al momento con «estado» = en-curso, lo que vas a hacer y, en «estimacion», los minutos que tardarás, que calculas tú según el tamaño (un retoque pequeño, «2»; una sección, «5-10»): su tarjeta dice «En curso» con esa estimación y, si se pasa, lo dice. En cuanto se regenere el documento, manda por cada comentario al que responda otro aviso con su «ref», sin «estado» y con lo cambiado: es la cita, y su tarjeta pasa a «Resuelto» cuando la página enseña esa versión. Sin esa cita, la página enseña la versión como «otra puesta al día» y el comentario sigue en curso.',
  inputSchema: {
    type: 'object',
    properties: {
      ruta: { type: 'string', description: 'El .html de la página: relativo a la carpeta del proyecto, o absoluto. Si el documento se regenera en otro worktree del repositorio, la página abierta pasa sola a ese archivo, sin volver a abrirla; para un «aviso» vale su ruta en cualquiera de los dos. Va «ruta» o «url», no las dos.' },
      url: { type: 'string', description: 'En vez de «ruta», la dirección de una aplicación web en marcha en esta máquina (http://localhost:<puerto>, 127.0.0.1 o [::1]), la de su servidor de desarrollo.' },
      aplicacion: { type: 'boolean', description: 'En vez de «ruta» y «url», true: la web en caliente de este proyecto (necesita un package.json cuyo guion «dev» arranque Vite).' },
      carpeta: { type: 'string', description: 'Opcional, con «aplicacion»: la carpeta de la aplicación en el proyecto, solo si tiene varias con Vite (el error las dice); se recuerda.' },
      aviso: { type: 'string', description: 'Opcional. Un aviso corto para la página ya abierta, en vez de abrirla (hasta 500 caracteres).' },
      para: { type: 'string', enum: ['comentario', 'respuestas'], description: 'Opcional, con «aviso»: a qué herramienta de la página va. comentario, junto a su comentario (con «ref»); respuestas, en «Respuestas». Sin él, al último envío pendiente.' },
      ref: { type: 'string', description: 'Opcional, con «para» = comentario: la referencia del comentario, la que trae el mensaje (por ejemplo c3), una por aviso. Hace falta si hay varios abiertos.' },
      estado: { type: 'string', enum: ['en-curso', 'resuelto'], description: 'Opcional, con «para» = comentario: en-curso si el comentario pide un cambio que viene (la tarjeta dice «En curso»); resuelto si solo era una respuesta. Sin él, resuelto, salvo que el comentario ya esté en curso: entonces dice que la versión regenerada le responde, y se resuelve cuando la página la enseña.' },
      estimacion: { type: 'string', description: 'Opcional, con «estado» = en-curso: los minutos que calculas, un número o un rango («2», «5-10»). La tarjeta los enseña con la hora del aviso: no los repitas en el texto. Si cambian, manda otro en-curso con la nueva.' },
    },
    additionalProperties: false,
  },
  isDeferred: false,
}

// Una llamada a la herramienta: su resultado (el mensaje, el nombre y la dirección), o el error que lee Claude.
export async function usarHerramientaPagina($: $, entrada: { ruta?: unknown; url?: unknown; aplicacion?: unknown; carpeta?: unknown; aviso?: unknown; para?: unknown; ref?: unknown; estado?: unknown; estimacion?: unknown }): Promise<{ result: string } | { deny: string }> {
  if (entrada.aplicacion === true) {
    if (entrada.ruta !== undefined || entrada.url !== undefined) return { deny: '«aplicacion» va sola, sin «ruta» ni «url».' }
    if (entrada.aviso !== undefined) return { deny: 'Un «aviso» a la web en caliente va con «url» = su dirección, la que trae el comentario.' }
    if (entrada.carpeta !== undefined && (typeof entrada.carpeta !== 'string' || !entrada.carpeta.trim())) return { deny: '«carpeta», si va, es la de la aplicación en el proyecto.' }
    const r = await abrirPrevisualizacion($, (entrada.carpeta as string | undefined)?.trim())
    const texto = [r.mensaje, ...(r.url ? [`Dirección: ${r.url}`, `Para mandarle un aviso: «url» = ${r.nombre}`] : [])].join('\n')
    return r.ok ? { result: texto } : { deny: texto }
  }
  if (entrada.carpeta !== undefined) return { deny: '«carpeta» va con «aplicacion» = true.' }
  const conUrl = entrada.url !== undefined
  if (conUrl && entrada.ruta !== undefined) return { deny: 'Va «ruta» (una página .html) o «url» (una aplicación en marcha), no las dos.' }
  if (conUrl && (typeof entrada.url !== 'string' || !/^https?:\/\/\S+$/i.test(entrada.url.trim()))) return { deny: '«url» es la dirección de la aplicación en esta máquina: http://localhost:<puerto>.' }
  if (!conUrl && (typeof entrada.ruta !== 'string' || !entrada.ruta.trim())) return { deny: 'Falta «ruta» (el .html de la página, relativo al proyecto o absoluto) o «url» (la dirección de una aplicación en marcha).' }
  if (entrada.aviso !== undefined && (typeof entrada.aviso !== 'string' || !entrada.aviso.trim())) return { deny: '«aviso», si va, es el texto del aviso.' }
  if (entrada.para !== undefined && entrada.para !== 'comentario' && entrada.para !== 'respuestas') return { deny: '«para», si va, es comentario o respuestas.' }
  if (entrada.ref !== undefined && (typeof entrada.ref !== 'string' || !entrada.ref.trim() || entrada.ref.length > 40)) return { deny: '«ref», si va, es la referencia del comentario (corta).' }
  if (entrada.estado !== undefined && entrada.estado !== 'en-curso' && entrada.estado !== 'resuelto') return { deny: '«estado», si va, es en-curso o resuelto.' }
  if (entrada.estimacion !== undefined && (typeof entrada.estimacion !== 'string' || !entrada.estimacion.trim() || entrada.estado !== 'en-curso' || entrada.aviso === undefined)) return { deny: '«estimacion», si va, son los minutos («2» o «5-10») de un «aviso» con «estado» = en-curso.' }
  const aviso = (entrada.aviso as string | undefined)?.trim()
  const ref = (entrada.ref as string | undefined)?.trim()
  const estimacion = (entrada.estimacion as string | undefined)?.trim()
  const r = conUrl
    ? aviso
      ? await avisarPaginaAbierta($, entrada.url as string, aviso, entrada.para as string | undefined, ref, entrada.estado as string | undefined, true, estimacion)
      : await abrirAplicacion($, entrada.url as string)
    : await abrirDesde($, entrada.ruta as string, aviso, entrada.para as string | undefined, ref, entrada.estado as string | undefined, estimacion)
  const texto = [r.mensaje, `${conUrl ? 'Aplicación' : 'Página'}: ${r.nombre}`, ...(r.url ? [`Dirección: ${r.url}`] : [])].join('\n')
  return r.ok ? { result: texto } : { deny: texto }
}

// Registrar la herramienta es idempotente y se intenta en session.start, en el latido y en cada prompt.submit hasta que
// sale: /reload-plugins no lanza session.start, y un registro antes de que la sesión esté ligada se rechaza. Tras
// registrarla se invalida la lista de herramientas, para que el motor la repregunte sin esperar a otro turno.
let herramientaRegistrada = false
export async function asegurarHerramienta($: $): Promise<boolean> {
  const log = (t: string) => { try { void Promise.resolve($.ui.log(t, { to: 'debug' })).catch(() => undefined) } catch { /* sin log */ } }
  if (herramientaRegistrada) return true
  try {
    const r = await $.tool.register(ESPEC_PAGINA)
    herramientaRegistrada = true
    await $.ui.invalidate('tool.list').catch(() => undefined)
    await $.ui.invalidate('tool.offer').catch(() => undefined)
    log(`herramienta de las páginas registrada como ${r.tool}${r.tool === TOOL_PAGINA ? '' : `, no como ${TOOL_PAGINA}: no se atiende`}`)
    return true
  } catch (err) {
    log(`herramienta de las páginas: el registro falló (${String(err)}); se reintenta en el siguiente latido o mensaje`)
    return false
  }
}

// Solo el principal abre páginas (decisión 456). tool.offer la oculta a los subagentes; si aun así llaman, esto lo rechaza.
export const SOLO_PRINCIPAL = 'Solo el agente principal abre páginas conectadas: pídeselo en tu informe y no la abras desde un subagente.'

// Tras un /reload-plugins el hijo ha muerto con el módulo: si esta sesión tenía páginas abiertas, se vuelve a encender
// sf_proxy con ellas (mismos tokens, mismo puerto) y reconectan solas. Se prueba en el latido y en cada mensaje; si el
// módulo ya lo tiene, o no había páginas, no hace nada. Devuelve si hay sf_proxy.
export async function recuperarProxy($: $): Promise<'ya' | 'sin-datos' | 'ok' | 'fallo'> {
  if (vivo) return 'ya'
  if (encendiendo) return (await encendiendo.catch(() => null)) ? 'ya' : 'fallo'
  const raiz = await raizSesion($).catch(() => '')
  const g = raiz ? await paginasDeEstaSesion($, claveIncorporacion(raiz)) : null
  const paginas = g?.instantanea?.paginas
  if (!g || !Array.isArray(paginas) || !paginas.length) return 'sin-datos'
  const v = await encenderProxy($).catch((err: unknown) => {
    $.ui.log(`sf_proxy: no se pudo volver a encender tras recargar: ${String(err)}`, { to: 'debug' })
    return null
  })
  $.ui.log(v ? `sf_proxy vuelto a encender tras recargar: ${String(paginas.length)} página(s) recuperadas` : 'sf_proxy no se pudo volver a encender tras recargar; se reintenta', { to: 'debug' })
  return v ? 'ok' : 'fallo'
}

// Lo primero que llega tras un /reload-plugins sin que el propietario escriba nada es un redibujado de la interfaz
// (ui.render): register no recibe `$`, así que la recuperación se engancha ahí, una sola vez por módulo cargado. Si aún
// no hay sesión ligada, se prueba en el siguiente redibujado. No espera: el redibujado no se retiene.
let comprobadoAlCargar = false
let proximoIntento = 0
export function recuperarAlCargar($: $): void {
  if (comprobadoAlCargar || Date.now() < proximoIntento) return
  void (async () => {
    try {
      await $.session.id()
    } catch {
      return
    }
    if (comprobadoAlCargar || Date.now() < proximoIntento) return
    proximoIntento = Date.now() + 10_000   // un intento cada vez; si falla, se reintenta en un redibujado pasados 10 s
    const r = await recuperarProxy($).catch(() => 'fallo' as const)
    if (r !== 'fallo') comprobadoAlCargar = true
  })()
}
