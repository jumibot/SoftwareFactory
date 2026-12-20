import { expect, test } from 'claude-code/testing'
import { controlarEscritura, proyectoDe, raicesConocidas } from '../hooks/control'

// ── Dónde están los worktrees de los subagentes (tarea 455, decisión 109) ──
// El mod reconoce un worktree por su archivo .git, esté donde esté: la carpeta hermana «<proyecto>-wt-NN» (la que propone
// cola.py encargo), una carpeta cualquiera o la de .claude/worktrees/ de Claude Code. El sistema de archivos va
// simulado, pero con el contenido que git escribe de verdad en el .git de un worktree («gitdir: <repo>/.git/worktrees/<n>»,
// copiado del de SoftwareFactory-wt-455).

const REPO = 'D:/Projectes/Proyecto'
const GIT = (n: string) => `gitdir: ${REPO}/.git/worktrees/${n}\n`
const AJENO = 'D:/Projectes/Ajeno'
const HERMANO = 'D:/Projectes/Proyecto-wt-1'
const DENTRO = `${REPO}/.claude/worktrees/agent-1`
const OTRO = 'E:/trabajo/otro-sitio'
const ARCHIVOS: Record<string, string> = {
  [`${REPO}/.sf/proyecto.json`]: '{}',
  [`${AJENO}/.sf/proyecto.json`]: '{}',
  [`${HERMANO}/.sf/proyecto.json`]: '{}', [`${HERMANO}/.git`]: GIT('Proyecto-wt-1'),
  [`${DENTRO}/.sf/proyecto.json`]: '{}', [`${DENTRO}/.git`]: GIT('agent-1'),
  [`${OTRO}/.sf/proyecto.json`]: '{}', [`${OTRO}/.git`]: GIT('otro'),
}
const PREVIA = 'D:/Projectes/Proyecto-previsualizacion'
ARCHIVOS[`${PREVIA}/.git`] = GIT('Proyecto-previsualizacion')
ARCHIVOS[`${PREVIA}/.sf/proyecto.json`] = '{}'
const motor = (raiz: string) => ({
  fs: {
    read: async (r: string) => (r in ARCHIVOS ? ARCHIVOS[r] : Promise.reject(new Error('no existe'))),
    exists: async (r: string) => r in ARCHIVOS,
  },
  session: { root: async () => raiz, cwd: async () => raiz },
}) as never

test('Worktrees: el de carpeta hermana, el de .claude/worktrees y uno en cualquier sitio son el proyecto de su repositorio', async () => {
  const d = { repo: REPO, hermano: HERMANO, dentro: DENTRO, otraCarpeta: OTRO, ajeno: AJENO }
  {
    for (const w of [d.hermano, d.dentro, d.otraCarpeta]) {
      raicesConocidas.clear()
      expect(await proyectoDe(motor(d.repo), `${w}/src/a.ts`)).toBe(d.repo)
    }
    // Un proyecto distinto sigue siendo otro.
    raicesConocidas.clear()
    expect(await proyectoDe(motor(d.repo), `${d.ajeno}/a.ts`)).toBe(d.ajeno)
  }
})

test('Worktrees: desde la sesión del proyecto se puede escribir en el hermano; en otro proyecto, no', async () => {
  const d = { repo: REPO, hermano: HERMANO, dentro: DENTRO, otraCarpeta: OTRO, ajeno: AJENO }
  {
    raicesConocidas.clear()
    expect(await controlarEscritura(motor(d.repo), `${d.hermano}/a.ts`)).toBeNull()
    expect(await controlarEscritura(motor(d.repo), `${d.otraCarpeta}/a.ts`)).toBeNull()
    expect(await controlarEscritura(motor(d.repo), `${d.ajeno}/a.ts`)).toContain('Un proyecto por sesión')
    // Y a la inversa: desde un worktree, el repositorio es el mismo proyecto.
    raicesConocidas.clear()
    expect(await controlarEscritura(motor(d.hermano), `${d.repo}/a.ts`)).toBeNull()
  }
})

test('Web en caliente: en su carpeta no escribe nadie; una con ese nombre que no es de este repositorio, sí', async () => {
  raicesConocidas.clear()
  expect(await controlarEscritura(motor(REPO), `${PREVIA}/web/src/App.jsx`)).toContain('la rehace la SF')
  expect(await controlarEscritura(motor(REPO), `${PREVIA.replace(/\//g, '\\')}\\web\\src\\App.jsx`, 'agente')).toContain('la carpeta de trabajo de su tarea')
  expect(await controlarEscritura(motor(REPO), 'D:/Projectes/Otra-previsualizacion/a.txt')).toBeNull()
})
