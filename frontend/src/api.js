// Calls to the PolicyBlock API. Every failure becomes an Error with a readable message.

async function request(path, options) {
  let response
  try {
    response = await fetch(path, options)
  } catch {
    throw new Error('Could not reach the server. Is the backend running?')
  }
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    // Our errors send detail as a sentence; FastAPI's own validation errors send a list.
    const detail = typeof body?.detail === 'string' ? body.detail : 'The request was invalid.'
    throw new Error(detail)
  }
  return body
}

function postJson(path, data) {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
}

export const getSamples = () => request('/api/samples')
export const extractRule = (text) => postJson('/api/extract', { text })
export const evaluateRule = (rule) => postJson('/api/evaluate', { rule })
