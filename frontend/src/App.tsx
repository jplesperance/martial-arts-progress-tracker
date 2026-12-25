import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { SessionRequestError, changePassword, recordActivity, signIn, signOut, viewSession } from './auth';
import type { Identity } from './auth';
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
        <AccountPanel />
      </>}
    </main>
  );
}


function AccountPanel() {
  const [account, setAccount] = useState<Identity | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const currentRequest = useRef<AbortController | null>(null);
  const refreshRequest = useRef<AbortController | null>(null);
  const channel = useRef<BroadcastChannel | null>(null);
  const lastActivity = useRef(-Infinity);

  useEffect(() => {
    function synchronize() {
      if (currentRequest.current) return;
      refreshRequest.current?.abort();
      const request = new AbortController();
      refreshRequest.current = request;
      void viewSession(request.signal).then(
        identity => {
          if (!request.signal.aborted && !currentRequest.current) {
            setAccount(identity);
            setLoaded(true);
          }
        },
        () => {
          if (!request.signal.aborted && !currentRequest.current) {
            setAccount(null);
            setLoaded(true);
            setNotice('Sign-in unavailable');
          }
        },
      );
    }
    const broadcast = typeof BroadcastChannel === 'undefined' ? null : new BroadcastChannel('r002-session');
    channel.current = broadcast;
    broadcast?.addEventListener('message', synchronize);
    window.addEventListener('pageshow', synchronize);
    window.addEventListener('focus', synchronize);
    synchronize();
    return () => {
      refreshRequest.current?.abort();
      currentRequest.current?.abort();
      currentRequest.current = null;
      broadcast?.close();
      channel.current = null;
      window.removeEventListener('pageshow', synchronize);
      window.removeEventListener('focus', synchronize);
    };
  }, []);

  useEffect(() => {
    if (!account) return;
    const controller = new AbortController();
    function acknowledge(event: Event) {
      if (!event.isTrusted || document.visibilityState !== 'visible' || currentRequest.current || !account) return;
      const now = performance.now();
      if (now - lastActivity.current < 60_000) return;
      lastActivity.current = now;
      void recordActivity(account.csrf_token, controller.signal).catch(() => {
        if (!controller.signal.aborted && !currentRequest.current) {
          setAccount(null);
          setNotice('Sign in again');
        }
      });
    }
    window.addEventListener('pointerdown', acknowledge);
    window.addEventListener('keydown', acknowledge);
    return () => {
      controller.abort();
      window.removeEventListener('pointerdown', acknowledge);
      window.removeEventListener('keydown', acknowledge);
    };
  }, [account]);

  async function interact(action: (signal: AbortSignal) => Promise<Identity | null>, failure: string) {
    if (currentRequest.current) return;
    const request = new AbortController();
    refreshRequest.current?.abort();
    currentRequest.current = request;
    setBusy(true);
    setNotice('');
    try {
      const identity = await action(request.signal);
      if (!request.signal.aborted) {
        setAccount(identity);
        channel.current?.postMessage('changed');
      }
    } catch (error) {
      if (!request.signal.aborted) {
        const status = error instanceof SessionRequestError ? error.status : 503;
        if (status === 401 || status >= 500) setAccount(null);
        if (status === 409 || status === 403) {
          setAccount(null);
          const live = await viewSession(request.signal).catch(() => null);
          if (!request.signal.aborted) setAccount(live);
        }
        if (!request.signal.aborted) setNotice(status === 429 ? 'Try again shortly' : failure);
      }
    } finally {
      if (currentRequest.current === request) {
        currentRequest.current = null;
        setBusy(false);
      }
    }
  }

  function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    event.currentTarget.reset();
    const username = String(values.get('username') ?? '');
    const password = String(values.get('password') ?? '');
    void interact(signal => signIn(username, password, signal), 'Sign-in failed');
  }

  function updatePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!account) return;
    const values = new FormData(event.currentTarget);
    event.currentTarget.reset();
    const current = String(values.get('current') ?? '');
    const updated = String(values.get('new') ?? '');
    void interact(async signal => {
      await changePassword(account.csrf_token, current, updated, signal);
      return null;
    }, 'Password change failed');
  }

  if (!loaded) return <p>Checking sign-in…</p>;
  return (
    <section aria-label="Local account">
      {notice && <p role="alert">{notice}</p>}
      {account ? <>
        <p>Signed in as <strong>{account.username}</strong> ({account.role})</p>
        <button type="button" disabled={busy} onClick={() => {
          void interact(async signal => {
            await signOut(account.csrf_token, signal);
            return null;
          }, 'Sign-out failed');
        }}>Sign out</button>
        <form className="account-form" onSubmit={updatePassword}>
          <label>Current password<input name="current" type="password" autoComplete="current-password" maxLength={256} required /></label>
          <label>New password<input name="new" type="password" autoComplete="new-password" maxLength={256} required /></label>
          <button disabled={busy}>Change password</button>
        </form>
      </> : <form className="account-form" onSubmit={login}>
        <label>Username<input name="username" autoComplete="username" maxLength={32} required /></label>
        <label>Password<input name="password" type="password" autoComplete="current-password" maxLength={256} required /></label>
        <button disabled={busy}>Sign in</button>
      </form>}
    </section>
  );
}
