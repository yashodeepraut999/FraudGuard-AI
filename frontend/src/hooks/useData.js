import { useEffect, useState } from "react";
import { api } from "../services/api";
export function useData(path, interval = 0, version = 0) {
  const [state, set] = useState({});
  useEffect(() => {
    let done = false,
      timer;
    async function run() {
      try {
        const data = await api(path);
        if (!done) set({ path, data });
      } catch (e) {
        if (!done) set({ path, error: e.message });
      }
      if (!done && interval) timer = setTimeout(run, interval);
    }
    if (path) run();
    return () => {
      done = true;
      clearTimeout(timer);
    };
  }, [path, interval, version]);
  return state.path === path ? state : {};
}
