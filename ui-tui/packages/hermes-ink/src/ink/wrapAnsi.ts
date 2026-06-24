import wrapAnsiImport from 'wrap-ansi'

type WrapAnsiOptions = {
  hard?: boolean
  wordWrap?: boolean
  trim?: boolean
}

type WrapAnsiFn = (input: string, columns: number, options?: WrapAnsiOptions) => string

const bunRuntime = globalThis as unknown as { Bun?: { wrapAnsi?: WrapAnsiFn } }
const wrapAnsiBun: WrapAnsiFn | null =
  typeof bunRuntime.Bun?.wrapAnsi === 'function' ? bunRuntime.Bun.wrapAnsi : null

const wrapAnsiNpm =
  typeof wrapAnsiImport === 'function'
    ? wrapAnsiImport
    : (wrapAnsiImport as unknown as { default?: WrapAnsiFn }).default

if (!wrapAnsiNpm && !wrapAnsiBun) {
  throw new TypeError('wrap-ansi did not expose a callable export')
}

const wrapAnsi: WrapAnsiFn = wrapAnsiBun ?? wrapAnsiNpm!

export { wrapAnsi }
