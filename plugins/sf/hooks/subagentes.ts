import { atom, read, update } from 'claude-code'
import type { AvisosSubagentes, Peticion, SubagenteVisto } from '../types'
import { PROYECTO } from './constantes'
import { ordenColaClaude } from './python'
import { absorbidas, esperaAbierta, focoGuardado, leerJson, leerPeticiones, leerSubagentes, raizSesion, recuperarVistos } from './lectura'
import type { FocoGuardado } from './lectura'
import { guardarSesion, recordarSesion } from './memoria'
import { recordatorioFoco } from './recordatorio'
import type { $ } from './lectura'
import { emergente } from './emergentes'
import { esperaAlPropietario, listaParaProbar, pasoDeTrabajoPendiente } from './cola'
import { sesionSfActual } from './latido'
import { terminada } from './contexto'
import { leerIncorporacion } from './lectura'

// ── Avisos de subagentes (tarea 249) ──
// Con cada mensaje del propietario, al volver un subagente (su notificación o el final del Agent en primer plano), el
// mod añade al contexto de Claude las tareas en curso sin subagente vivo y los subagentes que han terminado sin
// recoger. Solo avisa. Las que no tienen subagente, en cada mensaje mientras falten, en un aviso aparte que va el
// primero y manda lanzarlos antes de nada (tarea 351: al reanudar, un aviso al final de otros no bastó). Los
// terminados, una vez, cuando aparecen: se repite si se resuelve y vuelve, tras un /clear o una compactación (Claude
// ya no lo tiene en el contexto) y en una sesión nueva. Si el motor no da la lista de
// subagentes, no se sabe quién vive: no se avisa de los que faltan. La sesión se reconoce por su id, no por la carga
// del módulo: /reload-plugins, aunque cambie de plugin y vacíe el estado, no la hace nueva (tarea 277).

// Las claves ya avisadas, si aún no se ha avisado nada en una sesión nueva y el id de la sesión.
const avisados = atom({ plugin: 'sf', key: 'avisosSubagentes' } as const, { claves: [], nueva: true } as AvisosSubagentes)

export type AvisoSubagente = { clave: string; texto: string; tarea?: number }

// El último informe anotado de la tarea (ms), o null.
function ultimoInforme(p: Peticion): number | null {
  for (let i = p.historial.length - 1; i >= 0; i--) if (p.historial[i]!.evento === 'informe') return p.historial[i]!.fecha
  return null
}

// Lo que hay que avisar ahora, por tarea en curso: sin subagente vivo (ni trabajando ni esperando), si se tiene la
// lista; o con uno que dejó de trabajar después del último informe anotado («cola.py recoger», o «informe», es recogerlo). Los de
// las tareas que absorbió al fusionarse cuentan como suyos (tarea 426). La que espera a otra aún abierta
// («cola.py espera M N») no pide su subagente hasta que la otra se cierre o pase a observación (tarea 436).
// Con el subagente recogido y parado, si le quedan pasos de trabajo por hacer (ni de cierre, ni de prueba, ni la
// espera al propietario), pide pasárselos todos de una vez, salvo si espera a otra tarea o al propietario o está
// lista para probar (decisión 495).
export function avisosSubagentes(peticiones: Peticion[], vistos: Record<string, SubagenteVisto>, conLista: boolean): AvisoSubagente[] {
  const avisos: AvisoSubagente[] = []
  const lista = Object.values(vistos)
  for (const p of peticiones) {
    if (p.estado !== 'en-curso') continue
    const n = String(p.id)
    const tareas = new Set([p.id, ...absorbidas(p)])
    const suyos = lista.filter(v => tareas.has(v.tarea))
    if (suyos.some(v => v.estado === 'trabajando')) continue
    const esperan = suyos.filter(v => v.estado === 'esperando')
    if (!esperan.length) {
      if (conLista && esperaAbierta(p, peticiones) === null) avisos.push({ clave: `sin:${n}`, texto: `la ${n} («Tarea ${n} (Modelo): …»)`, tarea: p.id })
      continue
    }
    const informe = ultimoInforme(p) ?? -Infinity
    // Por segundos enteros, como las fechas de cola.py.
    if (esperan.some(v => v.visto !== undefined && Math.floor(v.visto / 1000) * 1000 > informe))
      avisos.push({ clave: `fin:${n}`, texto: `el subagente de la ${n} ha terminado: recógelo (revisar el diff y, en una orden, \`${ordenColaClaude()} recoger ${n} "informe" --pasos todos|1,3 --comprobado "…" --prueba "qué mirar"\`)`, tarea: p.id })
    else if (pasosPorPasar(p, peticiones))
      avisos.push({ clave: `pasos:${n}`, texto: `La ${n} tiene pasos que se pueden hacer y su subagente está parado: pásaselos todos de una vez (495).`, tarea: p.id })
  }
  return avisos
}

// Una tarea en curso con pasos de trabajo por hacer que su subagente puede hacer ya (decisión 495): no espera a otra
// tarea abierta ni al propietario y no está lista para probar.
export function pasosPorPasar(p: Peticion, peticiones: Peticion[]): boolean {
  return (
    p.estado === 'en-curso' &&
    p.pasos.some(pasoDeTrabajoPendiente) &&
    esperaAbierta(p, peticiones) === null &&
    !esperaAlPropietario(p) &&
    !listaParaProbar(p)
  )
}

// Los que se repiten en cada mensaje mientras sigan: los que faltan por lanzar (tarea 351) y los pasos por pasar (495).
const repetido = (clave: string) => clave.startsWith('sin:') || clave.startsWith('pasos:')

// Las que hay que avisar ahora: las que no se habían avisado y, siempre, las que se repiten; y las claves que quedan
// avisadas: las de ahora (las resueltas salen y vuelven a contar).
export function nuevos(avisos: AvisoSubagente[], claves: string[]): { nuevos: AvisoSubagente[]; claves: string[] } {
  const ya = new Set(claves)
  return { nuevos: avisos.filter(a => repetido(a.clave) || !ya.has(a.clave)), claves: avisos.map(a => a.clave) }
}

// Los textos del aviso: el de lanzar los que faltan, imperativo, y el de recoger los terminados; cada uno, null sin
// nada que avisar. En una sesión recién abierta, recuerda que los de la anterior ya no viven.
// tareas: las de los avisos; foco: el guardado en la cola, para el recordatorio del foco (tarea 436).
// pasar: las de pasos por pasar a su subagente parado (decisión 495), una frase por tarea.
export type TextosAviso = { lanzar: string | null; recoger: string | null; pasar?: string | null; tareas?: number[]; foco?: FocoGuardado | null }
export function textoAviso(nuevosAvisos: AvisoSubagente[], nueva: boolean): TextosAviso {
  const sin = nuevosAvisos.filter(a => a.clave.startsWith('sin:'))
  const pasos = nuevosAvisos.filter(a => a.clave.startsWith('pasos:'))
  const fin = nuevosAvisos.filter(a => a.clave.startsWith('fin:'))
  return {
    tareas: nuevosAvisos.flatMap(a => (a.tarea === undefined ? [] : [a.tarea])),
    lanzar: sin.length
      ? `ANTES DE NADA, en este turno y antes de contestar: lanza el subagente de cada tarea en curso que no lo tiene: ${sin.map(a => a.texto).join(', ')}.` +
        (nueva ? ' Sesión nueva: los de la anterior ya no viven.' : '')
      : null,
    recoger: fin.length ? `Subagentes: ${fin.map(a => a.texto).join('; ')}.` : null,
    pasar: pasos.length ? pasos.map(a => a.texto).join(' ') : null,
  }
}

// Interruptor de .sf/proyecto.json: `automatizaciones.avisos_subagentes`, encendido salvo que valga false. Sin el
// archivo o sin la clave, encendido.
async function encendidos($: $, raiz: string): Promise<boolean> {
  try {
    const a = (await leerJson($, `${raiz}/${PROYECTO}`)).automatizaciones as Record<string, unknown> | undefined
    return a?.avisos_subagentes !== false
  } catch {
    return true
  }
}

// Lee la cola y los subagentes y devuelve los textos del aviso, apuntándolo como avisado; null en lo que no hay nada.
export const SIN_AVISO: TextosAviso = { lanzar: null, recoger: null }
export async function leerAvisoSubagentes($: $): Promise<TextosAviso> {
  const raiz = await raizSesion($)
  if (!(await encendidos($, raiz))) return SIN_AVISO
  const { peticiones, foco } = await leerPeticiones($, raiz)
  const { vistos, conLista } = await leerSubagentes($)
  const antes = await read($, avisados)
  const r = nuevos(avisosSubagentes(peticiones, vistos, conLista), antes.claves)
  await update($, avisados, a => ({ ...a, claves: r.claves, nueva: false }))
  await guardarSesion($, raiz, { claves: r.claves })
  return { ...textoAviso(r.nuevos, antes.nueva), foco: focoGuardado(peticiones, foco) }
}

// Tras un /clear o una compactación, lo pendiente se vuelve a avisar.
export async function rearmarAvisosSubagentes($: $): Promise<void> {
  await update($, avisados, a => ({ ...a, claves: [] }))
  await guardarSesion($, await raizSesion($), { claves: [] })
}

// Al cargarse el mod (session.start, también tras /reload-plugins): con el estado recién empezado, lo guardado de esta
// misma sesión en .sf/subagentes.json (tarea 277). Si está, la sesión no es nueva: vuelven los vistos y los avisos
// dados. Si no, es nueva de verdad. Con el estado conservado, nada.
export async function recuperarSubagentes($: $): Promise<void> {
  const antes = await read($, avisados)
  if (antes.sesion) return
  const id = await $.session.id()
  const guardada = await recordarSesion($, await raizSesion($))
  if (guardada?.vistos) await recuperarVistos($, guardada.vistos)
  await update($, avisados, a =>
    a.sesion ? a : guardada ? { claves: guardada.claves ?? [], nueva: false, sesion: id } : { ...a, sesion: id },
  )
}

// ── Arranque solo (tarea 400) ──
// Al abrir la sesión (también al reanudarla), tras /clear y tras compactar, el mod no espera al primer mensaje del
// propietario: si hay tareas en curso sin subagente o subagentes terminados sin recoger, encarga a Claude un turno
// propio con $.prompt.submit, que empieza en cuanto la sesión está quieta. Va como mensaje del plugin, no como del
// propietario: quien abre la sesión ve por qué Claude se pone a trabajar solo. Solo en una sesión con alguien delante
// (no en -p ni en el SDK), con la SF activa y el interruptor `automatizaciones.avisos_subagentes` encendido.
export const FUENTES_ARRANQUE = new Set(['startup', 'resume', 'clear', 'compact'])
// Lo que espera el mod tras el SessionStart antes de encargarlo: que acabe de cargarse (session.start, decidir la sesión).
export const ESPERA_ARRANQUE = 1500
// Cuánto cuenta como «en marcha» un arranque cuyo turno no se ve acabar (si el motor no avisa del final).
export const DURACION_ARRANQUE = 10 * 60_000

// ── El final del arranque: el logo grande y «Ya puedes empezar» (tareas 533 y 538) ──
// Al abrir la sesión (también al reanudarla) y tras /clear, el arranque acaba con el logo de la SF y «Ya puedes
// empezar», para que se vea cuándo ha terminado: con lo que lanzar o recoger, al acabar el turno del arranque, cuando
// todo está lanzado (los subagentes van en segundo plano: no hace falta que terminen); sin nada, en el momento, sin
// gastar un turno. Tras compactar, no: la conversación sigue a medias. Lo pinta el mod, una sola vez, en una fila suya
// al final de la conversación ($.ui.place), con los colores del logo: ni va en el encargo (se vería arriba, al
// enviarlo, en el color de los mensajes del plugin) ni lo escribe Claude (en un bloque de código sale sin color).
export const FUENTES_LOGO = new Set(['startup', 'resume', 'clear'])
export const YA_PUEDES_EMPEZAR = 'Ya puedes empezar.'
export const FILA_LOGO = 'sf-logo-arranque'
const SIN_LOGO = 'el logo de la SF y «Ya puedes empezar» los pone el mod al acabar el turno: no los escribas'

// El encargo del arranque, o null sin nada que hacer. conLogo: que acabe con el logo, que pone el mod.
export function textoArranque(t: TextosAviso, conLogo = false): string | null {
  if (!t.lanzar && !t.recoger && !t.pasar) return null
  const partes = ['Arranque de la SF, sin esperar a que el propietario escriba.']
  if (t.lanzar)
    partes.push(
      t.lanzar.replace(/^ANTES DE NADA, en este turno y antes de contestar: lanza/, 'Lanza') +
        ' Prepara sus encargos y lánzalos todos en segundo plano, a la vez en lo posible, sin otro trabajo antes.',
    )
  if (t.pasar) partes.push(t.pasar)
  if (t.recoger) partes.push(t.recoger)
  const recordatorio = recordatorioFoco(t.foco, t.tareas ?? [])
  if (recordatorio) partes.push(recordatorio)
  partes.push(
    'Si el propietario escribe mientras, atiéndelo en cuanto lo veas y sigue después con lo que falte.',
  )
  if (!conLogo) {
    partes.push('Al acabar, di en una línea qué has lanzado o recogido y espera.')
    return partes.join(' ')
  }
  partes.push(
    'Cuando esté todo lanzado (los subagentes en segundo plano no tienen que terminar) y recogido, di en una línea qué has ' +
      `lanzado, pasado o recogido y acaba el turno (${SIN_LOGO}).`,
  )
  return partes.join(' ')
}

// Pone el logo al final de la conversación. La misma fila si ya está: no se repite.
export async function ponerLogoArranque($: $): Promise<void> {
  const r = await $.ui.place({ id: FILA_LOGO }).catch((err: unknown) => {
    $.ui.log(`logo del arranque: ${String(err)}`, { to: 'debug' })
    return undefined
  })
  if (r && !r.isPlaced) $.ui.log(`logo del arranque sin pintar: ${r.reason}`, { to: 'debug' })
}

// El arranque encargado y aún sin acabar: mientras, los mensajes del propietario no vuelven a mandar lanzar los
// subagentes (los lanzaría dos veces). Acaba con el primer final de turno del principal tras empezar el suyo.
let arranque: { hasta: number; empezado: boolean; logo: boolean } | null = null
export async function arranqueEnMarcha($: $): Promise<boolean> {
  if (arranque && (await $.clock.now()) >= arranque.hasta) arranque = null
  return arranque !== null
}
// Al acabar el turno del arranque, con el logo pedido, lo pone (tarea 538).
export async function arranqueTurnoAcabado($: $): Promise<void> {
  if (!arranque?.empezado) return
  const { logo } = arranque
  arranque = null
  if (logo) await ponerLogoArranque($)
}
export const AVISO_ARRANQUE_EN_MARCHA =
  'El arranque de la SF ya está lanzando los subagentes de las tareas en curso: no los lances otra vez por este mensaje; atiéndelo y sigue con el arranque.'

// Encarga el arranque, si toca. Si el motor no lo admite, lo deja escrito en el prompt para enviarlo con Intro y lo
// dice, y lo avisado vuelve a contar para el siguiente mensaje.
// fuente: la del SessionStart; con una de FUENTES_LOGO, en un proyecto con la SF activa en la sesión y sin una
// incorporación a medias, el arranque acaba con el logo; sin nada que lanzar, el logo solo (tareas 533 y 538).
export async function encargarArranque($: $, fuente?: string): Promise<void> {
  if (!(await $.session.surfaces().catch(() => [] as const)).length) return
  const antes = await read($, avisados)
  const raiz = await raizSesion($)
  const conLogo =
    fuente !== undefined &&
    FUENTES_LOGO.has(fuente) &&
    (await sesionSfActual($)) === 'activa' &&
    (await encendidos($, raiz)) &&
    !(await leerIncorporacion($, raiz).then(i => !!i && !terminada(i), () => false))
  const aviso = await leerAvisoSubagentes($)
  const texto = textoArranque(aviso, conLogo)
  // Sin nada que lanzar ni recoger, el arranque ya ha acabado: el logo, en el momento, sin encargar un turno.
  if (!texto) {
    if (conLogo) await ponerLogoArranque($)
    return
  }
  const hasta = (await $.clock.now()) + DURACION_ARRANQUE
  arranque = { hasta, empezado: false, logo: conLogo }
  const actual = arranque
  let r: Awaited<ReturnType<typeof $.prompt.submit>> | undefined
  try {
    r = await $.prompt.submit({ text: texto })
  } catch (err) {
    $.ui.log(`arranque: ${String(err)}`, { to: 'debug' })
  }
  if (r && !('drop' in r && r.drop !== undefined)) {
    actual.empezado = true
    return
  }
  if (arranque === actual) arranque = null
  // Lo avisado, como antes del arranque: el siguiente mensaje lo lleva, con «Sesión nueva» si lo era.
  await update($, avisados, a => ({ ...a, claves: antes.claves, nueva: antes.nueva }))
  await guardarSesion($, await raizSesion($), { claves: antes.claves }).catch(() => undefined)
  if (r) $.ui.log(`arranque no admitido: ${String(r.drop)}`, { to: 'debug' })
  const borrador = await $.prompt.read().catch(() => ({ text: '' }))
  const escrito = !borrador.text.trim() && (await $.prompt.fill({ text: texto }).catch(() => ({ isFilled: false }))).isFilled
  emergente(
    $,
    escrito
      ? 'Hay tareas en curso sin subagente: te dejo en el prompt el encargo de lanzarlos; pulsa Intro.'
      : 'Hay tareas en curso sin subagente: escribe cualquier cosa y Claude los lanzará.',
    false,
  )
}

// ── Modelo obligatorio al lanzar un subagente (tarea 420; decisiones 339 y 587) ──
// Sin `model`, el subagente hereda sin aviso el del principal, el más caro. El mod deniega el Agent sin modelo, también
// el de un subagente. Un «fork» hereda siempre el modelo del principal e ignora `model`: no se puede especificar.
const CRITERIOS_MODELO = 'Sonnet: pruebas, arreglos localizados, documentos, cambios mecánicos; Opus: diseño, arquitectura, fallos de causa desconocida; Haiku: búsquedas y extracción simples.'

// El motivo del freno si la llamada a Agent no lleva modelo (o es un fork), o null si puede seguir.
export function motivoModeloAgente(e: { model?: unknown; subagent_type?: unknown }): string | null {
  if (typeof e.subagent_type === 'string' && e.subagent_type.trim().toLowerCase() === 'fork') {
    return 'Un subagente «fork» hereda siempre el modelo del principal y no se puede especificar, y crear un subagente sin modelo está prohibido (decisión 587). Lánzalo como agente normal, con `model`. ' + CRITERIOS_MODELO
  }
  if (typeof e.model === 'string' && e.model.trim() !== '') return null
  return 'Prohibido crear un subagente sin especificar el modelo (decisión 587): sin él hereda el del principal, el más caro. Repite la llamada con `model`. ' + CRITERIOS_MODELO
}

// ── El modelo, a la vista en la descripción (decisión 596) ──
// Al lanzarse, «Tarea NN: …» pasa a «Tarea NN (Opus): …», para que el chat, que enseña la descripción del subagente,
// diga con qué modelo se crea, aunque Claude lo olvide. Sin forma «Tarea NN», o con un paréntesis ya tras el número,
// la descripción no cambia (no se duplica). tareaDe (lectura.ts) lee el número igual con las dos formas.
export function nombreModelo(model: string): string {
  const m = model.trim()
  const conocido = /opus|sonnet|haiku/i.exec(m)
  return conocido ? conocido[0][0]!.toUpperCase() + conocido[0].slice(1).toLowerCase() : m
}
export function descripcionConModelo(descripcion: unknown, model: unknown): string | null {
  if (typeof descripcion !== 'string' || typeof model !== 'string' || model.trim() === '') return null
  const m = /^(\s*Tarea\s+\d+)(?!\d)(?!\s*\()(.*)$/is.exec(descripcion)
  return m ? `${m[1]} (${nombreModelo(model)})${m[2]}` : null
}
