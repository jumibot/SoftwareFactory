import { atom, read } from 'claude-code'
import type { Estado } from '../types'
import { enCursoRecientes, ordenCola } from './cola'
import { focoGuardado, leerPeticiones, raizSesion } from './lectura'
import type { $ } from './lectura'
import { sfApagada } from './latido'
import { CIRCULOS, lineaFoco, numeroTarea, recordatorioFoco } from './recordatorio'

// No interrumpir al propietario (tarea 372). El mod pone la sugerencia tras un rato sin escribir (decisión 332), el
// freno a los menús con texto a medio escribir (333) y, con el foco guardado en la cola («cola.py foco N», tarea 436),
// el recordatorio de que lo que traen sus avisos de otras tareas va como off-topic (decisión 357, 9 y 10).

const estado = atom({ plugin: 'sf', key: 'estado' } as const, null, {
  shape: 'estado-20',
})

// A los 10 minutos sin ningún prompt desde el último turno del principal (decisión 332).
export const ESPERA_SUGERENCIA = 10 * 60_000

// Cada turno que empieza o acaba y cada prompt del propietario abren una vuelta nueva: el temporizador de una vuelta
// pasada ya no sugiere nada.
let vuelta = 0

// Lo pendiente, como pregunta: la tarea de la rama activa si está en curso; si no, la en curso que cambió la última.
// Sin ninguna en curso, nada.
// Con el foco guardado en la cola y en curso, el foco (tarea 436).
export function textoSugerencia(est: Estado | null): string | null {
  if (!est || est.tipo === 'sin-sf') return null
  const enCurso = enCursoRecientes(est)
  const rama = est.rama && !est.rama.separada ? est.rama.nombre : null
  const p = enCurso.find(x => x.id === est.foco) ?? enCurso.find(x => rama !== null && x.rama === rama) ?? enCurso[0]
  return p ? `¿Seguimos con «${p.texto}» (${numeroTarea(p.id)})?` : null
}

// El número de una tarea en el chat (tarea 417), la línea del foco y el recordatorio, en recordatorio.ts (tarea 436).
export { lineaFoco, numeroTarea, recordatorioFoco }

// Al empezar la sesión (también al reanudarla), tras /clear y tras compactar, la línea del foco guardado en la cola,
// para que Claude lo tenga aunque la conversación lo haya perdido (decisión 382); sin foco, o en un subagente, null.
const FUENTES_FOCO = new Set(['startup', 'resume', 'clear', 'compact'])
export function textoFocoInicial(foco: { id: number; texto: string } | null): string | null {
  return foco ? `Foco guardado en la cola: ${lineaFoco(foco)}. Es el foco hasta que el propietario lo cambie (cola.py foco).` : null
}
export async function contextoFoco($: $, e: { source: string; agent_id?: string }): Promise<string | null> {
  if (!FUENTES_FOCO.has(e.source) || e.agent_id) return null
  const { peticiones, foco } = await leerPeticiones($, await raizSesion($))
  return textoFocoInicial(focoGuardado(peticiones, foco))
}

// Un turno del principal empieza o el propietario escribe: la sugerencia pendiente ya no va.
export function cancelarSugerencia(): void {
  vuelta++
}

// Al acabar un turno del principal: si en ESPERA_SUGERENCIA no llega ningún prompt, la sugerencia en la caja del prompt,
// en gris y sin enviarla (Tab para tomarla), y solo con la caja vacía: no pisa lo que esté escribiendo.
export function armarSugerencia($: $): void {
  const mia = ++vuelta
  $.clock.after(ESPERA_SUGERENCIA, () => void sugerirPendiente($, mia).catch(() => undefined))
}

async function sugerirPendiente($: $, mia: number): Promise<boolean> {
  if (mia !== vuelta) return false
  if (await sfApagada($).catch(() => true)) return false
  const texto = textoSugerencia(await read($, estado))
  if (!texto || (await borrador($))) return false
  return (await $.prompt.suggest({ text: texto })).isShown
}

async function borrador($: $): Promise<boolean> {
  const b = await $.prompt.read().catch(() => null)
  return !!b && typeof b.text === 'string' && b.text.trim() !== ''
}

export const MENU_CON_BORRADOR =
  'El propietario tiene un mensaje a medio escribir en la caja del prompt: un menú ahora lo cortaría (decisión 333). ' +
  'No abras el menú: deja la pregunta en una línea al final de tu respuesta.'

// El principal no abre un menú con texto a medio escribir en la caja del prompt (decisión 333): el motivo, o null.
export async function frenarMenu($: $): Promise<string | null> {
  return (await borrador($)) ? MENU_CON_BORRADOR : null
}

// ── El foco, puesto por el mod (tarea 579, decisión 588) ──
// Sin foco, el foco es la primera tarea abierta que el propietario nombra por su número. Claude lo hace por la regla,
// pero depende de que la recuerde: el mod lo guarda antes de que conteste, con la misma orden («cola.py foco N»).
// Nombra una tarea: «la 550», «tarea 550», «T550», «#550» y los dígitos en círculo («T❺ ❺ ⓿ », «❺ ❺ ⓿ »). Con un
// número pegado a otro (un puerto, 5173:80), una fecha, una versión (1.2), una ruta o dirección, una medida (550 MB) o
// letras detrás, no. Las decisiones («la decisión 588») no llevan «la» pegado al número: no cuentan.
const UNIDADES = '%|°|€|\\$|px|ms|seg|kb|mb|gb|tb|hz|khz|mhz|ghz|km|cm|mm|kg|fps|rpm|mins?|minutos?|horas?|d[ií]as?|segundos?|euros?|p[ií]xeles|bytes?'
const CIRC = `[${CIRCULOS}](?:\\s?[${CIRCULOS}])*`
const MENCION = new RegExp(
  `(?<![\\p{L}\\p{N}_/\\\\.:#&?=@-])(?:(?:(?:la|tareas?)\\s+(?:T|#)?|T|#)(?:(${CIRC})|(\\d{1,6}))|(${CIRC}))`,
  'giu',
)
// Detrás del número: otro dígito unido por un signo (versión, fecha, hora, puerto, ruta), letras, o una medida.
const DESPUES = new RegExp(`^(?:[.,:;/\\\\-][\\d${CIRCULOS}]|[\\p{L}\\p{N}_]|\\s*(?:${UNIDADES})(?![\\p{L}\\p{N}]))`, 'iu')
export function tareasNombradas(texto: string): number[] {
  const r: number[] = []
  for (const m of texto.matchAll(MENCION)) {
    // La «T» sola va en mayúscula: «t5» no es una tarea.
    if (m[0][0] === 't' && m[0][1] !== 'a') continue
    const circulos = m[1] ?? m[3]
    const crudo = circulos ? [...circulos.replace(/\s/g, '')].map(c => [...CIRCULOS].indexOf(c)).join('') : m[2]!
    if (DESPUES.test(texto.slice((m.index ?? 0) + m[0].length))) continue
    r.push(Number(crudo))
  }
  return r
}

// Un mensaje del propietario sin foco guardado: pone el foco en la primera tarea abierta que nombra y devuelve la línea
// para el contexto del turno. Con foco, sin nada que nombrar o con la cola sin poder escribirse, null: el turno sigue igual.
const ABIERTAS = new Set(['en-cola', 'en-curso', 'en-observacion'])
export async function ponerFocoNombrado($: $, texto: string): Promise<string | null> {
  const nombradas = tareasNombradas(texto)
  if (!nombradas.length) return null
  const { peticiones, foco } = await leerPeticiones($, await raizSesion($))
  if (foco !== null) return null
  const p = nombradas.map(n => peticiones.find(x => x.id === n && ABIERTAS.has(x.estado))).find(x => x !== undefined)
  if (!p) return null
  const r = await ordenCola($, ['foco', String(p.id)]).catch(() => null)
  if (!r?.ok) return null
  return `Foco puesto por el mod, porque el propietario nombra la tarea y no había foco: ${lineaFoco(p)}. Es el foco hasta que el propietario lo cambie (cola.py foco).`
}
