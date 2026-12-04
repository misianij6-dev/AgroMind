import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api";

export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(!!path);

  // `loading` is true only for the first load; later reloads keep showing the current data.
  const [refreshing, setRefreshing] = useState(false);
  const load = useCallback(async () => {
    if (!path) return;
    setRefreshing(true);
    setError(null);
    try {
      setData(await api<T>(path));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [path]);

  useEffect(() => {
    void load();
  }, [load]);

  return { data, error, loading: loading && data === null, refreshing, reload: load, setData };
}

export function useAction<TArgs extends unknown[], TResult>(fn: (...a: TArgs) => Promise<TResult>) {
  const [result, setResult] = useState<TResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const run = useCallback(
    async (...a: TArgs) => {
      setRunning(true);
      setError(null);
      try {
        const r = await fn(...a);
        setResult(r);
        return r;
      } catch (e) {
        setError((e as Error).message);
        return null;
      } finally {
        setRunning(false);
      }
    },
    [fn],
  );
  return { run, result, error, running, setResult };
}
