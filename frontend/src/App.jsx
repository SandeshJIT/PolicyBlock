import { useEffect, useState } from 'react'

import { evaluateRule, extractRule, getSamples } from './api.js'
import { approveAllClear } from './ruleEdits.js'
import PolicyInput from './PolicyInput.jsx'
import RuleDraft from './RuleDraft.jsx'

function App() {
  const [samples, setSamples] = useState([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(null) // "drafting" | "running" | null
  const [error, setError] = useState(null)
  const [draft, setDraft] = useState(null) // { unmapped, source } from /api/extract
  const [rule, setRule] = useState(null) // the draft rule with the admin's edits
  const [run, setRun] = useState(null) // the result of /api/evaluate

  useEffect(() => {
    getSamples()
      .then(setSamples)
      .catch((err) => setError(err.message))
  }, [])

  async function call(kind, work) {
    setBusy(kind)
    setError(null)
    try {
      await work()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(null)
    }
  }

  function draftRules() {
    setDraft(null)
    setRule(null)
    setRun(null)
    return call('drafting', async () => {
      const result = await extractRule(text)
      setDraft(result)
      // Clear conditions start approved; only ambiguous ones wait for the admin.
      setRule(approveAllClear(result.rule))
    })
  }

  function editRule(newRule) {
    setRule(newRule)
    setRun(null) // an old result no longer matches the edited rule
  }

  function runMatching() {
    return call('running', async () => setRun(await evaluateRule(rule)))
  }

  const counts = run?.result.counts

  return (
    <main>
      <h1>PolicyBlock</h1>
      <p>Who does a new immigration policy affect, and why?</p>

      <PolicyInput
        samples={samples}
        text={text}
        onTextChange={setText}
        onDraft={draftRules}
        loading={busy === 'drafting'}
      />
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {rule && (
        <RuleDraft
          rule={rule}
          unmapped={draft.unmapped}
          source={draft.source}
          onRuleChange={editRule}
          onRun={runMatching}
          running={busy === 'running'}
        />
      )}
      {counts && (
        <p className="card counts">
          <b>{counts.affected}</b> affected · <b>{counts.not_affected}</b> not affected ·{' '}
          <b>{counts.cant_tell}</b> can't tell
        </p>
      )}

      <p className="note">Case study prototype. Synthetic data only. Not legal advice.</p>
    </main>
  )
}

export default App
