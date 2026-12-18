// Step 1: pick a sample policy or paste one, then ask the AI to draft the rule.

export default function PolicyInput({ samples, text, onTextChange, onDraft, loading }) {
  function pickSample(event) {
    const sample = samples.find((s) => s.id === event.target.value)
    onTextChange(sample ? sample.text : '')
  }

  return (
    <section className="card">
      <h2 className="card-title">
        <span className="step">1</span> Policy
      </h2>
      <label className="field">
        <span className="field-label">Start from a sample</span>
        <select onChange={pickSample} defaultValue="">
          <option value="">Paste your own…</option>
          {samples.map((sample) => (
            <option key={sample.id} value={sample.id}>
              {sample.title}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        <span className="field-label">Policy text</span>
        <textarea
          value={text}
          onChange={(event) => onTextChange(event.target.value)}
          placeholder="Paste the policy text here"
          rows={7}
        />
      </label>
      <div className="row">
        <span className="hint">{text.length.toLocaleString()} characters</span>
        <button onClick={onDraft} disabled={loading || !text.trim()}>
          {loading ? 'Drafting rules…' : 'Draft rules'}
        </button>
      </div>
    </section>
  )
}
