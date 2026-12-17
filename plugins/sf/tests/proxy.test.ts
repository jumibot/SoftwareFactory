import { expect, mock, test } from 'claude-code/testing'
import type { TestBody } from 'claude-code/testing'
import { asegurarHerramienta, avisoKitAnadido, CADUCAN_PAGINAS, CLAVE_PAGINAS, entradaPaginas, leerGuardadas, SOLO_PRINCIPAL, AVISO_ACABA, AVISO_EMPIEZA, CLAVE_PUERTOS, ESPEC_PAGINA, ESPERA_PROXY, leerLinea, mensajePeticion, TOOL_PAGINA } from '../hooks/proxy'
import { PRUEBA_PYTHON } from '../hooks/python'
import { claveIncorporacion } from '../hooks/lectura'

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
type Opciones = { python?: boolean; listo?: boolean; drop?: boolean; guardado?: Record<string, unknown>; navegador?: boolean; avisadas?: number; reutilizada?: boolean; kitAnadido?: string[] }

// Un sf_proxy de mentira: cada $.process.spawn es un hijo cuyas líneas manda el caso (escribir), que dice que escucha
// si listo, y que sabe si el mod lo ha cerrado. $.http.fetch responde como sus rutas /_mod/.
function preparar([, on]: Motor, { python = true, listo = true, drop = false, guardado = {}, navegador = true, avisadas = 1, reutilizada = false, kitAnadido = [] }: Opciones = {}) {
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
  on('fs.exists', () => ({ value: false }))
  on('fs.read', () => {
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
    if (e.url.endsWith('/_mod/parar')) for (const h of hijos) h.acabar()
    const datos = e.url.endsWith('/_mod/registrar') ? { url: URL_PAGINA, token: 'tok', reutilizada, kitAnadido } : e.url.endsWith('/_mod/aviso') ? { paginas: avisadas } : { ok: true }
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

test('herramienta: se declara con la ruta obligatoria y el aviso opcional, a la vista desde el principio', () => {
  expect(TOOL_PAGINA).toBe('mcp__sf__abrir_pagina')
  expect(ESPEC_PAGINA.name).toBe('abrir_pagina')
  expect(ESPEC_PAGINA.isDeferred).toBe(false)
  expect(ESPEC_PAGINA.inputSchema.required).toEqual(['ruta'])
  expect(Object.keys(ESPEC_PAGINA.inputSchema.properties)).toEqual(['ruta', 'aviso', 'para', 'ref', 'estado'])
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
