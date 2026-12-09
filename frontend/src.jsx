import React, { Fragment, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

const examples = [
  'Ертен универге барам, потом митинг болады. Проектти жиберші.',
  'Мен бугин занятиеге кешигип калдым. Потом сени кутем.',
  'Салем! Zoom-ға кіресің бе? Домашканы жасап болдын ба?',
  'Бүгін банкқа барамын. Клубдын кестесі өзгерді.',
]
const models = {
  context: 'Context n-gram',
  baseline: 'Levenshtein baseline',
  frequency: 'Damerau + frequency',
  character: 'Character n-gram',
}
const languages = { kk: 'Kazakh', ru: 'Russian', mixed: 'Mixed', 'kk/ru': 'Kazakh / Russian', und: 'Undetermined', 'en/Latin': 'Latin script', protected: 'Protected' }

async function api(path, payload, signal) {
  const response = await fetch('/api/' + path, payload ? {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal,
  } : { signal })
  if (!response.ok) throw new Error('The request could not be completed. Please retry.')
  return response.json()
}

function Icon({ name, size = 20 }) {
  const paths = {
    edit: 'M4 20h5L20 9l-5-5L4 15v5Zm9-14 5 5',
    stats: 'M4 20h16M7 16v-4m5 4V7m5 9V4',
    copy: 'M9 8h11v12H9zM15 8V4H4v12h5',
    arrow: 'M5 12h14m-5-5 5 5-5 5',
    turn: 'M5 5v7a4 4 0 0 0 4 4h11m-5-5 5 5-5 5',
    proof: 'm3 15 5-9 5 9M5 12h6m3 4 2 2 5-6M3 20h10',
    check: 'm5 12 4 4L19 6',
  }
  return <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor"
    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]} /></svg>
}

function Review({ text, suggestions, decisions, active, onFocus }) {
  let cursor = 0
  const chars = Array.from(text)
  return <div className="preview" aria-label="Highlighted review">
    {suggestions.map(item => {
      const before = chars.slice(cursor, item.start).join('')
      cursor = item.end
      const decision = decisions[item.start]
      return <Fragment key={item.start}>{before}<button className={'word ' +
        (decision?.status === 'accepted' ? 'accepted' : decision?.status === 'ignored' ? 'ignored' : '') +
        (active === item.start ? ' active' : '')} onClick={() => onFocus(item.start)}>
        {decision?.text ?? item.original}
      </button></Fragment>
    })}
    {chars.slice(cursor).join('')}
  </div>
}

function CaseSpecimen({ onTry }) {
  return <button type="button" className="specimen" onClick={onTry} aria-label="Try the dative case example">
    <span className="specimen-label">Dative case <Icon name="turn" size={17}/></span>
    <span className="specimen-type" aria-hidden="true">
      <s lang="kk">қа</s><span className="specimen-arrow">→</span><b lang="kk">ке</b>
    </span>
    <span className="specimen-foot">
      <span lang="kk"><s>банкқа</s> → <strong>банкке</strong></span>
      <span className="specimen-action">Try example <Icon name="arrow" size={16}/></span>
    </span>
  </button>
}

function Benchmark({ data }) {
  const [dataset, setDataset] = useState('natural_krcs')
  const [ablation, setAblation] = useState(false)
  if (!data) return <div className="card empty">Loading benchmark…</div>
  const rows = data.models.filter(r => r.set === dataset && (ablation || models[r.model]))
  const percent = value => value === null ? '—' : (100 * value).toFixed(1) + '%'
  const morphology = data.loan_morphology
  const loanSets = {
    natural_krcs: 'Natural KRCS, all errors', natural_suffix: 'Natural KRCS, suffix-only errors',
    synthetic: 'Original synthetic test', authored_genitive: 'Written genitive cases',
    authored_dative: 'Written dative cases',
  }
  const comparison = (datasetKey, field) =>
    percent(morphology.before[datasetKey][field]) + ' → ' + percent(morphology.after[datasetKey][field])
  return <section className="card benchmark">
    <div className="card-head"><b>Original model benchmark</b>
      <select aria-label="Evaluation dataset" value={dataset} onChange={e => setDataset(e.target.value)}>
        <option value="natural_krcs">Natural KRCS typos</option>
        <option value="synthetic">Synthetic test</option>
      </select></div>
    <div className="benchmark-body">
      <p>{rows[0].n} annotated targets. Top-1 and Top-3 rank candidates at the known typo position. Applied counts correct automatic edits.</p>
      <label className="ablation"><input type="checkbox" checked={ablation} onChange={e => setAblation(e.target.checked)}/> Show ablations</label>
      <div className="scroll"><table><thead><tr><th>Model</th><th>Top-1</th><th>Top-3</th><th>Applied</th><th>Pool recall</th><th>Overcorrection</th></tr></thead>
        <tbody>{rows.map(row => <tr key={row.model}><th>{models[row.model] ?? row.model.replaceAll('_', ' ')}</th>
          <td>{percent(row.top1)}</td><td>{percent(row.top3)}</td><td>{percent(row.applied_correct)}</td>
          <td>{percent(row.has_gold)}</td><td>{percent(row.overcorrection_rate)}</td></tr>)}</tbody></table></div>
    </div>
    {morphology && <>
      <div className="card-head"><b>Genitive and dative morphology</b></div>
      <div className="benchmark-body">
        <p>Context n-gram with the same weights, before → after adding case generation.</p>
        <div className="scroll"><table>
          <thead><tr><th>Test set</th><th>Targets</th><th>Pool recall</th><th>Top-1</th><th>Applied</th></tr></thead>
          <tbody>{Object.entries(loanSets).map(([key, label]) => <tr key={key}>
            <th>{label}</th><td>{morphology.after[key].n}</td><td>{comparison(key, 'has_gold')}</td>
            <td>{comparison(key, 'top1')}</td><td>{comparison(key, 'applied_correct')}</td>
          </tr>)}</tbody>
        </table></div>
        <p>Correct target spans changed automatically on written clean examples: {morphology.before.authored_clean.changed} → {morphology.after.authored_clean.changed} of {morphology.after.authored_clean.n}.</p>
      </div>
    </>}
  </section>
}

function App() {
  const [text, setText] = useState(examples[0])
  const [model, setModel] = useState('context')
  const [tab, setTab] = useState('editor')
  const [mode, setMode] = useState('input')
  const [result, setResult] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [decisions, setDecisions] = useState({})
  const [active, setActive] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [comparison, setComparison] = useState(null)
  const [copied, setCopied] = useState(false)
  const currentRequest = useRef(null)
  const editVersion = useRef(0)
  const editor = useRef(null)
  const cards = useRef(new Map())
  useEffect(() => {
    api('metrics').then(setMetrics).catch(e => setError(e.message))
    return () => currentRequest.current?.abort()
  }, [])
  const reset = () => {
    editVersion.current += 1
    currentRequest.current?.abort()
    setResult(null); setComparison(null); setDecisions({}); setActive(null); setMode('input'); setError(''); setBusy(false)
  }
  function selectExample(sample) {
    reset()
    setText(sample)
    requestAnimationFrame(() => editor.current?.focus())
  }
  async function check() {
    const controller = new AbortController()
    currentRequest.current?.abort()
    currentRequest.current = controller
    setError(''); setBusy(true)
    try {
      const data = await api('correct', { text, model }, controller.signal)
      if (controller.signal.aborted) return
      setResult(data); setDecisions({}); setComparison(null); setActive(null); setMode('review')
    } catch (e) {
      if (!controller.signal.aborted) setError(e.message)
    } finally {
      if (!controller.signal.aborted) setBusy(false)
    }
  }
  async function compare() {
    const version = editVersion.current
    const other = model === 'baseline' ? 'context' : 'baseline'
    try {
      const data = await api('correct', { text, model: other })
      if (editVersion.current === version) setComparison({ model: other, text: data.text })
    } catch (e) {
      if (editVersion.current === version) setError(e.message)
    }
  }
  const suggestions = result?.suggestions ?? []
  const pending = suggestions.filter(s => !decisions[s.start]).length
  const count = Array.from(text).length
  function apply(item, replacement) {
    setDecisions(prev => ({ ...prev, [item.start]: { status: replacement ? 'accepted' : 'ignored', text: replacement ?? item.original } }))
  }
  function focus(start) {
    setActive(start)
    cards.current.get(start)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }
  async function copy() {
    const chars = Array.from(text)
    for (const item of [...suggestions].reverse()) {
      if (decisions[item.start]?.status === 'accepted') chars.splice(item.start, item.end-item.start, ...Array.from(decisions[item.start].text))
    }
    try {
      await navigator.clipboard.writeText(chars.join(''))
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch { setError('Clipboard access could not be completed.') }
  }

  return <>
    <header className="top"><div className="top-inner">
      <a href="/" className="brand"><span className="brand-mark" aria-hidden="true">Т</span><span>TilFix <small>AI</small></span></a>
      <nav aria-label="Main navigation">
        <button aria-current={tab === 'editor' ? 'page' : undefined} onClick={() => setTab('editor')}><Icon name="edit" size={16}/> Editor</button>
        <button aria-current={tab === 'benchmark' ? 'page' : undefined} onClick={() => setTab('benchmark')}><Icon name="stats" size={17}/> Benchmark</button>
      </nav>
    </div></header>
    <main>
      {tab === 'editor' ? <section className="intro">
        <div className="intro-copy">
          <div className="language-pair"><span lang="kk">Қазақша</span> <span className="pair-plus">+</span> <span lang="ru">Русский</span></div>
          <h1>Mixed-language <em>spell check.</em></h1>
          <p>Restore Kazakh letters, check case endings, and review each edit in context.</p>
        </div>
        <CaseSpecimen onTry={() => selectExample(examples[3])}/>
      </section> : <section className="intro report-intro">
        <div className="intro-copy">
          <h1>Model <em>benchmark.</em></h1>
          <p>Compare measured accuracy on generated typos and annotated messages.</p>
        </div>
      </section>}
      {error && <p className="error" role="alert">{error}</p>}
      {tab === 'benchmark' ? <Benchmark data={metrics}/> : <>
        <div className="workspace">
          <section className="card document" aria-label="Proofreading editor">
            <div className="card-head"><h2>Your text</h2>
              <label className="model-select"><span>Model</span><select aria-label="Model" value={model} onChange={e => { reset(); setModel(e.target.value) }}>
                {Object.entries(models).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
              </select></label>
            </div>
            <div className="views">
              <button className={mode === 'input' ? 'selected' : ''} aria-pressed={mode === 'input'} onClick={() => { setMode('input'); setTimeout(() => editor.current?.focus(), 0) }}>Input</button>
              <button className={mode === 'review' ? 'selected' : ''} aria-pressed={mode === 'review'} disabled={!result} onClick={() => setMode('review')}>Review</button>
              {result && <button className="copy" onClick={copy}><Icon name="copy" size={16}/>{copied ? 'Copied' : 'Copy text'}</button>}
            </div>
            <div className="proof-sheet">
              {mode === 'input' ? <textarea aria-label="Text to check" ref={editor} value={text} spellCheck={false}
                onChange={e => { reset(); setText(e.target.value) }} placeholder="Type or paste your message…" /> :
                <Review text={text} suggestions={suggestions} decisions={decisions} active={active} onFocus={focus}/>}
            </div>
            <div className="editor-footer">
              <span className={count > 3500 ? 'error' : 'muted'}>{count.toLocaleString()} / 3,500 characters</span>
              <button className="primary" onClick={check} disabled={busy || !text.trim() || count > 3500}>
                {busy ? 'Checking…' : 'Check spelling'}<Icon name="arrow" size={18}/>
              </button>
            </div>
          </section>
          <aside className="card side" aria-label="Suggestions" aria-live="polite">
            <div className="card-head"><h2>Margin notes</h2>{result && <span className="count" aria-label={pending + ' pending suggestions'}>{pending}</span>}</div>
            {!result && <div className="empty"><span className="empty-icon"><Icon name="proof" size={33}/></span><strong>Ready to check</strong>
              <p>Check your text to see spelling suggestions here.</p></div>}
            {result && !suggestions.length && <div className="empty"><span className="empty-icon"><Icon name="check"/></span><strong>No suggestions</strong></div>}
            {suggestions.length > 0 && <div className="suggestions">
              {suggestions.map(item => <article key={item.start} ref={el => { if (el) cards.current.set(item.start, el); else cards.current.delete(item.start) }}
                className={'suggestion ' + (active === item.start ? 'featured' : '')}>
                <div className="suggestion-title"><b>{item.original}</b><span>{item.reason}</span></div>
                {decisions[item.start] ? <div className="decision">{decisions[item.start].status === 'accepted' ? 'Accepted: ' + decisions[item.start].text : 'Ignored'}
                  <button onClick={() => setDecisions(prev => { const updated = { ...prev }; delete updated[item.start]; return updated })}>Undo</button></div> :
                <><div className="alternatives">{item.alternatives.map(alt => <button key={alt.text} onClick={() => apply(item, alt.text)} title={languages[alt.language]}>{alt.text}</button>)}</div>
                  <div className="decision"><small>{languages[item.alternatives[0].language]}{!item.auto ? ' · Review manually' : ''}</small>
                    <button onClick={() => apply(item)}>Ignore</button></div></>}
              </article>)}
            </div>}
          </aside>
        </div>
        <div className="extras"><span>Try an example</span>{examples.map((sample, i) =>
          <button key={sample} onClick={() => selectExample(sample)}>{['Campus', 'Class', 'Chat', 'Case endings'][i]}<span aria-hidden="true">↗</span></button>)}</div>
        {result && <section className="card comparison">
          <div className="card-head"><b>Model comparison</b><button className="secondary" onClick={compare}>Compare with {model === 'baseline' ? 'context' : 'baseline'} <Icon name="arrow" size={15}/></button></div>
          {comparison && <div className="compare-grid">
            <div><b>{models[model]}</b><p>{result.text}</p></div>
            <div><b>{models[comparison.model]}</b><p>{comparison.text}</p></div>
          </div>}
          <details className="tokens"><summary>Token languages</summary><div>
            {result.tokens.map(t => <span key={t.start}><b>{t.text}</b> <small>{languages[t.language]}</small></span>)}
          </div></details>
        </section>}
      </>}
    </main>
  </>
}

createRoot(document.getElementById('root')).render(<App />)
