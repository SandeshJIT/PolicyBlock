// Step 1: pick a sample policy or paste one, then ask the AI to draft the rule.

export default function PolicyInput({ samples, text, onTextChange, onDraft, loading }) {
  function pickSample(event) {
    const sample = samples.find((s) => s.id === event.target.value)
    onTextChange(sample ? sample.text : '')
  }

  return (
    <section className="card">
      <h2>1. Policy</h2>
      <label>
        Sample policy{' '}
        <select onChange={pickSample} defaultValue="">
          <option value="">Paste your own…</option>
          {samples.map((sample) => (
            <option key={sample.id} value={sample.id}>
              {sample.title}
            </option>
          ))}
        </select>
      </label>
      <textarea
        value={text}
        onChange={(event) => onTextChange(event.target.value)}
        placeholder="Paste the policy text here"
        rows={6}
      />
      <button onClick={onDraft} disabled={loading || !text.trim()}>
        {loading ? 'Drafting rules…' : 'Draft rules'}
      </button>
    </section>
  )
}
