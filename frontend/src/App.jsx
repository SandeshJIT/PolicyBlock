import { useEffect, useState } from 'react'

import { extractRule, getSamples } from './api.js'
import PolicyInput from './PolicyInput.jsx'
import RuleDraft from './RuleDraft.jsx'

function App() {
  const [samples, setSamples] = useState([])
  const [text, setText] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [draft, setDraft] = useState(null)

  useEffect(() => {
    getSamples()
      .then(setSamples)
      .catch((err) => setError(err.message))
  }, [])

  async function draftRules() {
    setLoading(true)
    setError(null)
    setDraft(null)
    try {
      setDraft(await extractRule(text))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main>
      <h1>PolicyBlock</h1>
      <p>Who does a new immigration policy affect, and why?</p>

      <PolicyInput
        samples={samples}
        text={text}
        onTextChange={setText}
        onDraft={draftRules}
        loading={loading}
      />
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {draft && <RuleDraft draft={draft} />}

      <p className="note">Case study prototype. Synthetic data only. Not legal advice.</p>
    </main>
  )
}

export default App
