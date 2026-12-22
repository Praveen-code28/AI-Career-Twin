import { spawn } from 'node:child_process'
import { mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { basename, dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const scriptDir = dirname(fileURLToPath(import.meta.url))
const frontendDir = resolve(scriptDir, '..')
const dataDir = await mkdtemp(join(tmpdir(), 'careertwin-e2e-'))
const playwrightCli = resolve(frontendDir, 'node_modules', '@playwright', 'test', 'cli.js')

async function removeTestData() {
  if (
    dirname(dataDir) !== resolve(tmpdir()) ||
    !basename(dataDir).startsWith('careertwin-e2e-')
  ) {
    throw new Error('Refusing to remove a directory outside the E2E temporary-data scope.')
  }

  for (let attempt = 0; ; attempt += 1) {
    try {
      await rm(dataDir, { recursive: true, force: true })
      return
    } catch (error) {
      const code =
        typeof error === 'object' && error !== null && 'code' in error
          ? String(error.code)
          : ''
      if (attempt >= 19 || !['EBUSY', 'EPERM', 'ENOTEMPTY'].includes(code)) {
        throw error
      }
      await new Promise((resolveDelay) => setTimeout(resolveDelay, 250))
    }
  }
}

try {
  const child = spawn(
    process.execPath,
    [playwrightCli, 'test', ...process.argv.slice(2)],
    {
      cwd: frontendDir,
      env: { ...process.env, CAREERTWIN_E2E_DATA_DIR: dataDir },
      stdio: 'inherit',
    },
  )

  const exitCode = await new Promise((resolveExit, reject) => {
    child.once('error', reject)
    child.once('exit', (code) => resolveExit(code ?? 1))
  })
  process.exitCode = exitCode
} finally {
  await removeTestData()
}
