import { CLI_TEMA } from './constantes'
import { abrirPagina } from './proxy'
import { CANDIDATOS_PYTHON, detectarPython } from './python'
import type { $ } from './lectura'

// ── Los documentos del proyecto en el panel (decisión 468) ──
// El árbol de la sección Documentos: dos niveles, tema y documento. Entran los .html que hay en develop (los lee la
// lectura del panel con git ls-tree, sin copiarlos), salvo los que no son documentos del proyecto: las copias de
// respaldo y las pruebas (carpetas que empiezan por «_»), lo oculto («.») y las plantillas y ejemplos de un plugin o
// una skill (carpetas «assets») o de dependencias (node_modules). El tema es la carpeta, sin docs/, doc/ ni sf/ delante;
// el documento, su título (el de su <title> o su <h1>) o, sin él, el resto de la ruta, sin .html. Se mantiene solo:
// un documento nuevo en develop sale en su tema.

export function entraEnArbol(ruta: string): boolean {
  if (!/\.html?$/i.test(ruta)) return false
  return !ruta.split('/').slice(0, -1).some(p => p.startsWith('_') || p.startsWith('.') || p === 'assets' || p === 'node_modules')
}

// Cómo se llama un tema por su carpeta: los de la metodología, con su nombre; los demás, la carpeta con mayúscula.
const NOMBRES_TEMA: Record<string, string> = {
  vision: 'Visión',
  especificacion: 'Especificación',
  interfaz: 'Interfaz',
  tecnica: 'Técnica',
  planificacion: 'Planificación',
  decisiones: 'Decisiones',
  informes: 'Informes',
  identidad: 'Identidad',
}
const conMayuscula = (t: string) => t.charAt(0).toUpperCase() + t.slice(1)
const legible = (t: string) => t.replace(/[-_]+/g, ' ').trim()

// El tema y el nombre de un documento por su ruta. Fuera de carpeta, «Proyecto»; directamente en docs/, doc/ o sf/,
// «Documentos». specs/<fase> cuenta como un solo nivel: su fase es el tema (docs/specs/vision → Visión).
export function temaYNombre(ruta: string): { tema: string; nombre: string } {
  const partes = ruta.split('/')
  const archivo = partes.pop()!.replace(/\.html?$/i, '')
  const conPrefijo = ['docs', 'doc', 'sf'].includes(partes[0] ?? '')
  if (conPrefijo) partes.shift()
  if (partes[0] === 'specs' && partes.length > 1) partes.shift()
  const carpeta = partes.shift()
  const tema = carpeta === undefined ? (conPrefijo ? 'Documentos' : 'Proyecto') : (NOMBRES_TEMA[carpeta] ?? conMayuscula(legible(carpeta)))
  return { tema, nombre: conMayuscula(legible([...partes, archivo].join(' / '))) }
}

export type TemaArbol = { tema: string; documentos: { ruta: string; nombre: string }[] }

// Los documentos por tema: primero Proyecto y Documentos, después los demás por orden alfabético; en cada tema, por
// nombre. Lo que no entra en el árbol (entraEnArbol) no sale.
export function arbolDocumentos(rutas: string[], titulos: Record<string, string> = {}): TemaArbol[] {
  const porTema = new Map<string, { ruta: string; nombre: string }[]>()
  for (const ruta of rutas.filter(entraEnArbol)) {
    const { tema, nombre: deRuta } = temaYNombre(ruta)
    const nombre = titulos[ruta]?.trim() || deRuta
    ;(porTema.get(tema) ?? porTema.set(tema, []).get(tema)!).push({ ruta, nombre })
  }
  const primero = ['Proyecto', 'Documentos']
  const orden = (t: string) => (primero.includes(t) ? primero.indexOf(t) : primero.length)
  return [...porTema.entries()]
    .sort(([a], [b]) => orden(a) - orden(b) || a.localeCompare(b, 'es'))
    .map(([tema, documentos]) => ({ tema, documentos: documentos.sort((x, y) => x.nombre.localeCompare(y.nombre, 'es')) }))
}

// Una página conectada: la que lleva los datos del documento para el kit de respuestas y comentarios (#sf-documento,
// tarea 475), fichas de preguntas abiertas, o cualquier documento de la SF (lleva algún data-kit) aunque sea antiguo:
// sf_proxy le añade al servirlo lo que le falte del kit (decisión 494). Se abre por sf_proxy, con su token nuevo
// (decisiones 434 y 456), nunca desde el disco: así se contestan sus preguntas y se comenta.
export function paginaConectada(html: string): boolean {
  return /<script\b[^>]*\bid="sf-documento"/.test(html) || /<(?:article|details) class="tarjeta[^"]*\bpregunta abierta\b/.test(html)
    || /<(?:style|script)\b[^>]*\sdata-kit="/.test(html)
}

// Abre por sf_proxy una página conectada que abre el panel (Abrir, Activar rama y el árbol de Documentos, decisión
// 456): `archivo`, la copia con el tema del proyecto; `raiz`, la carpeta de la que carga sus recursos; `nombre`, su ruta
// en el proyecto, como se nombra en el chat y en lo que la página manda (respuestas y comentarios); `documento`, su
// archivo en el proyecto, para que la página lo siga cuando se regenere (tarea 531).
export type PaginaConectada = { archivo: string; raiz: string; nombre: string; documento?: string }
export async function abrirConectada($: $, pagina: PaginaConectada): Promise<{ ok: boolean; mensaje: string }> {
  return abrirPagina($, pagina.archivo, { raiz: pagina.raiz, nombre: pagina.nombre, documento: pagina.documento })
}

// Pone el tema del proyecto (su identidad, decisión 468) a las copias de `archivos`, con tools/tema_proyecto.py:
// `identidad`, la carpeta donde están docs/identidad/ (la copia, con lo de la rama o de develop, o el proyecto).
// Devuelve null si lo ha puesto, o el motivo si no: entonces el documento se abre tal cual.
export async function ponerTemaProyecto($: $, identidad: string, proyecto: string, archivos: string[]): Promise<string | null> {
  if (!archivos.length) return null
  const argv = ['-I', '-X', 'utf8', `${$.plugin.root}/${CLI_TEMA}`, '--identidad', identidad, '--proyecto', proyecto, ...archivos]
  let error = 'no hay Python'
  const python = await detectarPython($).catch(() => null)
  for (const exe of python ? [python] : CANDIDATOS_PYTHON) {
    const r = await $.process.run([exe, ...argv], { cwd: proyecto, timeoutMs: 60_000 }).catch((err: unknown) => {
      error = String(err)
      return null
    })
    if (r === null) continue
    try {
      const j = JSON.parse(r.stdout.trim().split(/\r?\n/).at(-1) ?? '') as { ok?: unknown; error?: unknown }
      if (j.ok === true) return null
      return typeof j.error === 'string' ? j.error : 'tema_proyecto.py no lo ha puesto'
    } catch {
      error = (r.stderr.trim() || r.stdout.trim() || `sale con ${String(r.exitCode)}`).split(/\r?\n/).at(-1)!
    }
  }
  return error
}
