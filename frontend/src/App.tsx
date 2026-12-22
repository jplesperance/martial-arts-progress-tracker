import { useEffect, useState } from 'react';
import { getStatus } from './status';
import type { FoundationStatus } from './status';

type State = { phase: 'loading' | 'unavailable' } | { phase: 'ready'; data: FoundationStatus };

export default function App() {
  const [state, setState] = useState<State>({ phase: 'loading' });
  useEffect(() => {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 4500);
    let mounted = true;
    getStatus(controller.signal).then(
      data => { if (mounted) setState({ phase: 'ready', data }); },
      () => { if (mounted) setState({ phase: 'unavailable' }); },
    ).finally(() => window.clearTimeout(timeout));
    return () => { mounted = false; controller.abort(); window.clearTimeout(timeout); };
  }, []);

  return (
    <main>
      <h1>Black Tiger Martial Arts Tracker</h1>
      {state.phase === 'loading' && <p role="status">Checking service availability…</p>}
      {state.phase === 'unavailable' && <p role="alert">Unavailable</p>}
      {state.phase === 'ready' && <>
        <p role="status">Ready</p>
        <p>Version <span>{state.data.version}</span></p>
        <p>No training records have been initialized.</p>
      </>}
    </main>
  );
}
