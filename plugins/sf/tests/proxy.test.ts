import { expect, mock, test } from 'claude-code/testing'
import type { TestBody } from 'claude-code/testing'
import { diceLaPrevia, asegurarHerramienta, avisoKitAnadido, CADUCAN_PAGINAS, CLAVE_PAGINAS, entradaPaginas, leerGuardadas, SOLO_PRINCIPAL, AVISO_ACABA, AVISO_EMPIEZA, CLAVE_PUERTOS, ESPEC_PAGINA, ESPERA_PROXY, leerLinea, mensajePeticion, TOOL_PAGINA } from '../hooks/proxy'
import { PRUEBA_PYTHON } from '../hooks/python'
import { claveIncorporacion } from '../hooks/lectura'
import { ENTRE_PASOS, anotarEncargo, comentarioDe, pasoDe, refsDe } from '../hooks/pasos'
import type { ComentarioVisto } from '../hooks/proxy'

// ── sf_proxy desde el mod (tarea 475, decisiones 416, 417 y 434): encenderlo al abrir la primera página interactiva,
// registrarla y abrir su dirección, pasar cada petición al chat como mensaje del propietario con el nombre de la
// página, acusar dónde quedó y pararlo con la sesión. Claude abre la página con la herramienta del mod
// (mcp__sf__abrir_pagina), que también le manda avisos; /sf_abrir usa el mismo código. Una página conectada nunca se
// abre desde el disco ──

const RAIZ = 'C:/proj'
const CLAVE = claveIncorporacion(RAIZ)
const INFORME = 'sf/informes/Un informe.html'
const PUERTO = 51234
const URL_PAGINA = `http://127.0.0.1:${String(PUERTO)}/p/tok/sf/informes/Un%20informe.html`
const CABECERA = 'Desde la página «Un informe» (sf/informes/Un informe.html), enviado por sf_proxy (petición 1, POST /api/respuestas):'

type Motor = Parameters<TestBody>
type Peticion = { tipo: 'peticion'; id: number; pagina: string; ruta: string; metodo: string; camino: string; n: number; cuerpo: string }
// python: si responde a la prueba del intérprete; listo: si el hijo dice que escucha; drop: el motor no admite el
// encargo (tras Esc); guardado: lo que hay en $.store; navegador: si abre lo que se le da; avisadas: cuántas páginas
// reciben un aviso.
type Opciones = { python?: boolean; listo?: boolean; drop?: boolean; guardado?: Record<string, unknown>; navegador?: boolean; avisadas?: number; reutilizada?: boolean; kitAnadido?: string[]; sinCitar?: string[]; registro?: Record<string, unknown>; proyecto?: string; git?: Record<string, string>; ensena?: string; colgado?: boolean }

// Un sf_proxy de mentira: cada $.process.spawn es un hijo cuyas líneas manda el caso (escribir), que dice que escucha
// si listo, y que sabe si el mod lo ha cerrado. $.http.fetch responde como sus rutas /_mod/.
function preparar([, on]: Motor, { python = true, listo = true, drop = false, guardado = {}, navegador = true, avisadas = 1, reutilizada = false, kitAnadido = [], sinCitar, registro, proyecto, git = {}, ensena, colgado = false }: Opciones = {}) {
  const reloj = mock.clock(on, { now: Date.parse('2026-11-27T12:00:00Z') })
  mock.env(on, { OS: 'Windows_NT', USERPROFILE: 'C:/home' })
  on('store.get', (_, e) => ({ value: guardado[e.key] as never }))
  on('store.set', (_, e) => {
    guardado[e.key] = e.value
    return { value: undefined }
  })
  on('session.root', () => ({ value: RAIZ }))
  on('session.cwd', () => ({ value: RAIZ }))
  on('session.id', () => ({ value: 'sesion-1' }))
  on('session.end', (_, e) => ({ sessionId: e.sessionId }) as never)
  on('turn.start', (_, e) => ({ turnId: e.turnId }))
  on('turn.complete', (_, e) => ({ text: e.answer }))
  const deGit = (ruta: string) => git[ruta.replace(/\\/g, '/')]
  const esProyecto = (ruta: string) => !!proyecto && ruta.replace(/\\/g, '/').toLowerCase().endsWith('/proj/.sf/proyecto.json')
  on('fs.exists', (_, e) => ({ value: esProyecto(e.path) || deGit(e.path) !== undefined }))
  on('fs.read', (_, e) => {
    if (esProyecto(e.path)) return { value: JSON.stringify({ proyecto }) } as never
    if (deGit(e.path) !== undefined) return { value: deGit(e.path) } as never
    throw new Error('no existe')
  })
  on('fs.write', () => ({ value: undefined }))
  on('ui.log', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }) as never)
  const abiertos: string[][] = []
  on('process.run', (_, e) => {
    const { argv } = e as { argv: readonly string[] }
    if (argv[2] === '-c' && argv[3] === PRUEBA_PYTHON) {
      if (!python) throw new Error(`no existe ${argv[0]!}`)
      return { value: { exitCode: 0, stdout: 'sf-python 3 13\n', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
    }
    abiertos.push([...argv])
    return { value: { exitCode: navegador ? 0 : 1, stdout: '', stderr: navegador ? '' : 'sin navegador', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  // Cada hijo acaba si el mod deja de leerlo (return(), que aborta la señal del hook, como lo mata el motor) o si
  // sale solo (acabar: sf_proxy, tras /_mod/parar).
  const hijos: { argv: readonly string[]; input?: string; cerrado: boolean; escribir: (texto: string) => void; acabar: () => void }[] = []
  on('process.spawn', async function* (_, e, next) {
    const cola: string[] = []
    let avisar: (() => void) | null = null
    let fin = false
    const hijo = {
      argv: e.argv,
      input: e.input,
      cerrado: false,
      escribir: (texto: string) => {
        cola.push(texto)
        avisar?.()
      },
      acabar: () => {
        fin = true
        avisar?.()
      },
    }
    next.signal.addEventListener('abort', hijo.acabar)
    hijos.push(hijo)
    if (listo) cola.push(`${JSON.stringify({ tipo: 'listo', puerto: PUERTO, clave: 'clave-del-mod' })}\n`)
    try {
      while (!fin) {
        while (cola.length) yield { stream: 'stdout' as const, text: cola.shift()! }
        if (!fin) await new Promise<void>(res => (avisar = res))
        avisar = null
      }
    } finally {
      hijo.cerrado = true
    }
    return { value: { code: 0, signal: null } }
  })
  const pedidos: { url: string; cabeceras: Record<string, string>; cuerpo: Record<string, unknown> }[] = []
  on('http.fetch', (_, e) => {
    const cuerpo = JSON.parse(typeof e.init?.body === 'string' ? e.init.body : '{}') as Record<string, unknown>
    pedidos.push({ url: e.url, cabeceras: { ...(e.init?.headers as Record<string, string>) }, cuerpo })
    if (colgado && e.url.endsWith('/_mod/paso')) return new Promise<never>(() => undefined)
    if (e.url.endsWith('/_mod/parar')) for (const h of hijos) h.acabar()
    const datos = e.url.endsWith('/_mod/registrar') ? (registro ?? { url: URL_PAGINA, token: 'tok', reutilizada, kitAnadido, ...(ensena ? { ensena } : {}) }) : e.url.endsWith('/_mod/aviso') ? { paginas: avisadas, ...(sinCitar ? { sinCitar } : {}) } : { ok: true }
    return { value: { status: 200, ok: true, headers: {}, text: JSON.stringify(datos) } as never }
  })
  const prompts: string[] = []
  const rellenos: string[] = []
  on('prompt.submit', (_, e) => {
    prompts.push(e.text)
    return drop ? ({ drop: 'interrumpido' } as never) : { text: e.text }
  })
  on('prompt.read', () => ({ value: { text: '' } }) as never)
  on('prompt.fill', (_, e) => {
    rellenos.push(e.text)
    return { isFilled: true }
  })
  return { reloj, guardado, abiertos, hijos, pedidos, prompts, rellenos }
}

const orden = ([$]: Motor, command: string, args = '') => $.command.run({ command, args } as never)
const abrir = async (m: Motor, args = INFORME) => (await orden(m, 'sf_abrir', args)).text
// Claude llama a la herramienta de las páginas, como lo haría el modelo.
type Llamada = { result?: unknown; text?: string; isError?: true; deny?: string }
const herramienta = ([$]: Motor, entrada: Record<string, unknown>) => $.tool.call({ tool: TOOL_PAGINA, ...entrada } as never) as Promise<Llamada>
const cerrarSesion = ([$]: Motor) => $.session.end({ reason: 'clear', sessionId: 'sesion-1' } as never)

const peticion = (cuerpo: string, n = 1, id = 1): Peticion => ({
  tipo: 'peticion',
  id,
  pagina: 'Un informe',
  ruta: INFORME,
  metodo: 'POST',
  camino: '/api/respuestas',
  n,
  cuerpo,
})

test('sf_proxy: abrir la primera página lo enciende, la registra y abre su dirección con el token', async (...m) => {
  const a = preparar(m)
  expect(await abrir(m)).toBe('Abierta conectada a esta sesión: sf/informes/Un informe.html.')
  expect(a.hijos).toHaveLength(1)
  expect(a.hijos[0]!.argv.slice(0, 4)).toEqual(['python', '-I', '-X', 'utf8'])
  expect(a.hijos[0]!.argv.at(-1)).toMatch(/\/tools\/sf_proxy\.py$/)
  expect(JSON.parse(a.hijos[0]!.input!)).toEqual({ puerto: 0, registro: `C:/home/.claude/sf/sf_proxy-${CLAVE}.jsonl`, proyecto: RAIZ })
  // Registra la página con la clave del mod, por 127.0.0.1, y con su nombre relativo al proyecto.
  expect(a.pedidos[0]!.url).toBe(`http://127.0.0.1:${String(PUERTO)}/_mod/registrar`)
  expect(a.pedidos[0]!.cabeceras['X-SF-Clave']).toBe('clave-del-mod')
  expect(a.pedidos[0]!.cuerpo).toEqual({ archivo: `${RAIZ}/${INFORME}`, nombre: INFORME })
  // La dirección va tal cual al navegador, sin cambiar sus barras.
  expect(a.abiertos).toEqual([['rundll32', 'url.dll,FileProtocolHandler', URL_PAGINA]])
  // El puerto queda guardado para el proyecto.
  expect(a.guardado[CLAVE_PUERTOS]).toEqual({ [CLAVE]: PUERTO })
  // La siguiente apertura usa el mismo sf_proxy, con otro registro (otro token); con una ruta absoluta, igual.
  await abrir(m, `"${RAIZ}/${INFORME}"`)
  expect(a.hijos).toHaveLength(1)
  expect(a.pedidos.filter(p => p.url.endsWith('/_mod/registrar')).map(p => p.cuerpo)).toEqual([
    { archivo: `${RAIZ}/${INFORME}`, nombre: INFORME },
    { archivo: `${RAIZ}/${INFORME}`, nombre: INFORME },
  ])
  await cerrarSesion(m)
})

test('sf_proxy: un documento de otro worktree del repositorio se nombra por su ruta en el proyecto, y dice qué versión enseña (531)', async (...m) => {
  const git: Record<string, string> = {
    'C:/proj/.git/HEAD': 'ref: refs/heads/develop',
    'C:/wt/.git': 'gitdir: C:/proj/.git/worktrees/wt',
    'C:/proj/.git/worktrees/wt/commondir': '../..',
    'C:/ajeno/.git/HEAD': 'ref: refs/heads/main',
  }
  const a = preparar(m, { git, reutilizada: true, ensena: 'C:\\wt\\sf\\informes\\Un informe.html' })
  expect(await abrir(m, `"C:/wt/${INFORME}"`)).toContain(`Enseña la última versión regenerada, la de C:/wt/${INFORME}.`)
  await abrir(m, `"C:/ajeno/${INFORME}"`)
  expect(a.pedidos.filter(p => p.url.endsWith('/_mod/registrar')).map(p => p.cuerpo.nombre)).toEqual([INFORME, 'Un informe.html'])
  await cerrarSesion(m)
})

test('sf_proxy: pide el puerto guardado del proyecto', async (...m) => {
  const a = preparar(m, { guardado: { [CLAVE_PUERTOS]: { [CLAVE]: 4321, otro: 1 } } })
  await abrir(m)
  expect(JSON.parse(a.hijos[0]!.input!).puerto).toBe(4321)
  expect(a.guardado[CLAVE_PUERTOS]).toEqual({ [CLAVE]: PUERTO, otro: 1 })
  await cerrarSesion(m)
})

test('sf_proxy: una petición llega al chat como mensaje del propietario con el nombre de la página, y se acusa', async (...m) => {
  const a = preparar(m)
  await abrir(m)
  // Una línea partida en dos trozos, y un latido en el mismo trozo que el final de la primera.
  const linea = JSON.stringify(peticion('{"elegidas": {"p7": "A"}}'))
  a.hijos[0]!.escribir(linea.slice(0, 20))
  a.hijos[0]!.escribir(`${linea.slice(20)}\n${JSON.stringify({ tipo: 'latido' })}\n`)
  await a.reloj.settle()
  expect(a.prompts).toEqual([`${CABECERA}\n\n{"elegidas": {"p7": "A"}}`])
  const acuse = a.pedidos.find(p => p.url.endsWith('/_mod/acuse'))!
  expect(acuse.cuerpo).toEqual({ id: 1, estado: 'en-el-chat' })
  expect(acuse.cabeceras['X-SF-Clave']).toBe('clave-del-mod')
  await cerrarSesion(m)
})

test('sf_proxy: la página sabe cuándo Claude empieza y acaba lo que envió (avisos de Claude)', async (...m) => {
  const a = preparar(m)
  await abrir(m)
  a.hijos[0]!.escribir(`${JSON.stringify(peticion(JSON.stringify({ texto: 'Respuestas: A.' })))}
`)
  await a.reloj.settle()
  const avisos = () => a.pedidos.filter(p => p.url.endsWith('/_mod/aviso')).map(p => p.cuerpo)
  // Un turno que no trae la petición no avisa; el que la trae, sí, y al acabar ese turno, otra vez.
  await m[0].turn.start({ text: 'otra cosa', turnId: 't0' })
  await m[0].turn.complete({ turnId: 't0', answer: '', durationMs: 1, isAborted: false, reason: 'answer' } as never)
  expect(avisos()).toEqual([])
  await m[0].turn.start({ text: `${CABECERA}

Respuestas: A.`, turnId: 't1' })
  expect(avisos()).toEqual([{ id: 1, texto: AVISO_EMPIEZA }])
  await m[0].turn.complete({ turnId: 't1', answer: '', durationMs: 1, isAborted: false, reason: 'answer' } as never)
  expect(avisos()).toEqual([{ id: 1, texto: AVISO_EMPIEZA }, { id: 1, texto: AVISO_ACABA }])
  // Una vez: el turno siguiente con el mismo texto ya no avisa.
  await m[0].turn.start({ text: `${CABECERA}

Respuestas: A.`, turnId: 't2' })
  expect(avisos()).toHaveLength(2)
  await cerrarSesion(m)
})

test('sf_proxy: tras Esc, el mensaje queda escrito en el prompt y se acusa así', async (...m) => {
  const a = preparar(m, { drop: true })
  await abrir(m)
  a.hijos[0]!.escribir(`${JSON.stringify(peticion(JSON.stringify({ texto: 'Respuestas al informe «Un informe»: A.' })))}\n`)
  await a.reloj.settle()
  expect(a.rellenos).toEqual([`${CABECERA}\n\nRespuestas al informe «Un informe»: A.`])
  expect(a.pedidos.find(p => p.url.endsWith('/_mod/acuse'))!.cuerpo).toEqual({ id: 1, estado: 'en-el-prompt' })
  await cerrarSesion(m)
})

test('sf_proxy: se para al cerrar la sesión o con /clear, y la siguiente apertura lo levanta de nuevo', async (...m) => {
  const a = preparar(m)
  await abrir(m)
  await cerrarSesion(m)
  await a.reloj.settle()
  expect(a.pedidos.at(-1)!.url).toBe(`http://127.0.0.1:${String(PUERTO)}/_mod/parar`)
  expect(a.hijos[0]!.cerrado).toBe(true)
  // Parado, pararlo otra vez no hace nada.
  await cerrarSesion(m)
  expect(a.pedidos.filter(p => p.url.endsWith('/_mod/parar'))).toHaveLength(1)
  await abrir(m)
  expect(a.hijos).toHaveLength(2)
  expect(a.hijos[1]!.cerrado).toBe(false)
  await cerrarSesion(m)
})

test('sf_proxy: /sf_forzar_inactiva lo para', async (...m) => {
  const a = preparar(m)
  await abrir(m)
  await orden(m, 'sf_forzar_inactiva')
  await a.reloj.settle()
  expect(a.pedidos.at(-1)!.url).toMatch(/\/_mod\/parar$/)
  expect(a.hijos[0]!.cerrado).toBe(true)
})

test('sf_proxy: sin Python no la abre, tampoco desde el disco (decisión 434)', async (...m) => {
  const a = preparar(m, { python: false })
  expect(await abrir(m)).toBe(
    'No se ha podido abrir sf/informes/Un informe.html conectada (no hay Python 3.9 o posterior). Una página conectada solo se abre por sf_proxy, nunca desde el disco.',
  )
  expect(a.hijos).toHaveLength(0)
  expect(a.abiertos).toEqual([])
})

test('sf_proxy: si el hijo no dice que escucha a tiempo, se cierra y no se abre nada', async (...m) => {
  const a = preparar(m, { listo: false })
  const abriendo = abrir(m)
  await a.reloj.settle()
  await a.reloj.advance(ESPERA_PROXY)
  expect(await abriendo).toMatch(/^No se ha podido abrir sf\/informes\/Un informe\.html conectada \(sf_proxy no ha respondido\)/)
  expect(a.hijos[0]!.cerrado).toBe(true)
  expect(a.abiertos).toEqual([])
})

// ── La herramienta de las páginas (decisión 434) ──

test('herramienta: se declara con la ruta o la url de una aplicación y el aviso opcional, a la vista desde el principio', () => {
  expect(TOOL_PAGINA).toBe('mcp__sf__abrir_pagina')
  expect(ESPEC_PAGINA.name).toBe('abrir_pagina')
  expect(ESPEC_PAGINA.isDeferred).toBe(false)
  expect('required' in ESPEC_PAGINA.inputSchema).toBe(false)
  expect(Object.keys(ESPEC_PAGINA.inputSchema.properties)).toEqual(['ruta', 'url', 'aplicacion', 'carpeta', 'aviso', 'para', 'ref', 'estado', 'estimacion'])
})

test('herramienta: enciende sf_proxy, registra la página, abre el navegador por el proxy y devuelve nombre y dirección', async (...m) => {
  const a = preparar(m)
  const r = await herramienta(m, { ruta: INFORME })
  expect(r.result).toBe(`Abierta conectada a esta sesión: ${INFORME}.\nPágina: ${INFORME}\nDirección: ${URL_PAGINA}`)
  expect(a.hijos).toHaveLength(1)
  expect(a.pedidos.map(p => p.cuerpo)).toEqual([{ archivo: `${RAIZ}/${INFORME}`, nombre: INFORME }])
  expect(a.abiertos).toEqual([['rundll32', 'url.dll,FileProtocolHandler', URL_PAGINA]])
  // Absoluta, con barras invertidas y entre comillas: la misma página, por el mismo sf_proxy, con otro registro.
  await herramienta(m, { ruta: '"C:\\proj\\sf\\informes\\Un informe.html"' })
  expect(a.hijos).toHaveLength(1)
  expect(a.pedidos.map(p => p.cuerpo)).toEqual([
    { archivo: `${RAIZ}/${INFORME}`, nombre: INFORME },
    { archivo: `${RAIZ}/${INFORME}`, nombre: INFORME },
  ])
  await cerrarSesion(m)
})

test('herramienta: un subagente no la abre, con un mensaje claro, y no se enciende nada', async (...m) => {
  const a = preparar(m)
  const r = (await m[0].tool.call({ tool: TOOL_PAGINA, ruta: INFORME, agentId: 'sub-1' } as never)) as Llamada
  expect(JSON.stringify(r)).toContain(SOLO_PRINCIPAL)
  expect(a.hijos).toHaveLength(0)
  expect(a.abiertos).toEqual([])
})

test('asegurarHerramienta: registra una vez, invalida la lista y reintenta si falla', async () => {
  const registros: string[] = []
  const invalidadas: string[] = []
  const logs: string[] = []
  let fallar = true
  const falso = {
    tool: {
      register: async (e: { name: string }) => {
        registros.push(e.name)
        if (fallar) throw new Error('la sesión aún no está ligada')
        return { tool: TOOL_PAGINA }
      },
    },
    ui: { invalidate: async (n: string) => void invalidadas.push(n), log: (t: string) => void logs.push(t) },
  }
  expect(await asegurarHerramienta(falso as never)).toBe(false)
  expect(invalidadas).toEqual([])
  fallar = false
  expect(await asegurarHerramienta(falso as never)).toBe(true)
  expect(await asegurarHerramienta(falso as never)).toBe(true)
  expect(registros).toEqual(['abrir_pagina', 'abrir_pagina'])
  expect(invalidadas).toEqual(['tool.list', 'tool.offer'])
  expect(logs).toHaveLength(2)
})

test('reconexión: la instantánea de las páginas se guarda, y tras recargar se vuelve a encender con ella', async (...m) => {
  const guardado: Record<string, unknown> = {}
  const a = preparar(m, { guardado })
  await herramienta(m, { ruta: INFORME })
  const foto = { paginas: [{ archivo: `${RAIZ}/${INFORME}`, raiz: RAIZ, token: 'tok-de-la-pagina-abierta', ultimo: 3 }], siguiente: 4 }
  a.hijos[0]!.escribir(`${JSON.stringify({ tipo: 'paginas', ...foto })}
`)
  await new Promise(r => setTimeout(r, 20))
  // Por sesión y proyecto, con el puerto en que escuchaba y la fecha.
  expect(guardado[CLAVE_PAGINAS]).toEqual({ [entradaPaginas('sesion-1', CLAVE)]: { sesion: 'sesion-1', clave: CLAVE, puerto: PUERTO, instantanea: foto, fecha: Date.parse('2026-11-27T12:00:00Z') } })
  // Sin nada vivo (como tras /reload-plugins, con el módulo nuevo), un aviso a la página abierta lo enciende con la instantánea.
  await cerrarSesion(m)
  guardado[CLAVE_PAGINAS] = { sesion: 'sesion-1', clave: CLAVE, instantanea: foto }
  const antes = a.hijos.length
  const r = await herramienta(m, { ruta: INFORME, aviso: 'hola' })
  expect(a.hijos).toHaveLength(antes + 1)
  expect(JSON.parse(a.hijos[antes]!.input!).paginas).toEqual(foto)
  expect(JSON.parse(a.hijos[antes]!.input!)).toMatchObject({ esperar: true })   // con puerto preferido, espera a que se libere
  expect(r.result).toContain('Aviso mandado')
  // Otra sesión no hereda las páginas.
  await cerrarSesion(m)
  guardado[CLAVE_PAGINAS] = { sesion: 'otra', clave: CLAVE, instantanea: foto }
  const r2 = await herramienta(m, { ruta: INFORME, aviso: 'hola' })
  expect(a.hijos).toHaveLength(antes + 1)
  expect(JSON.stringify(r2)).toContain('no está encendido')
})

test('herramienta: con la pestaña viva no abre otra, se recarga en su sitio, y lo dice', async (...m) => {
  const a = preparar(m, { reutilizada: true })
  const r = await herramienta(m, { ruta: INFORME })
  expect(a.abiertos).toEqual([])
  expect(String(r.result)).toContain('ya estaba abierta y viva')
  expect(String(r.result)).toContain(`Dirección: ${URL_PAGINA}`)
  await cerrarSesion(m)
})

test('herramienta: un documento antiguo se abre con los comentarios que le añade sf_proxy, y lo dice (tarea 517)', async (...m) => {
  preparar(m, { kitAnadido: ['actualizar.js', 'comentarios.js'] })
  const r = await herramienta(m, { ruta: INFORME })
  expect(String(r.result)).toContain('Abierta conectada')
  expect(String(r.result)).toContain('documento antiguo, sin los comentarios: sf_proxy se los añade')
  expect(String(r.result)).toContain('regenéralo con el kit actual (decisión 488)')
  await cerrarSesion(m)
  expect(avisoKitAnadido(['comentarios.js', 'respuestas.js'])).toContain('sin los comentarios y las respuestas')
  expect(avisoKitAnadido([])).toBe('')
  expect(avisoKitAnadido(undefined)).toBe('')
})

test('herramienta: un documento al día no dice nada del kit', async (...m) => {
  preparar(m)
  const r = await herramienta(m, { ruta: INFORME })
  expect(String(r.result)).not.toContain('antiguo')
  await cerrarSesion(m)
})

test('reconexión: el primer redibujado tras cargar el módulo vuelve a encender sf_proxy con las páginas guardadas', async (...m) => {
  const foto = { paginas: [{ archivo: `${RAIZ}/${INFORME}`, raiz: RAIZ, token: 'tok-de-la-pagina-abierta', ultimo: 3 }], siguiente: 4 }
  const guardado: Record<string, unknown> = { [CLAVE_PAGINAS]: { sesion: 'sesion-1', clave: CLAVE, instantanea: foto } }
  const a = preparar(m, { guardado })
  m[1]('ui.render', { component: 'AbovePrompt' }, ($, e) => {
    const { Text } = $.ui.resolve(e)
    return Text ? ({} as never) : ({} as never)
  })
  await (m[0].ui.render({ component: 'AbovePrompt', props: {} } as never) as Promise<unknown>).catch(() => undefined)
  await new Promise(r => setTimeout(r, 50))
  expect(a.hijos).toHaveLength(1)
  expect(JSON.parse(a.hijos[0]!.input!).paginas).toEqual(foto)
  await cerrarSesion(m)
})

test('reconexión: el puerto de las páginas guardadas manda sobre el último usado, y parar sin /clear no las olvida', async (...m) => {
  const foto = { paginas: [{ archivo: `${RAIZ}/${INFORME}`, raiz: RAIZ, token: 'tok-de-la-pagina-abierta', ultimo: 3 }], siguiente: 4 }
  const guardado: Record<string, unknown> = {
    [CLAVE_PUERTOS]: { [CLAVE]: 61000 },   // el último que se usó: otro, porque el de las páginas no se pudo tomar
    [CLAVE_PAGINAS]: { sesion: 'sesion-1', clave: CLAVE, puerto: 56678, instantanea: foto },
  }
  const a = preparar(m, { guardado })
  await herramienta(m, { ruta: INFORME, aviso: 'hola' })
  expect(JSON.parse(a.hijos[0]!.input!)).toMatchObject({ puerto: 56678, esperar: true, paginas: foto })
  // Una parada que no es /clear (otra razón al acabar la sesión) deja las páginas guardadas para recuperarlas.
  await m[0].session.end({ reason: 'logout', sessionId: 'sesion-1' } as never)
  expect(guardado[CLAVE_PAGINAS]).toBeTruthy()
  // /clear acaba la conversación: se olvidan.
  await cerrarSesion(m)
  expect(guardado[CLAVE_PAGINAS]).toEqual({})
})

test('reconexión: las páginas de otra sesión o de otro proyecto no se pisan, y /clear borra solo las suyas', async (...m) => {
  const foto = { paginas: [{ archivo: `${RAIZ}/${INFORME}`, raiz: RAIZ, token: 'tok-de-la-pagina-abierta', ultimo: 3 }], siguiente: 4 }
  const otraFoto = { paginas: [{ archivo: `${RAIZ}/${INFORME}`, raiz: RAIZ, token: 'tok-de-otra-sesion', ultimo: 7 }], siguiente: 8 }
  const ahora = Date.parse('2026-11-27T12:00:00Z')
  const deOtraSesion = { sesion: 'otra', clave: CLAVE, puerto: 56000, instantanea: otraFoto, fecha: ahora - 1000 }
  const deOtroProyecto = { sesion: 'sesion-1', clave: 'otro-proyecto', instantanea: otraFoto, fecha: ahora - 1000 }
  const caducada = { sesion: 'vieja', clave: CLAVE, instantanea: otraFoto, fecha: ahora - CADUCAN_PAGINAS - 1 }
  const guardado: Record<string, unknown> = {
    [CLAVE_PAGINAS]: {
      [entradaPaginas('otra', CLAVE)]: deOtraSesion,
      [entradaPaginas('sesion-1', 'otro-proyecto')]: deOtroProyecto,
      [entradaPaginas('vieja', CLAVE)]: caducada,
    },
  }
  const a = preparar(m, { guardado })
  // Sin páginas propias, no se enciende con las de otra sesión.
  const r = await herramienta(m, { ruta: INFORME, aviso: 'hola' })
  expect(a.hijos).toHaveLength(0)
  expect(JSON.stringify(r)).toContain('no está encendido')
  // Al abrir una, se guardan las suyas al lado de las otras; las caducadas se olvidan.
  await herramienta(m, { ruta: INFORME })
  a.hijos[0]!.escribir(`${JSON.stringify({ tipo: 'paginas', ...foto })}
`)
  await new Promise(r => setTimeout(r, 20))
  expect(guardado[CLAVE_PAGINAS]).toEqual({
    [entradaPaginas('otra', CLAVE)]: deOtraSesion,
    [entradaPaginas('sesion-1', 'otro-proyecto')]: deOtroProyecto,
    [entradaPaginas('sesion-1', CLAVE)]: { sesion: 'sesion-1', clave: CLAVE, puerto: PUERTO, instantanea: foto, fecha: ahora },
  })
  // /clear de esta sesión borra solo las suyas en este proyecto.
  await cerrarSesion(m)
  expect(guardado[CLAVE_PAGINAS]).toEqual({
    [entradaPaginas('otra', CLAVE)]: deOtraSesion,
    [entradaPaginas('sesion-1', 'otro-proyecto')]: deOtroProyecto,
  })
  // El /clear de otra sesión (la del evento) borra las de esa, no las de esta.
  guardado[CLAVE_PAGINAS] = { ...(guardado[CLAVE_PAGINAS] as object), [entradaPaginas('sesion-1', CLAVE)]: { sesion: 'sesion-1', clave: CLAVE, instantanea: foto, fecha: ahora } }
  await m[0].session.end({ reason: 'clear', sessionId: 'otra' } as never)
  expect(Object.keys(guardado[CLAVE_PAGINAS] as object).sort()).toEqual([entradaPaginas('sesion-1', CLAVE), entradaPaginas('sesion-1', 'otro-proyecto')].sort())
})

test('leerGuardadas: convierte la entrada antigua y descarta lo que no encaja', () => {
  const g = { sesion: 's', clave: 'c', instantanea: { paginas: [] } }
  expect(leerGuardadas(g)).toEqual({ [entradaPaginas('s', 'c')]: g })
  expect(leerGuardadas(null)).toEqual({})
  expect(leerGuardadas([g])).toEqual({})
  expect(leerGuardadas({ 'x|y': g, [entradaPaginas('s', 'c')]: g, roto: { sesion: 's' } })).toEqual({ [entradaPaginas('s', 'c')]: g })
})

test('herramienta y /sf_abrir hacen lo mismo', async (...m) => {
  const a = preparar(m)
  await abrir(m)
  await herramienta(m, { ruta: INFORME })
  const registros = a.pedidos.filter(p => p.url.endsWith('/_mod/registrar'))
  expect(registros).toHaveLength(2)
  expect(registros[0]!.cuerpo).toEqual(registros[1]!.cuerpo)
  expect(a.abiertos).toEqual([
    ['rundll32', 'url.dll,FileProtocolHandler', URL_PAGINA],
    ['rundll32', 'url.dll,FileProtocolHandler', URL_PAGINA],
  ])
  await cerrarSesion(m)
})

test('herramienta: sin sf_proxy es un error y no abre nada desde el disco', async (...m) => {
  const a = preparar(m, { python: false })
  const r = await herramienta(m, { ruta: INFORME })
  expect(r.isError).toBe(true)
  expect(r.text).toContain('No se ha podido abrir sf/informes/Un informe.html conectada (no hay Python 3.9 o posterior)')
  expect(r.text).toContain(`Página: ${INFORME}`)
  expect(a.abiertos).toEqual([])
})

test('herramienta: si el navegador no abre, es un error que da la dirección', async (...m) => {
  preparar(m, { navegador: false })
  const r = await herramienta(m, { ruta: INFORME })
  expect(r.isError).toBe(true)
  expect(r.text).toContain(`sf_proxy sirve ${INFORME} en ${URL_PAGINA}, pero no se ha podido abrir el navegador`)
  expect(r.text).toContain(`Dirección: ${URL_PAGINA}`)
  await cerrarSesion(m)
})

test('herramienta: un aviso a un comentario con estado en-curso lo lleva a sf_proxy; otro estado es un error (tarea 517)', async (...m) => {
  const a = preparar(m)
  await herramienta(m, { ruta: INFORME })
  const r = await herramienta(m, { ruta: INFORME, aviso: 'Lo cambio.', para: 'comentario', ref: 'c3', estado: 'en-curso' })
  expect(r.result).toContain('Aviso mandado')
  expect(a.pedidos.at(-1)!.cuerpo).toEqual({ archivo: `${RAIZ}/${INFORME}`, texto: 'Lo cambio.', para: 'comentario', ref: 'c3', estado: 'en-curso' })
  const antes = a.pedidos.length
  expect((await herramienta(m, { ruta: INFORME, aviso: 'x', estado: 'hecho' })).isError).toBe(true)
  expect(a.pedidos).toHaveLength(antes)
  await cerrarSesion(m)
})

test('herramienta: la estimación de un comentario en curso llega a sf_proxy, también a una aplicación; sin en-curso es un error (tarea 528)', async (...m) => {
  const a = preparar(m)
  await herramienta(m, { ruta: INFORME })
  const en = { aviso: 'Lo cambio.', para: 'comentario', ref: 'c3', estado: 'en-curso' }
  expect((await herramienta(m, { ruta: INFORME, ...en, estimacion: ' 5-10 ' })).result).toContain('Aviso mandado')
  expect(a.pedidos.at(-1)!.cuerpo).toEqual({ archivo: `${RAIZ}/${INFORME}`, texto: 'Lo cambio.', para: 'comentario', ref: 'c3', estado: 'en-curso', estimacion: '5-10' })
  expect((await herramienta(m, { url: VITE, ...en, estimacion: '2' })).result).toContain('Aviso mandado')
  expect(a.pedidos.at(-1)!.cuerpo).toEqual({ aplicacion: VITE, texto: 'Lo cambio.', para: 'comentario', ref: 'c3', estado: 'en-curso', estimacion: '2' })
  const antes = a.pedidos.length
  expect((await herramienta(m, { ruta: INFORME, ...en, estado: undefined, estimacion: '2' })).isError).toBe(true)
  expect((await herramienta(m, { ruta: INFORME, ...en, estimacion: 2 })).isError).toBe(true)
  expect(a.pedidos).toHaveLength(antes)
  await cerrarSesion(m)
})

test('herramienta: un aviso que cita un comentario recuerda los que siguen en curso sin citar (tarea 529)', async (...m) => {
  preparar(m, { sinCitar: ['c4', 'c5'] })
  await herramienta(m, { ruta: INFORME })
  const r = await herramienta(m, { ruta: INFORME, aviso: 'Hecho.', para: 'comentario', ref: 'c3' })
  expect(r.result).toContain('Siguen en curso sin citar: c4, c5;')
  await cerrarSesion(m)
})

test('herramienta: sin ruta, o con un aviso vacío, es un error', async (...m) => {
  const a = preparar(m)
  expect((await herramienta(m, {})).isError).toBe(true)
  expect((await herramienta(m, { ruta: '  ' })).isError).toBe(true)
  expect((await herramienta(m, { ruta: INFORME, aviso: ' ' })).isError).toBe(true)
  expect(a.hijos).toHaveLength(0)
})

test('herramienta: con aviso, lo manda a la página abierta sin abrirla otra vez', async (...m) => {
  const a = preparar(m)
  await herramienta(m, { ruta: INFORME })
  const r = await herramienta(m, { ruta: INFORME, aviso: ' Ya está registrada la 7. ' })
  expect(r.result).toBe(`Aviso mandado a ${INFORME}: la página lo enseña en su barra.\nPágina: ${INFORME}`)
  const aviso = a.pedidos.at(-1)!
  expect(aviso.url).toBe(`http://127.0.0.1:${String(PUERTO)}/_mod/aviso`)
  expect(aviso.cuerpo).toEqual({ archivo: `${RAIZ}/${INFORME}`, texto: 'Ya está registrada la 7.' })
  // Ni otro registro (otro token dejaría sin conexión la abierta) ni otra apertura.
  expect(a.pedidos.filter(p => p.url.endsWith('/_mod/registrar'))).toHaveLength(1)
  expect(a.abiertos).toHaveLength(1)
  await cerrarSesion(m)
})

test('herramienta: «para» y «ref» van con el aviso, y se validan', async (...m) => {
  const a = preparar(m)
  await herramienta(m, { ruta: INFORME })
  const r = await herramienta(m, { ruta: INFORME, aviso: 'Recibido.', para: 'comentario', ref: 'c3' })
  expect(String(r.result)).toContain('Aviso mandado')
  const aviso = a.pedidos.filter(p => p.url.endsWith('/_mod/aviso')).pop()!
  expect(aviso.cuerpo).toEqual({ archivo: `${RAIZ}/${INFORME}`, texto: 'Recibido.', para: 'comentario', ref: 'c3' })
  expect(JSON.stringify(await herramienta(m, { ruta: INFORME, aviso: 'x', para: 'otra' }))).toContain('comentario o respuestas')
  expect(JSON.stringify(await herramienta(m, { ruta: INFORME, aviso: 'x', para: 'comentario', ref: '' }))).toContain('referencia del comentario')
  await cerrarSesion(m)
})

test('herramienta: un aviso a una página que no está abierta es un error', async (...m) => {
  const a = preparar(m, { avisadas: 0 })
  // Sin sf_proxy encendido: no lo enciende.
  const sin = await herramienta(m, { ruta: INFORME, aviso: 'hola' })
  expect(sin.isError).toBe(true)
  expect(sin.text).toContain('sf_proxy no está encendido en esta sesión')
  expect(a.hijos).toHaveLength(0)
  // Encendido, pero esa página no está abierta.
  await herramienta(m, { ruta: 'otra.html' })
  const otra = await herramienta(m, { ruta: INFORME, aviso: 'hola' })
  expect(otra.isError).toBe(true)
  expect(otra.text).toContain(`${INFORME} no está abierta en esta sesión`)
  await cerrarSesion(m)
})

test('sf_proxy: /sf_abrir sin ruta dice cómo se usa', async (...m) => {
  preparar(m)
  expect(await abrir(m, '  ')).toMatch(/^Uso: \/sf_abrir/)
})

test('sf_proxy: las líneas que se entienden y las que no', () => {
  expect(leerLinea('{"tipo": "listo", "puerto": 1, "clave": "c"}')).toEqual({ tipo: 'listo', puerto: 1, clave: 'c' })
  expect(leerLinea('{"tipo": "listo", "puerto": "1"}')).toBe(null)
  expect(leerLinea('{"tipo": "paginas", "paginas": []}')).toEqual({ tipo: 'paginas', paginas: [] })
  expect(leerLinea('{"tipo": "paginas"}')).toBe(null)
  expect(leerLinea('{"tipo": "peticion", "id": 1}')).toBe(null)
  expect(leerLinea('{"tipo": "latido"}')).toEqual({ tipo: 'latido' })
  expect(leerLinea('{"tipo": "otro"}')).toBe(null)
  expect(leerLinea('no es json')).toBe(null)
})

test('sf_proxy: el mensaje lleva el cuerpo tal cual, o su campo texto', () => {
  const cabecera = CABECERA.replace('petición 1', 'petición 2')
  expect(mensajePeticion(peticion('hola', 2))).toBe(`${cabecera}\n\nhola`)
  expect(mensajePeticion(peticion('{"texto": "  Respuestas  ", "x": 1}', 2))).toBe(`${cabecera}\n\nRespuestas`)
  expect(mensajePeticion(peticion('["texto"]', 2))).toBe(`${cabecera}\n\n["texto"]`)
  expect(mensajePeticion(peticion('', 2))).toBe(`${cabecera}\n\n(sin contenido)`)
})

// ── Una aplicación web en marcha (tarea 557): abrir_pagina con «url» la registra en sf_proxy por su dirección y abre la
// de sf_proxy; los avisos van a ella por su dirección ──
const VITE = 'http://localhost:5173'
const URL_APP = `http://127.0.0.1:${String(PUERTO)}/`
const REGISTRO_APP = { url: URL_APP, token: 'tok', reutilizada: false, aplicacion: VITE }

test('herramienta: con url registra la aplicación por su dirección y abre la de sf_proxy', async (...m) => {
  const a = preparar(m, { registro: REGISTRO_APP, proyecto: 'ReHuse' })
  const r = await herramienta(m, { url: ` ${VITE} ` })
  expect(r.result).toBe(`Abierta por sf_proxy, con el kit de comentarios, conectada a esta sesión: ${VITE}.\nAplicación: ${VITE}\nDirección: ${URL_APP}`)
  // Con el nombre del proyecto de la sesión (decisión 580); la dirección sigue siendo la clave.
  expect(a.pedidos.map(p => [p.url, p.cuerpo])).toEqual([[`http://127.0.0.1:${String(PUERTO)}/_mod/registrar`, { aplicacion: VITE, nombre: 'ReHuse' }]])
  expect(a.abiertos).toEqual([['rundll32', 'url.dll,FileProtocolHandler', URL_APP]])
  await cerrarSesion(m)
})

test('herramienta: con la aplicación viva no abre otra pestaña', async (...m) => {
  const a = preparar(m, { registro: { ...REGISTRO_APP, reutilizada: true } })
  const r = await herramienta(m, { url: VITE })
  expect(String(r.result)).toContain('no he abierto otra pestaña')
  expect(a.abiertos).toEqual([])
  await cerrarSesion(m)
})

test('herramienta: si sf_proxy rechaza la dirección, es un error con su motivo', async (...m) => {
  const a = preparar(m, { registro: { error: 'La aplicación se registra por su dirección en esta máquina.' } })
  const r = await herramienta(m, { url: 'http://otra.example:5173' })
  expect(r.isError).toBe(true)
  expect(r.text).toContain('La aplicación se registra por su dirección en esta máquina.')
  expect(a.abiertos).toEqual([])
  await cerrarSesion(m)
})

test('herramienta: un aviso con url va a la aplicación por su dirección', async (...m) => {
  const a = preparar(m, { registro: REGISTRO_APP })
  await herramienta(m, { url: VITE })
  const r = await herramienta(m, { url: VITE, aviso: ' Lo cambio. ', para: 'comentario', ref: 'c1', estado: 'en-curso' })
  expect(r.result).toBe(`Aviso mandado a ${VITE}: la aplicación lo enseña en el kit de comentarios.\nAplicación: ${VITE}`)
  expect(a.pedidos.at(-1)!.cuerpo).toEqual({ aplicacion: VITE, texto: 'Lo cambio.', para: 'comentario', ref: 'c1', estado: 'en-curso' })
  expect(a.pedidos.filter(p => p.url.endsWith('/_mod/registrar'))).toHaveLength(1)
  await cerrarSesion(m)
})

test('herramienta: ruta y url a la vez, o una url que no es una dirección, es un error', async (...m) => {
  const a = preparar(m, { registro: REGISTRO_APP })
  expect(JSON.stringify(await herramienta(m, { ruta: INFORME, url: VITE }))).toContain('no las dos')
  expect((await herramienta(m, { url: 'localhost:5173' })).isError).toBe(true)
  expect((await herramienta(m, { url: '' })).isError).toBe(true)
  expect((await herramienta(m, { url: VITE, aviso: ' ' })).isError).toBe(true)
  expect(a.hijos).toHaveLength(0)
})

test('herramienta: sin nombre en .sf/proyecto.json, la aplicación se registra con el de la carpeta', async (...m) => {
  const a = preparar(m, { registro: REGISTRO_APP })
  await herramienta(m, { url: VITE })
  expect(a.pedidos[0]!.cuerpo).toEqual({ aplicacion: VITE, nombre: 'proj' })
  await cerrarSesion(m)
})

test('sf_proxy: el comentario de una aplicación llega con el nombre del proyecto y su dirección (decisión 580)', () => {
  const p = { ...peticion('{"texto": "Más pequeño."}'), pagina: 'ReHuse', ruta: VITE, camino: '/api/comentarios', aplicacion: VITE }
  expect(mensajePeticion(p)).toBe(`Desde la aplicación «ReHuse» (${VITE}), enviado por sf_proxy (petición 1, POST /api/comentarios):\n\nMás pequeño.`)
  expect(leerLinea(JSON.stringify({ ...p, id: 3 }))).toEqual({ ...p, id: 3 })
})

// ── Lo que hace el subagente que atiende un comentario (tarea 535, decisión 510) ──
const visto = (ref: string, mas: Partial<ComentarioVisto> = {}): ComentarioVisto => ({ pagina: INFORME, ref, estado: 'en-curso', enviado: 10, citado: false, aplicacion: null, tarea: null, ...mas })

test('pasos: cada herramienta dice su paso, o ninguno', () => {
  const orden = (command: string) => pasoDe({ tool: 'Bash', command })
  expect(['Read', 'Grep', 'Edit', 'Write', 'Agent', 'SubagentHandback'].map(tool => pasoDe({ tool }))).toEqual(['leyendo', 'leyendo', 'cambiando', 'cambiando', null, null])
  expect(orden('cd x && python -I "s/scripts/informe_to_html.py" a.md')).toBe('regenerando')
  expect(orden('python s/documento_a_html.py a.md && python s/comprobar_documento.py a.html')).toBe('regenerando')
  expect(orden('python -I -X utf8 "$HOME/.claude/sf/comprobar.py"')).toBe('comprobando')
  expect(pasoDe({ tool: 'PowerShell', command: 'npm run test' })).toBe('comprobando')
  expect(orden('cat s/documento_a_html.py | grep comprobar.py')).toBe('leyendo')
  expect(orden('cat a > b')).toBe(null)
  expect(orden('git commit -m "pasa pytest"')).toBe(null)
  expect(orden('sleep 1')).toBe(null)
})

test('pasos: las referencias que nombra un encargo', () => {
  expect(refsDe('Comentario c3: cambia c3 y (c12), no abc4 ni #c5 ni c6.py. Al final, c7.')).toEqual(['c3', 'c12', 'c7'])
  expect(refsDe('De c3 a c5, c8-c9 y C4')).toEqual(['c3', 'c5', 'c8', 'c9'])
})

test('pasos: de qué comentario es un subagente, y con duda, de ninguno', () => {
  const de = (texto: string, cs: ComentarioVisto[], tarea: number | null = null, luego = cs) => comentarioDe(anotarEncargo(null, texto, cs, 20), luego, tarea)?.ref ?? null
  const otra = (ref: string, mas: Partial<ComentarioVisto> = {}) => visto(ref, { pagina: 'docs/Otro.html', ...mas })
  expect(de('Aplica el comentario c1', [visto('c1'), visto('c2')])).toBe('c1')
  expect(de('Aplica c1; no toques lo de c2', [visto('c1'), visto('c2')])).toBe(null)
  expect(de('Aplica c1 y c2', [visto('c1'), visto('c2')], null, [visto('c1', { estado: 'resuelto' }), visto('c2')])).toBe('c2')
  // Aún sin tomar, resuelto o ya citado por una versión: nada.
  expect(de('Aplica c1', [visto('c1', { estado: 'anotado' })])).toBe(null)
  expect(de('Aplica c1', [visto('c1', { estado: 'anotado' })], null, [visto('c1')])).toBe('c1')
  expect(de('Aplica c1', [visto('c1', { citado: true })])).toBe(null)
  // La misma referencia en dos páginas: solo si el encargo dice en cuál, también cuando la otra ya se resolvió.
  expect(de('Aplica c1', [visto('c1'), otra('c1')])).toBe(null)
  expect(de('Aplica c1', [visto('c1'), otra('c1')], null, [visto('c1'), otra('c1', { estado: 'resuelto' })])).toBe(null)
  expect(de('Aplica c1 en docs\\Otro.md', [visto('c1'), otra('c1')])).toBe('c1')
  expect(de('Aplica c1 en docs/Otro.md', [visto('c1'), otra('c2')])).toBe(null)
  // Sin referencia: la tarea del documento, con un solo comentario abierto y anterior al encargo.
  const suyo = visto('c1', { tarea: 516 })
  expect(de('Sigue', [suyo], 516)).toBe('c1')
  expect(de('Sigue', [suyo], 12)).toBe(null)
  expect(de('Sigue', [suyo], null)).toBe(null)
  expect(de('Sigue', [suyo, visto('c2', { tarea: 516, estado: 'anotado' })], 516)).toBe(null)
  expect(de('Sigue', [visto('c1', { tarea: 516, enviado: 30 })], 516)).toBe(null)
  expect(de('Aplica c9', [suyo], 516)).toBe(null)
})

// Un subagente trabajando en la sesión, con la página abierta y c1 en curso. `colgado`: sf_proxy no contesta a los pasos.
async function conSubagente(m: Motor, { agentes = [{ id: 's1', description: 'Tarea 516: informe', status: 'running', name: 'ayu' }], colgado = false } = {}) {
  const a = preparar(m, { colgado })
  const [$, on] = m
  on('agent.list', () => ({ value: agentes }) as never)
  for (const tool of ['Read', 'Edit', 'Bash', 'SendMessage'] as const) on('tool.call', { tool }, () => ({ result: 'ok' }) as never)
  await abrir(m)
  // reloj.settle() espera un segundo de verdad si hay algo pendiente, y con un hijo vivo siempre lo hay: un instante basta.
  const vueltas = () => new Promise<void>(res => void setTimeout(res, 60))
  const comentarios = async (c: Record<string, unknown>) => {
    a.hijos[0]!.escribir(`${JSON.stringify({ tipo: 'paginas', paginas: [{ nombre: INFORME }], comentarios: { [INFORME]: c } })}\n`)
    await vueltas()
  }
  await comentarios({ c1: { estado: 'en-curso', enviado: 1 } })
  const usa = async (tool: string, mas: object = {}, agentId: string | null = 's1') => {
    const r = await $.tool.call({ tool, ...(agentId ? { agentId } : {}), ...mas } as never)
    await vueltas()
    return r as Llamada
  }
  const empieza = (text: string, agentId = 's1') => $.turn.start({ text, turnId: `t-${agentId}`, agentId } as never)
  const acaba = async (agentId = 's1') => {
    await $.turn.complete({ turnId: `t-${agentId}`, agentId, answer: '', durationMs: 1, isAborted: false, reason: 'answer' } as never)
    await vueltas()
  }
  const pasos = () => a.pedidos.filter(p => p.url.endsWith('/_mod/paso')).map(p => p.cuerpo)
  return { ...a, vueltas, comentarios, usa, empieza, acaba, pasos }
}
const paso = (p: string | null, ref = 'c1') => ({ pagina: INFORME, ref, paso: p })

test('pasos: lo que hace el subagente llega a la página solo si cambia, espaciado, y se quita al acabar', async (...m) => {
  const a = await conSubagente(m)
  await a.empieza('Aplica el comentario c1: secreto')
  await a.usa('Read', { file_path: 'C:/proj/privado.md' })
  await a.usa('Read', { file_path: 'C:/proj/otro.md' })
  expect(a.pasos()).toEqual([paso('leyendo')])
  await a.usa('Edit', { file_path: 'C:/proj/privado.md', old_string: 'a', new_string: 'b' })
  await a.usa('Bash', { command: 'python comprobar.py' })
  expect(a.pasos()).toHaveLength(1)   // aún no ha pasado el mínimo
  await a.reloj.advance(ENTRE_PASOS)
  expect(a.pasos()).toEqual([paso('leyendo'), paso('comprobando')])
  expect(JSON.stringify(a.pasos())).not.toContain('priva')
  // El principal, u otro subagente sin encargo de un comentario, no cuentan.
  await a.usa('Read', { file_path: 'C:/proj/x.md' }, null)
  await a.empieza('Otra cosa', 's2')
  await a.usa('Read', { file_path: 'C:/proj/x.md' }, 's2')
  await a.acaba('s2')
  expect(a.pasos()).toHaveLength(2)
  await a.acaba()
  expect(a.pasos().at(-1)).toEqual(paso(null))
  await a.reloj.advance(ENTRE_PASOS * 3)
  expect(a.pasos()).toHaveLength(3)
  await cerrarSesion(m)
})

test('pasos: si un mensaje le da otro comentario, hay duda y el paso se quita', async (...m) => {
  const a = await conSubagente(m)
  await a.empieza('Aplica c1')
  await a.usa('Read', { file_path: 'C:/proj/x.md' })
  await a.comentarios({ c1: { estado: 'en-curso', enviado: 1 }, c2: { estado: 'en-curso', enviado: 2 } })
  await m[0].tool.call({ tool: 'SendMessage', to: 'ayu', message: 'Y también c2' } as never)
  await a.vueltas()
  await a.usa('Read', { file_path: 'C:/proj/x.md' })
  expect(a.pasos()).toEqual([paso('leyendo'), paso(null)])
  // Resuelto el primero, ya se sabe.
  await a.comentarios({ c1: { estado: 'resuelto', enviado: 1 }, c2: { estado: 'en-curso', enviado: 2 } })
  await a.usa('Read', { file_path: 'C:/proj/x.md' })
  expect(a.pasos().at(-1)).toEqual(paso('leyendo', 'c2'))
  await cerrarSesion(m)
})

test('pasos: sin referencia, por la tarea del documento, si es su único subagente', async (...m) => {
  const agentes = [{ id: 's1', description: 'Tarea 516 (Opus): informe', status: 'running', name: 'ayu' }]
  const a = await conSubagente(m, { agentes })
  a.hijos[0]!.escribir(`${JSON.stringify({ ...peticion(JSON.stringify({ texto: 'x', ref: 'c1', tarea: '516' })), camino: '/api/comentarios' })}\n`)
  await a.vueltas()
  await a.empieza('Sigue con el informe')
  await a.usa('Edit', { file_path: 'C:/proj/x.md', old_string: 'a', new_string: 'b' })
  expect(a.pasos()).toEqual([paso('cambiando')])
  agentes.push({ id: 's3', description: 'Tarea 516: otro', status: 'running', name: 'b' })
  await a.usa('Read', { file_path: 'C:/proj/x.md' })
  expect(a.pasos().at(-1)).toEqual(paso(null))
  await cerrarSesion(m)
})

test('pasos: sf_proxy sin contestar no retiene la herramienta ni acumula peticiones', async (...m) => {
  const a = await conSubagente(m, { colgado: true })
  await a.empieza('Aplica c1')
  for (const tool of ['Read', 'Bash', 'Read']) {
    const r = await a.usa(tool, { file_path: 'C:/proj/x.md', command: 'pytest' })
    expect(r.deny).toBe(undefined)
    await a.reloj.advance(ENTRE_PASOS)
  }
  await a.acaba()
  expect(a.pasos()).toEqual([paso('leyendo')])   // una sola, la que no contesta
})

// ── La web en caliente con todo lo que está en curso (tarea 598, decisión 609) ──
const PREVIA = {
  estado: 'lista', mensaje: '', aviso: '', api: [{ id: 287, carpetas: ['api'] }],
  tareas: [{ id: 598, texto: 'Retoques', retoques: true }, { id: 287, texto: 'La lista' }],
  fuera: [{ id: 290, texto: 'Otra', motivo: 'choca con la 287 en web/src/Lista.jsx' }],
}
const REGISTRO_PREVIA = { url: URL_APP, token: 'tok', reutilizada: false, aplicacion: 'http://127.0.0.1:5273' }

test('herramienta: «aplicacion» abre la web en caliente del proyecto y dice qué se ve, qué no y por qué (598)', async (...m) => {
  const a = preparar(m, { registro: { ...REGISTRO_PREVIA, previsualizacion: PREVIA }, proyecto: 'Demo' })
  const r = String((await herramienta(m, { aplicacion: true, carpeta: ' web ' })).result)
  expect(a.pedidos[0]!.cuerpo).toEqual({ previsualizacion: true, carpeta: 'web', nombre: 'Demo' })
  expect(a.abiertos).toHaveLength(1)
  expect(r).toContain('Se ve develop + 598, 287. Fuera: la 290 choca con la 287 en web/src/Lista.jsx.')
  expect(r).toContain('la 287 cambia también api')
  expect(r).toContain(`conectada a esta sesión: la web en caliente, en ${URL_APP}.`)
  expect(r).toContain(`Dirección: ${URL_APP}\nPara mandarle un aviso: «url» = http://127.0.0.1:5273`)
  await cerrarSesion(m)
})

test('herramienta: la web en caliente aún sin preparar dice qué se está haciendo; si no se puede, por qué (598)', async (...m) => {
  const registro: Record<string, unknown> = { ...REGISTRO_PREVIA, previsualizacion: { ...PREVIA, estado: 'instalando', mensaje: 'Instalando las dependencias (npm ci)…', tareas: [], fuera: [] } }
  const a = preparar(m, { registro })
  expect(String((await herramienta(m, { aplicacion: true })).result)).toContain('Instalando las dependencias (npm ci)… La página se pone sola')
  for (const k of Object.keys(registro)) delete registro[k]
  registro.error = 'no hay ninguna aplicación de Vite'
  const r = await herramienta(m, { aplicacion: true })
  expect(r.isError).toBe(true)
  expect(r.text).toContain('no hay ninguna aplicación de Vite')
  expect(a.abiertos).toHaveLength(1)
  delete registro.error
  Object.assign(registro, REGISTRO_PREVIA, { reutilizada: true, previsualizacion: { ...PREVIA, deOtra: true } })
  expect(String((await herramienta(m, { aplicacion: true })).result)).toContain('Esta web la lleva otra sesión de Claude')
  for (const mal of [{ aplicacion: true, url: VITE }, { aplicacion: true, aviso: 'x' }, { carpeta: 'web' }]) expect((await herramienta(m, mal)).isError).toBe(true)
  await cerrarSesion(m)
})

test('sf_proxy: la línea de la web en caliente y lo que dice de ella (598)', () => {
  expect(leerLinea(JSON.stringify({ tipo: 'previsualizacion', previsualizacion: PREVIA }))).toEqual({ tipo: 'previsualizacion', previsualizacion: PREVIA })
  expect(leerLinea('{"tipo":"previsualizacion","previsualizacion":null}')).toEqual({ tipo: 'previsualizacion', previsualizacion: null })
  expect(diceLaPrevia(PREVIA)).toEqual({ seVe: 'develop + 598, 287', noSeVe: 'la 290 choca con la 287 en web/src/Lista.jsx', ahora: '' })
  expect(diceLaPrevia({ ...PREVIA, estado: 'instalando', mensaje: 'Instalando…' }).ahora).toBe('Instalando…')
  expect(leerLinea('{"tipo":"previsualizacion","previsualizacion":{"estado":1}}')).toBeNull()
})
