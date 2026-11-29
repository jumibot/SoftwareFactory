import { expect, test } from 'claude-code/testing'
import { arbolDocumentos, paginaConectada, entraEnArbol, temaYNombre } from '../hooks/documentos'
import { tituloDe, titulosDeGrep } from '../hooks/lectura'

// ── El árbol de Documentos del panel (decisión 468): tema y documento, de los .html de develop ──

test('Documentos: entran los .html del proyecto; no las copias de respaldo, las pruebas, lo oculto ni las plantillas', () => {
  for (const r of ['DESARROLLO.html', 'docs/como-funciona-el-panel.html', 'sf/informes/Tipos de tarea.html', 'docs/specs/vision/sprints.html', 'site/index.html'])
    expect(entraEnArbol(r)).toBe(true)
  for (const r of [
    'docs/_respaldo/panel_antes.html',
    'docs/specs/vision/_respaldo/sprints_antes.html',
    'docs/_pruebas/diagramas-flujo.html',
    '.github/x.html',
    'plugins/sf/skills/diagramas/assets/ejemplo-documento.html',
    'web/node_modules/a/index.html',
    'docs/como-funciona-el-panel.md',
  ])
    expect(entraEnArbol(r)).toBe(false)
})

test('Documentos: el tema, por la carpeta, sin docs/, doc/ ni sf/; specs/<fase>, por su fase; el nombre, el resto', () => {
  expect(temaYNombre('DESARROLLO.html')).toEqual({ tema: 'Proyecto', nombre: 'DESARROLLO' })
  expect(temaYNombre('docs/como-funciona-el-panel.html')).toEqual({ tema: 'Documentos', nombre: 'Como funciona el panel' })
  expect(temaYNombre('docs/specs/vision/sprints.html')).toEqual({ tema: 'Visión', nombre: 'Sprints' })
  expect(temaYNombre('sf/informes/Tipos de tarea.html')).toEqual({ tema: 'Informes', nombre: 'Tipos de tarea' })
  expect(temaYNombre('sf/informes/muestras-estilo/muestra-sf/recomendada.html')).toEqual({ tema: 'Informes', nombre: 'Muestras estilo / muestra sf / recomendada' })
  expect(temaYNombre('docs/identidad/catalogo-temas/catalogo-temas.html')).toEqual({ tema: 'Identidad', nombre: 'Catalogo temas / catalogo temas' })
  expect(temaYNombre('site/index.html')).toEqual({ tema: 'Site', nombre: 'Index' })
})

test('Documentos: dos niveles, Proyecto y Documentos primero, los demás temas y los documentos por orden alfabético', () => {
  const arbol = arbolDocumentos([
    'sf/informes/Tipos de tarea.html',
    'docs/specs/vision/sprints.html',
    'docs/_respaldo/x.html',
    'sf/informes/Cuidar lo que se publica.html',
    'docs/como-funciona-el-panel.html',
    'DESARROLLO.html',
    'docs/specs/vision/hombre-orquesta.html',
  ])
  expect(arbol.map(t => t.tema)).toEqual(['Proyecto', 'Documentos', 'Informes', 'Visión'])
  expect(arbol[2]!.documentos).toEqual([
    { ruta: 'sf/informes/Cuidar lo que se publica.html', nombre: 'Cuidar lo que se publica' },
    { ruta: 'sf/informes/Tipos de tarea.html', nombre: 'Tipos de tarea' },
  ])
  expect(arbol[3]!.documentos.map(d => d.nombre)).toEqual(['Hombre orquesta', 'Sprints'])
  expect(arbolDocumentos([])).toEqual([])
})

test('Documentos: una página con preguntas abiertas se reconoce, para abrirla por sf_proxy (456)', () => {
  expect(paginaConectada('<article class="tarjeta pregunta abierta" id="p1">')).toBe(true)
  expect(paginaConectada('<details class="tarjeta con-color pregunta abierta">')).toBe(true)
  expect(paginaConectada('<script type="application/json" id="sf-documento">{}</script>')).toBe(true)
  expect(paginaConectada('<article class="tarjeta pregunta decidida">')).toBe(false)
  expect(paginaConectada('<h1>Informe</h1>')).toBe(false)
  // Un documento de la SF antiguo, sin comentarios: también, para que sf_proxy le añada el kit (decisión 494).
  expect(paginaConectada('<html data-herramientas="buscador"><style data-kit="tools/kit_documentos/herramientas.css"></style>')).toBe(true)
  expect(paginaConectada('<p>Un texto que habla de data-kit="x"</p>')).toBe(false)
})

test('Documentos: el nombre es el título del documento; sin título, el de su ruta', () => {
  const arbol = arbolDocumentos(['docs/specs/vision/sprints.html', 'docs/specs/vision/hombre-orquesta.html'], { 'docs/specs/vision/sprints.html': 'Sprints con objetivo' })
  expect(arbol[0]!.documentos).toEqual([
    { ruta: 'docs/specs/vision/hombre-orquesta.html', nombre: 'Hombre orquesta' },
    { ruta: 'docs/specs/vision/sprints.html', nombre: 'Sprints con objetivo' },
  ])
})

test('Documentos: los títulos, de git grep: el primer <title> de cada uno o, sin él, su <h1>; sin el tipo de documento', () => {
  const salida = [
    'develop:docs/como-funciona-el-panel.html:<title>Cómo funciona el panel · Documento de visión',
    'develop:docs/como-funciona-el-panel.html:<h1 class="titular">Cómo funciona el panel',
    'develop:docs/como-funciona-el-panel.html:<title id="svg-t">Un esquema',
    'develop:sf/informes/sin-title.html:<h1>Sin   título &amp; con h1',
    'develop:docs/vacio.html:<title>',
    'develop:docs/a:b.html:<title>Con dos puntos',
  ].join('\r\n')
  expect(titulosDeGrep(salida)).toEqual({
    'docs/como-funciona-el-panel.html': 'Cómo funciona el panel',
    'sf/informes/sin-title.html': 'Sin título & con h1',
    'docs/a:b.html': 'Con dos puntos',
  })
  expect(tituloDe('  Caf&#233; &#x26; t&eacute; ')).toBe('Café & t&eacute;')
})
