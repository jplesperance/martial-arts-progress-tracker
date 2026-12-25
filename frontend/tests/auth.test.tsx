import '@testing-library/jest-dom/vitest';
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import App from '../src/App';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

it('offers a masked sign-in form after a ready service reports no session', async () => {
  vi.stubGlobal('fetch', vi.fn().mockImplementation((path: string) => {
    if (path === '/api/v1/status') {
      return Promise.resolve(new Response(JSON.stringify({
        application: 'Black Tiger Martial Arts Tracker', version: 'test', status: 'ready',
      })));
    }
    return Promise.resolve(new Response('{}', { status: 401 }));
  }));
  render(<App />);
  expect(await screen.findByLabelText('Password')).toHaveAttribute('type', 'password');
  expect(screen.getByRole('button', { name: 'Sign in' })).toBeInTheDocument();
});

const student = {
  account_id: '844702de-3ddd-40f1-b219-ea5cd72ded30',
  username: 'student-test',
  role: 'student',
  csrf_token: 'x'.repeat(43),
};

function useSessionFetch(initial: unknown = null) {
  let current = initial;
  const fetcher = vi.fn().mockImplementation((path: string, request?: RequestInit) => {
    if (path === '/api/v1/status') {
      return Promise.resolve(new Response(JSON.stringify({
        application: 'Black Tiger Martial Arts Tracker', version: 'test', status: 'ready',
      })));
    }
    if (path === '/api/v1/session/login') {
      const body = JSON.parse(String(request?.body)) as Record<string, string>;
      if (body.username === 'limited') return Promise.resolve(new Response(null, {status: 429}));
      if (body.username === 'denied') return Promise.resolve(new Response(null, {status: 401}));
      if (body.username === 'unavailable') return Promise.reject(new TypeError('offline'));
      if (body.username === 'conflict') {
        current = student;
        return Promise.resolve(new Response(null, {status: 409}));
      }
      current = student;
    }
    if (path.endsWith('/logout') || path.endsWith('/password')) {
      current = null;
      return Promise.resolve(new Response(null, {status: 204}));
    }
    if (path.endsWith('/activity')) return Promise.resolve(new Response(null, {status: 204}));
    return Promise.resolve(new Response(JSON.stringify(current), {status: current ? 200 : 401}));
  });
  vi.stubGlobal('fetch', fetcher);
  return fetcher;
}

it('opens a session with exact login headers and then signs out with proof', async () => {
  const fetcher = useSessionFetch();
  render(<App />);
  fireEvent.change(await screen.findByLabelText('Username'), {target: {value: 'student-test'}});
  const control = screen.getByLabelText('Password');
  fireEvent.change(control, {target: {value: 'synthetic password'}});
  fireEvent.click(screen.getByRole('button', {name: 'Sign in'}));
  expect(await screen.findByText('student-test')).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledWith('/api/v1/session/login', expect.objectContaining({
    method: 'POST',
    headers: {'X-R002-Request': '1', 'Content-Type': 'application/json'},
    credentials: 'same-origin',
  }));
  fireEvent.click(screen.getByRole('button', {name: 'Sign out'}));
  expect(await screen.findByLabelText('Password')).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledWith('/api/v1/session/logout', expect.objectContaining({
    headers: {'X-R002-Request': '1', 'X-CSRF-Token': student.csrf_token},
  }));
});

it('clears identity after changing the password and revalidates passively', async () => {
  const fetcher = useSessionFetch(student);
  render(<App />);
  expect(await screen.findByText('student-test')).toBeInTheDocument();
  fireEvent.focus(window);
  await waitFor(() => expect(fetcher.mock.calls.filter(([path]) => path === '/api/v1/session').length).toBe(2));
  fireEvent.pointerDown(window);
  expect(fetcher.mock.calls.some(([path]) => path === '/api/v1/session/activity')).toBe(false);
  fireEvent.change(screen.getByLabelText('Current password'), {target: {value: 'old synthetic passphrase'}});
  fireEvent.change(screen.getByLabelText('New password'), {target: {value: 'new synthetic passphrase'}});
  fireEvent.click(screen.getByRole('button', {name: 'Change password'}));
  expect(await screen.findByLabelText('Password')).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledWith('/api/v1/session/password', expect.objectContaining({
    headers: {'Content-Type': 'application/json', 'X-R002-Request': '1', 'X-CSRF-Token': student.csrf_token},
  }));
});

it.each([
  ['limited', 'Try again shortly'], ['denied', 'Sign-in failed'],
  ['unavailable', 'Sign-in failed'], ['conflict', 'Sign-in failed'],
])('handles a %s sign-in without retaining entered credentials', async (name, notice) => {
  useSessionFetch();
  render(<App />);
  fireEvent.change(await screen.findByLabelText('Username'), {target: {value: name}});
  fireEvent.change(screen.getByLabelText('Password'), {target: {value: 'synthetic password'}});
  fireEvent.click(screen.getByRole('button', {name: 'Sign in'}));
  expect(await screen.findByText(notice)).toBeInTheDocument();
  expect(screen.queryByDisplayValue('synthetic password')).toBeNull();
  if (name === 'conflict') expect(await screen.findByText('student-test')).toBeInTheDocument();
});

it.each([
  42, {...student, unexpected: true}, {...student, account_id: 7}, {...student, account_id: 'invalid'},
  {...student, username: 5}, {...student, username: 'INVALID'}, {...student, role: 'operator'},
  {...student, csrf_token: 5}, {...student, csrf_token: 'invalid'},
])('rejects malformed current-session data %#', async value => {
  useSessionFetch(value);
  render(<App />);
  expect(await screen.findByText('Sign-in unavailable')).toBeInTheDocument();
  expect(screen.getByLabelText('Password')).toBeInTheDocument();
});

it('only sends visible trusted activity, bounds repeats, and clears a stale identity', async () => {
  const events = vi.spyOn(window, 'addEventListener');
  const visible = vi.spyOn(document, 'visibilityState', 'get');
  visible.mockReturnValue('hidden');
  const fetcher = useSessionFetch(student);
  render(<App />);
  expect(await screen.findByText('student-test')).toBeInTheDocument();
  const listener = events.mock.calls.find(([type]) => type === 'pointerdown')?.[1];
  if (typeof listener !== 'function') throw new Error('Missing activity listener');
  const trusted = {isTrusted: true} as Event;
  await act(async () => listener(trusted));
  expect(fetcher.mock.calls.some(([path]) => path === '/api/v1/session/activity')).toBe(false);
  visible.mockReturnValue('visible');
  fetcher.mockResolvedValueOnce(new Response(null, {status: 204}));
  await act(async () => listener(trusted));
  await act(async () => listener(trusted));
  expect(fetcher.mock.calls.filter(([path]) => path === '/api/v1/session/activity')).toHaveLength(1);
  const clock = vi.spyOn(performance, 'now').mockReturnValue(1_000_000);
  fetcher.mockResolvedValueOnce(new Response(null, {status: 401}));
  await act(async () => listener(trusted));
  expect(await screen.findByText('Sign in again')).toBeInTheDocument();
  clock.mockRestore();
});
