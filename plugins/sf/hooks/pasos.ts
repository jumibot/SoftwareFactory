import { alVerComentarios, comentariosAbiertos, mandarPaso, proxyEncendido } from './proxy'
import type { ComentarioVisto } from './proxy'
import { tareaDe } from './lectura'
import type { $ } from './lectura'

// ── Qué hace el subagente que atiende un comentario (tarea 535, decisión 510) ──
// Mientras un subagente atiende un comentario en curso de una página abierta por sf_proxy, su tarjeta dice en qué anda. Lo
// deduce el mod de las herramientas que usa: nadie tiene que decirlo. A sf_proxy solo va una de estas claves, nunca una
// ruta, una orden ni un texto; la frase la pone el kit.
// Lo que recibe el mod, visto en una sesión real: el tool.call de un subagente trae su agentId; su turn.start, el mismo
// agentId y, en text, el encargo entero, también al retomarlo con SendMessage; su turn.complete, el agentId al acabar. La
// descripción («Tarea NN: …») no va en ninguno: sale de $.agent.list(), por ese id.
// De qué comentario es, solo si se sabe; con duda, nada:
//   1. su encargo (o un mensaje posterior) lleva la referencia de un comentario abierto (c3), de una sola página, y no
//      hay otro comentario en curso entre los que nombra;
//   2. sin ninguna referencia, es el único que trabaja en la tarea de ese documento, y la página tiene un solo comentario
//      abierto, en curso y enviado antes de su encargo.
// Vive en el módulo: tras /reload-plugins no se sabe qué se encargó a los que ya trabajaban, y no se dice nada de ellos.

export type PasoSubagente = 'leyendo' | 'cambiando' | 'regenerando' | 'comprobando'
// Lo mínimo entre dos pasos del mismo comentario: los de en medio no se mandan. Quitarlo no espera.
export const ENTRE_PASOS = 4000

const LEE = /^(cat|head|tail|less|rg|grep|ls|find|type|sed\s+-n|get-content|select-string|get-childitem)\b/
const AJENA = /^(git|echo|cd|rm|cp|mv|mkdir)\b/
const REGENERA = /\b(documento_a_html|decision_to_html|informe_to_html|fundacional_to_html|doc_to_html)\.py\b/
const COMPRUEBA =
  /\bcomprobar\w*\.py\b|\b(pytest|unittest|vitest|jest|tsc|eslint)\b|\bplaywright\s+test\b|\b(npm|pnpm|yarn)\s+(run\s+)?(test|lint|build|check|typecheck)\b|\bclaude\s+plugin\s+(test|validate)\b/

// El paso que dice una herramienta, o null si no dice ninguno (sigue el que hubiera).
export function pasoDe(e: { tool: string; command?: unknown }): PasoSubagente | null {
  if (e.tool === 'Read' || e.tool === 'Grep' || e.tool === 'Glob') return 'leyendo'
  if (e.tool === 'Edit' || e.tool === 'Write' || e.tool === 'NotebookEdit') return 'cambiando'
  if ((e.tool !== 'Bash' && e.tool !== 'PowerShell') || typeof e.command !== 'string') return null
  const partes = e.command.toLowerCase().split(/&&|\|\||[;|\n]/).map(p => p.trim()).filter(p => p && !AJENA.test(p))
  const hace = partes.filter(p => !LEE.test(p))
  if (hace.some(p => REGENERA.test(p))) return 'regenerando'
  if (hace.some(p => COMPRUEBA.test(p))) return 'comprobando'
  return partes.length && !hace.length && !e.command.includes('>') ? 'leyendo' : null
}

// Las referencias de comentario (c3) que nombra un texto.
export function refsDe(texto: string): string[] {
  return [...new Set([...texto.matchAll(/(?<![\p{L}\p{N}_#.])c\d{1,5}(?![\p{L}\p{N}_]|\.\p{L})/gu)].map(m => m[0]))]
}

// Si el texto nombra esa página: el archivo de su documento (.md o .html) o la dirección de la aplicación.
export function nombraPagina(texto: string, c: Pick<ComentarioVisto, 'pagina' | 'aplicacion'>): boolean {
  const t = texto.toLowerCase().replace(/\\/g, '/')
  if (c.aplicacion) return t.includes(c.aplicacion.toLowerCase().replace(/^https?:\/\//, ''))
  const base = c.pagina.toLowerCase().replace(/\\/g, '/').split('/').pop()!.replace(/\.html?$/, '')
  return t.includes(`${base}.md`) || t.includes(`${base}.htm`)
}

const claveDe = (c: { pagina: string; ref: string }) => `${c.pagina}|${c.ref}`
const enCurso = (c: ComentarioVisto) => c.estado === 'en-curso' && !c.citado

// Lo encargado a un subagente en su turno: los comentarios que pueden ser (true, si se sabe cuál es el de esa referencia),
// si nombra alguna referencia y cuándo se le encargó.
export type Encargo = { posibles: Map<string, boolean>; conRef: boolean; t: number }

export function anotarEncargo(previo: Encargo | null, texto: string, comentarios: ComentarioVisto[], t: number): Encargo {
  const r: Encargo = previo ? { ...previo, posibles: new Map(previo.posibles) } : { posibles: new Map(), conRef: false, t }
  for (const ref of refsDe(texto)) {
    r.conRef = true
    // La misma referencia puede estar en varias páginas: vale la de la página que nombra el encargo.
    const suyos = comentarios.filter(c => c.ref === ref)
    const nombrados = suyos.filter(c => nombraPagina(texto, c))
    const otra = !nombrados.length && comentarios.some(c => nombraPagina(texto, c))
    const quedan = nombrados.length ? nombrados : otra ? [] : suyos
    for (const c of quedan) if (c.estado !== 'resuelto') r.posibles.set(claveDe(c), quedan.length === 1)
  }
  return r
}

// El comentario que atiende, o null con cualquier duda. `tarea`: la suya, si es el único que trabaja en ella.
export function comentarioDe(encargo: Encargo, comentarios: ComentarioVisto[], tarea: number | null): ComentarioVisto | null {
  if (encargo.conRef) {
    const suyos = comentarios.filter(c => enCurso(c) && encargo.posibles.has(claveDe(c)))
    return suyos.length === 1 && encargo.posibles.get(claveDe(suyos[0]!)) ? suyos[0]! : null
  }
  if (tarea === null) return null
  const abiertos = comentarios.filter(c => c.tarea === tarea && c.estado !== 'resuelto')
  const c = abiertos[0]
  return abiertos.length === 1 && c && enCurso(c) && c.enviado <= encargo.t ? c : null
}

const encargos = new Map<string, Encargo>()
// El último uso de cada subagente: uno anterior que aún se está mirando no pisa al siguiente.
const usos = new Map<string, number>()
// Lo puesto en cada comentario: de qué subagente es, lo que se quiere y lo último mandado.
type Puesto = { c: ComentarioVisto; dueno: string; quiere: PasoSubagente | null; mandado: PasoSubagente | null; ultimo: number; ocupado: boolean; fallo: boolean; espera: { cancel: () => void } | null }
const puestos = new Map<string, Puesto>()

// Con cada cambio de los comentarios: el paso de uno que ya no está en curso lo ha quitado sf_proxy.
alVerComentarios(() => {
  const vivos = new Set(comentariosAbiertos().filter(enCurso).map(claveDe))
  for (const [k, p] of puestos)
    if (!vivos.has(k)) {
      p.espera?.cancel()
      puestos.delete(k)
    }
})

// Manda lo que se quiere si ha cambiado: una petición a la vez por comentario y con ENTRE_PASOS entre dos.
async function mandar($: $, p: Puesto): Promise<void> {
  if (p.ocupado) return
  p.ocupado = true
  try {
    while (puestos.get(claveDe(p.c)) === p && p.quiere !== p.mandado) {
      const ahora = await $.clock.now()
      const falta = p.quiere === null ? 0 : p.ultimo + ENTRE_PASOS - ahora
      if (falta > 0) {
        p.espera ??= $.clock.after(falta, () => {
          p.espera = null
          void mandar($, p).catch(() => undefined)
        })
        return
      }
      p.espera?.cancel()
      p.espera = null
      const paso = p.quiere
      p.ultimo = ahora
      p.mandado = paso
      p.fallo = !(await mandarPaso($, p.c.pagina, p.c.ref, paso))
    }
    if (p.quiere === null && !p.fallo && puestos.get(claveDe(p.c)) === p) puestos.delete(claveDe(p.c))
  } finally {
    p.ocupado = false
  }
}

function quitarLosDe($: $, agente: string, salvo?: string): void {
  for (const [k, p] of puestos)
    if (p.dueno === agente && k !== salvo) {
      p.quiere = null
      void mandar($, p).catch(() => undefined)
    }
}

// Empieza el turno de un subagente: su encargo. Lo del turno anterior ya no cuenta: lo entregó.
export async function alEncargar($: $, agente: string, texto: string): Promise<void> {
  if (!proxyEncendido()) return
  encargos.set(agente, anotarEncargo(null, texto, comentariosAbiertos(), await $.clock.now()))
}

// Un mensaje (SendMessage, que lo nombra por su id o su nombre) a un subagente que está trabajando se suma a su encargo.
export async function alEscribirle($: $, a: string, texto: string): Promise<void> {
  if (!proxyEncendido() || !refsDe(texto).length) return
  const suyos = (await $.agent.list()).filter(x => x.id === a || x.name === a)
  const id = suyos.length === 1 ? suyos[0]!.id : null
  const previo = id ? encargos.get(id) : undefined
  if (id && previo) encargos.set(id, anotarEncargo(previo, texto, comentariosAbiertos(), previo.t))
}

// La tarea del subagente si es el único que trabaja en ella, o null.
async function tareaUnica($: $, agente: string): Promise<number | null> {
  const vivos = (await $.agent.list()).filter(a => a.status === 'running' || a.status === 'pending' || a.status === 'waiting')
  const suyo = vivos.find(a => a.id === agente)
  const tarea = suyo ? tareaDe(suyo.description) : null
  return tarea !== null && vivos.filter(a => tareaDe(a.description) === tarea).length === 1 ? tarea : null
}

// Un subagente usa una herramienta. No se espera nunca: la herramienta sigue en el acto.
export async function alUsar($: $, agente: string, e: { tool: string; command?: unknown }): Promise<void> {
  const encargo = encargos.get(agente)
  if (!encargo || !proxyEncendido()) return
  const paso = pasoDe(e)
  if (!paso) return
  const uso = (usos.get(agente) ?? 0) + 1
  usos.set(agente, uso)
  const hayQueMirar = !encargo.conRef && comentariosAbiertos().some(c => c.tarea !== null && enCurso(c))
  const tarea = hayQueMirar ? await tareaUnica($, agente).catch(() => null) : null
  if (usos.get(agente) !== uso || encargos.get(agente) !== encargo) return
  const c = comentarioDe(encargo, comentariosAbiertos(), tarea)
  quitarLosDe($, agente, c ? claveDe(c) : undefined)
  if (!c || (c.aplicacion && paso === 'regenerando')) return   // a una aplicación la pone al día su servidor
  const k = claveDe(c)
  let p = puestos.get(k)
  // Dos subagentes con el mismo comentario: cuenta el primero, hasta que acabe.
  if (p && p.dueno !== agente && p.quiere !== null) return
  if (!p) puestos.set(k, (p = { c, dueno: agente, quiere: null, mandado: null, ultimo: -ENTRE_PASOS, ocupado: false, fallo: false, espera: null }))
  p.dueno = agente
  p.quiere = paso
  await mandar($, p)
}

// Acaba el turno de un subagente, también interrumpido: su paso se quita.
export function alAcabarSubagente($: $, agente: string): void {
  encargos.delete(agente)
  usos.delete(agente)
  quitarLosDe($, agente)
}

// Cada minuto, por si el final de uno no se oyó o sf_proxy no contestó: lo de quien ya no trabaja se quita.
export async function repasarPasos($: $): Promise<void> {
  if (!puestos.size) return
  const vivos = new Set((await $.agent.list()).filter(a => a.status === 'running' || a.status === 'pending').map(a => a.id))
  for (const p of puestos.values()) {
    if (!vivos.has(p.dueno)) p.quiere = null
    if (p.fallo) {
      p.fallo = false
      if (p.quiere === null) p.mandado ??= 'leyendo'   // no se sabe qué quedó: se vuelve a quitar
    }
    void mandar($, p).catch(() => undefined)
  }
}
