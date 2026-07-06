import { useState, useEffect, useRef, useCallback } from 'react';

export const usePolling = (fetchFn, interval = 5000) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const savedFetchFn = useRef();

  useEffect(() => {
    savedFetchFn.current = fetchFn;
  }, [fetchFn]);

  const poll = useCallback(async (isActive = true) => {
    try {
      const result = await savedFetchFn.current();
      if (isActive) {
        setData(result);
        setError(null);
      }
    } catch (err) {
      if (isActive) setError(err);
    } finally {
      if (isActive) setLoading(false);
    }
  }, []);

  useEffect(() => {
    let isActive = true;
    let timer = null;

    // Initial fetch
    poll(isActive);

    // Setup polling
    if (interval > 0) {
      timer = setInterval(() => poll(isActive), interval);
    }

    return () => {
      isActive = false;
      if (timer) clearInterval(timer);
    };
  }, [interval, poll]);

  return { data, loading, error, refetch: () => poll(true) };
};
