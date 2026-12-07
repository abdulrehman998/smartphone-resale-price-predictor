const BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'https://smartphone-resale-price-predictor.onrender.com'
).replace(/\/+$/, '')

// Render's free tier sleeps when idle; the first request can take ~1 minute.
const TIMEOUT_MS = 90_000

async function request(path, options = {}) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS)
  try {
    const res = await fetch(`${BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: { 'Content-Type': 'application/json', ...options.headers },
    })
    const body = await res.json().catch(() => null)
    if (!res.ok) {
      const detail = Array.isArray(body?.detail)
        ? body.detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join('; ')
        : body?.detail
      throw new Error(detail || `Request failed (${res.status})`)
    }
    return body
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error('The server took too long to respond. Please try again.')
    }
    if (err instanceof TypeError) {
      throw new Error('Could not reach the server. Check your connection.')
    }
    throw err
  } finally {
    clearTimeout(timer)
  }
}

export const checkHealth = () => request('/health')

export const predictPrice = (input) =>
  request('/predict', { method: 'POST', body: JSON.stringify(input) })
