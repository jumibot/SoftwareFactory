import { PETICIONES, PROYECTO } from './constantes'
import { nombreCarpeta, raizSesion } from './lectura'
import type { $ } from './lectura'

// ── Un proyecto por sesión (metodología, 2 y 11) ──
// Antes de escribir un archivo (Write, Edit, NotebookEdit), si pertenece a otro proyecto (una carpeta con
// .sf/proyecto.json o la fuente de la SF), se bloquea con el motivo, también si es la SF: ningún proyecto escribe en
// ella (decisión 194). Un worktree
// de git cuenta como su repositorio, esté donde esté: se reconoce por su .git (la carpeta hermana «<proyecto>-wt-NN» que
// propone cola.py encargo, o cualquier otra). Además, por su ruta, cualquier carpeta de <raíz>/.claude/worktrees/<nombre>/
// (donde Claude Code crea los suyos), aunque no se lea su .git. La cola (.sf/peticiones.json) solo la escribe el principal, nunca un subagente.
// Las órdenes de terminal no se analizan: para ellas vale la regla escrita.
export const raicesConocidas = new Map<string, string | null>()

export const normal = (ruta: string) => ruta.replace(/\\/g, '/').replace(/\/+$/, '')
export const igual = (a: string, b: string) => a.toLowerCase() === b.toLowerCase()

// Carpeta del proyecto (con .sf/proyecto.json, también la SF: 299) que contiene la ruta, o null.
export async function proyectoDe($: $, ruta: string): Promise<string | null> {
  const partes = normal(ruta).split('/')
  const vistas: string[] = []
  let hallada: string | null = null
  for (let n = partes.length; n > 1; n--) {
    const dir = partes.slice(0, n).join('/')
    const cache = raicesConocidas.get(dir.toLowerCase())
    if (cache !== undefined) { hallada = cache; break }
    vistas.push(dir)
    if (await $.fs.exists(`${dir}/${PROYECTO}`)) {
      hallada = raizDeWorktree(dir) ?? (await repoDeWorktree($, dir)) ?? dir
      break
    }
  }
  for (const d of vistas) raicesConocidas.set(d.toLowerCase(), hallada)
  return hallada
}

// Los worktrees que crea Claude Code viven en <raíz>/.claude/worktrees/<nombre>: son de <raíz>. Se queda por ellos: se
// reconocen sin leer nada, aunque su .git no se pueda leer. Los de la carpeta hermana los reconoce repoDeWorktree.
// Devuelve <raíz> si dir es uno de ellos o está dentro, o null.
export function raizDeWorktree(dir: string): string | null {
  const m = /^(.+?)\/\.claude\/worktrees\/[^/]+(?:\/|$)/i.exec(normal(dir))
  return m ? m[1]! : null
}

// Un worktree de git es el mismo proyecto que su repositorio: su .git es un archivo
// «gitdir: <repo>/.git/worktrees/<n>». Devuelve <repo>, o null si dir no es un worktree.
export async function repoDeWorktree($: $, dir: string): Promise<string | null> {
  const texto: unknown = await $.fs.read(`${dir}/.git`).catch(() => '')
  const m = /^gitdir:\s*(.+?)\s*$/m.exec(typeof texto === 'string' ? texto : '')
  const repo = m && /^(.+)\/\.git\/worktrees\/[^/]+$/.exec(normal(m[1]!))
  return repo ? repo[1]! : null
}

// La cola de peticiones la escribe solo el principal (metodología, 2): una llamada con agentId viene de un
// subagente.
export function motivoCola(ruta: string, agentId: string | undefined): string | null {
  if (!agentId || !normal(ruta).toLowerCase().endsWith(`/${PETICIONES}`)) return null
  return `Solo el principal escribe la cola (${normal(ruta)}). Pasa al principal lo que haya que anotar en ella.`
}

// La carpeta de la web en caliente (tools/previsualizacion.py, tarea 598) la escribe solo la SF: un cambio hecho ahí no es de
// ninguna tarea. Se reconoce por su nombre y porque es una carpeta de trabajo del repositorio de al lado.
export async function motivoPrevisualizacion($: $, ruta: string): Promise<string | null> {
  const m = /^(.+)\/([^/]+)-previsualizacion\/.+$/i.exec(normal(ruta))
  const repo = m ? await repoDeWorktree($, `${m[1]!}/${m[2]!}-previsualizacion`) : null
  if (!m || !repo || !igual(repo, `${m[1]!}/${m[2]!}`)) return null
  return `${m[2]!}-previsualizacion es la carpeta de la web en caliente: la rehace la SF y nada se cambia en ella. ` +
    'Haz el cambio en la carpeta de trabajo de su tarea: aquí sale solo.'
}

export async function controlarEscritura($: $, ruta: string | undefined, agentId?: string): Promise<string | null> {
  if (!ruta) return null
  const cola = motivoCola(ruta, agentId)
  if (cola) return cola
  const previa = await motivoPrevisualizacion($, ruta)
  if (previa) return previa
  const destino = await proyectoDe($, ruta)
  if (destino === null) return null // fuera de cualquier proyecto: borradores, memoria, temporales
  const raiz = await raizSesion($)
  const propio = (await proyectoDe($, raiz)) ?? raiz
  if (igual(destino, propio)) return null
  return `Un proyecto por sesión: ${normal(ruta)} es de ${nombreCarpeta(destino)} y esta sesión es de ${nombreCarpeta(propio)}. ` +
    `Hazlo en una sesión abierta en ${destino}.`
}

// Aplica el control: si la escritura es de otro proyecto, la bloquea con el motivo.
export async function escribir<E extends { agentId?: string }, R>(
  $: $,
  ruta: string | undefined,
  e: E,
  next: (e: E) => Promise<R>,
): Promise<R | { deny: string }> {
  const motivo = await controlarEscritura($, ruta, e.agentId)
  return motivo ? { deny: motivo } : next(e)
}
