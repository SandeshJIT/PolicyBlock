import { useEffect, useState } from 'react'

function App() {
  const [health, setHealth] = useState('checking...')

  useEffect(() => {
    fetch('/api/health')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json()
      })
      .then((data) => setHealth(data.status))
      .catch((err) => setHealth(`unreachable (${err.message})`))
  }, [])

  return (
    <main>
      <h1>PolicyBlock</h1>
      <p>Who does a new immigration policy affect, and why?</p>
      <p>
        Backend health: <strong data-testid="health">{health}</strong>
      </p>
      <p className="note">Case study prototype. Synthetic data only. Not legal advice.</p>
    </main>
  )
}

export default App
