import { createContext, useCallback, useContext, useEffect, useState } from 'react'

/** Fetch data and re-fetch whenever `deps` change. */
export function useApi<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const load = useCallback(() => {
    setLoading(true)
    fn().then((d) => { setData(d); setError(null) })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  useEffect(load, [load])
  return { data, error, loading, reload: load, setData }
}

/** Bumped after anything that changes server state, so every page refreshes. */
export const RefreshContext = createContext<{ version: number; bump: () => void }>({ version: 0, bump: () => {} })
export const useRefresh = () => useContext(RefreshContext)

export function useHashRoute(): [string, (r: string) => void] {
  const read = () => window.location.hash.replace(/^#\/?/, '') || 'dashboard'
  const [route, setRoute] = useState(read)
  useEffect(() => {
    const on = () => setRoute(read())
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return [route, (r: string) => { window.location.hash = `/${r}` }]
}
