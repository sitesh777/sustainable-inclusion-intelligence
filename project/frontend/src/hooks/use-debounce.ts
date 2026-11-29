"use client";

import { useEffect, useState } from "react";

/** Generic debounce for search-as-you-type values. */
export function useDebounce<T>(value: T, delay = 220): T {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);

  return debounced;
}
