import type { EngineInterface, Register } from 'claude-code'

// Sondeo de la tarea 475, para repetirlo con una versión nueva de Claude Code: al empezar la sesión, lanza
// servidor.py con $.process.spawn, lee su puerto, le hace un POST con $.http.fetch a 127.0.0.1, espera su línea
// «recibido» y lo cierra con return() con una lectura pendiente, como proxy.ts. En el primer turn.start lanza otro y
// mira al acabar el turno y al cerrar la sesión si sigue vivo, cuando el evento que lo lanzó ya ha vuelto (como
// /sf_abrir). Escribe lo visto en sondeo-sf-proxy.txt, en la carpeta de la sesión. Lo lanza scripts/sondeo_sf_proxy.py.
const PYTHON = ['python', 'python3', 'py']

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const r = await next(e)
    const visto: string[] = []
    const script = `${$.plugin.root}/hooks/servidor.py`
    for (const exe of PYTHON) {
      try {
        const it = $.process.spawn({ argv: [exe, '-I', script] })[Symbol.asyncIterator]()
        let leido = ''
        let puerto = 0
        while (!puerto) {
          const p = await it.next()
          if (p.done) break
          leido += p.value.text
          puerto = Number(/puerto (\d+)/.exec(leido)?.[1] ?? 0)
        }
        if (!puerto) continue
        visto.push(`spawn: ok (${exe}), puerto ${String(puerto)}`)
        try {
          const f = await $.http.fetch(`http://127.0.0.1:${String(puerto)}/acuse`, { method: 'POST', body: 'hola' })
          visto.push(`fetch: ${String(f.status)} ${f.text}`)
        } catch (err) {
          visto.push(`fetch: error ${String(err)}`)
        }
        const espera = (ms: number) => new Promise<null>(res => $.clock.after(ms, () => res(null)))
        const p = await Promise.race([it.next(), espera(3000)])
        visto.push(`hijo: ${p && !p.done ? p.value.text.trim() : 'sin línea'}`)
        // Cerrar el hijo con una lectura pendiente, como sf_proxy (proxy.ts): ¿muere enseguida?
        const pendiente = it.next()
        const cierre = await Promise.race([it.return(undefined as never).then(() => 'resuelto'), espera(3000).then(() => 'sin resolver a los 3 s')])
        const vivo = await $.http.fetch(`http://127.0.0.1:${String(puerto)}/acuse`, { method: 'POST', body: 'otra' }).then(
          f => `sigue escuchando (${String(f.status)})`,
          () => 'ya no escucha',
        )
        const leida = await Promise.race([pendiente.then(x => (x.done ? 'acabó' : 'trajo una pieza')), espera(1000).then(() => 'sigue pendiente')])
        await espera(2000)
        const luego = await $.http.fetch(`http://127.0.0.1:${String(puerto)}/acuse`, { method: 'POST', body: 'luego' }).then(
          f => `sigue escuchando (${String(f.status)})`,
          () => 'ya no escucha',
        )
        visto.push(`return con una lectura pendiente: ${cierre}; el hijo, enseguida, ${vivo}; la lectura ${leida}; a los 3 s, ${luego}`)
        break
      } catch (err) {
        visto.push(`spawn ${exe}: error ${String(err)}`)
      }
    }
    await $.fs.write(`${e.cwd}/sondeo-sf-proxy.txt`, `${visto.join('\n')}\n`)
    await $.command.register({ name: 'sondeo-hijo', description: 'Sondeo: un hijo lanzado desde una orden' })
    return r
  })

  // Un hijo lanzado desde un evento que ya ha vuelto (turn.start), como lanza sf_proxy una orden (/sf_abrir): ¿sigue
  // vivo cuando el evento ha vuelto? Se mira al acabar el turno y al cerrar la sesión.
  on('turn.start', async ($, e, next) => {
    if (!puertoSuelto) await lanzarSuelto($, 'turn.start')
    return next(e)
  })
  on('command.run', { command: 'sondeo-hijo' }, async $ => {
    await lanzarSuelto($, '/sondeo-hijo')
    return { text: `hijo en ${String(puertoSuelto)}` }
  })
  on('turn.complete', async ($, e, next) => {
    await mirar($, 'al acabar el turno')
    return next(e)
  })
  on('session.end', async ($, e, next) => {
    await mirar($, 'al cerrar la sesión')
    if (puertoSuelto) {
      const ruta = `${await $.session.cwd()}/sondeo-sf-proxy.txt`
      await $.fs.write(ruta, `${await $.fs.read(ruta)}hijo lanzado desde ${desdeDonde}: ${notas.join('; ')}
`)
    }
    return next(e)
  })
}

let puertoSuelto = 0
let desdeDonde = ''
let t0 = 0
const notas: string[] = []

async function lanzarSuelto($: EngineInterface, donde: string): Promise<void> {
  const it = $.process.spawn({ argv: ['python', '-I', `${$.plugin.root}/hooks/servidor.py`] })[Symbol.asyncIterator]()
  const p = await it.next()
  puertoSuelto = Number(/puerto (\d+)/.exec(p.done ? '' : p.value.text)?.[1] ?? 0)
  desdeDonde = donde
  t0 = await $.clock.now()
  void (async () => {
    try {
      for (;;) if ((await it.next()).done) break
      notas.push(`su bucle acabó a los ${String((await $.clock.now()) - t0)} ms`)
    } catch (err) {
      notas.push(`su bucle falló: ${String(err)}`)
    }
  })()
}

async function mirar($: EngineInterface, cuando: string): Promise<void> {
  if (!puertoSuelto) return
  const ms = String((await $.clock.now()) - t0)
  const r = await $.http.fetch(`http://127.0.0.1:${String(puertoSuelto)}/acuse`, { method: 'POST', body: cuando }).then(
    (f: { status: number }) => `escuchaba (${String(f.status)})`,
    () => 'ya no escuchaba',
  )
  notas.push(`${cuando}, a los ${ms} ms, ${r}`)
}
