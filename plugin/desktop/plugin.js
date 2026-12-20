// NeDO — native Lobotomy Labs Desktop plugin.
// Plain ESM, no build step. Backend: plugin_api.py route under /api/plugins/nedo via ctx.rest.
// Registers a main page (/nedo), a sidebar row labelled "NeDO", and a palette command.
import { ROUTES_AREA, SIDEBAR_NAV_AREA, PALETTE_AREA, host } from '@lobotomy/plugin-sdk'
import { useState } from 'react'
import { jsx, jsxs } from 'react/jsx-runtime'

const ID = 'nedo'
let pluginCtx = null

const card = { background: 'var(--card, rgba(255,255,255,0.04))', border: '1px solid var(--border, rgba(255,255,255,0.12))', borderRadius: 10, padding: 14, marginBottom: 12 }
const btn = { padding: '6px 12px', borderRadius: 7, border: '1px solid rgba(255,255,255,0.2)', background: '#6d4fd6', color: '#fff', cursor: 'pointer', fontSize: 13 }
const input = { padding: '6px 8px', borderRadius: 7, border: '1px solid rgba(255,255,255,0.2)', background: 'transparent', color: 'inherit', fontSize: 13 }
const mono = { fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace', fontSize: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word', margin: 0 }
const COMMANDS = ['info', 'parity', 'profile', 'bench']

function NedoPage() {
  const [steps, setSteps] = useState('30')
  const [out, setOut] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState('')

  function go(command) {
    if (!pluginCtx) return
    setBusy(command); setErr(''); setOut('')
    pluginCtx.rest('run', { method: 'POST', body: { command, steps: command === 'bench' ? Number(steps) || 30 : undefined } })
      .then(d => setOut(d.output || ''))
      .catch(e => setErr(String((e && e.message) || e)))
      .then(() => setBusy(''))
  }

  return jsxs('div', { style: { padding: 18, maxWidth: 1100, margin: '0 auto', color: 'inherit' }, children: [
    jsxs('div', { style: { display: 'flex', alignItems: 'center', gap: 12, marginBottom: 14 }, children: [
      jsx('h1', { style: { fontSize: 22, fontWeight: 600, margin: 0 }, children: 'NeDO' }),
      jsx('span', { style: { opacity: 0.7, fontSize: 13 }, children: "GPU cloth and soft-body solver on this machine's Vulkan GPU" })
    ] }),
    err ? jsx('div', { style: { ...card, borderColor: '#7f1d1d', color: '#fca5a5' }, children: jsx('pre', { style: mono, children: err }) }) : null,
    jsxs('div', { style: card, children: [
      jsxs('div', { style: { display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }, children: [
        ...COMMANDS.map(c => jsx('button', { key: c, style: btn, disabled: !!busy, onClick: () => go(c), children: busy === c ? c + '…' : c })),
        jsx('span', { style: { flex: 1 } }),
        jsx('span', { style: { fontSize: 13, opacity: 0.7 }, children: 'bench steps' }),
        jsx('input', { style: { ...input, width: 70 }, value: steps, onChange: ev => setSteps(ev.target.value) })
      ] }),
      jsx('div', { style: { fontSize: 12, opacity: 0.65, marginTop: 8 }, children: 'bench takes a few minutes; parity must print PARITY PASS.' })
    ] }),
    out ? jsx('div', { style: card, children: jsx('pre', { style: mono, children: out }) }) : null
  ] })
}

export default {
  id: ID,
  name: 'NeDO',
  defaultEnabled: true,
  register(ctx) {
    pluginCtx = ctx
    ctx.registerMany([
      { id: 'page', area: ROUTES_AREA, data: { path: '/nedo' }, render: () => jsx(NedoPage, {}) },
      { id: 'nav', area: SIDEBAR_NAV_AREA, data: { path: '/nedo', label: 'NeDO', codicon: 'chip', group: 'tools' } },
      { id: 'open', area: PALETTE_AREA, data: { id: 'nedo.open', label: 'Open NeDO', keywords: ['nedo', 'cloth', 'gpu', 'solver'], run: () => host.navigate('/nedo') } }
    ])
    ctx.onDispose(() => { pluginCtx = null })
  }
}
