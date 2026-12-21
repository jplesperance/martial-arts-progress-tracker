import { cleanup, render, screen } from '@testing-library/react';
import '@testing-library/jest-dom/vitest';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from '../src/App';

describe('foundation shell', () => {
  afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
  it('shows the ready empty state and version', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({
      application: 'Black Tiger Martial Arts Tracker', version: 'test-version', status: 'ready',
    }), { status: 200 })));
    render(<App />);
    expect(await screen.findByText('Ready')).toBeVisible();
    expect(screen.getByText('test-version')).toBeVisible();
    expect(screen.getByText(/No training records/)).toBeVisible();
    expect(fetch).toHaveBeenCalledWith('/api/v1/status', expect.anything());
    vi.unstubAllGlobals();
  });
  it('shows unavailable without claiming empty starting state', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('', { status: 503 })));
    render(<App />);
    expect(await screen.findByText('Unavailable')).toBeVisible();
    expect(screen.queryByText(/No training records/)).not.toBeInTheDocument();
    vi.unstubAllGlobals();
  });
  it('shows a loading state while waiting for the local API', () => {
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(new Promise(() => {})));
    render(<App />);
    expect(screen.getByRole('status')).toHaveTextContent('Checking service availability');
    expect(screen.queryByText(/No training records/)).not.toBeInTheDocument();
  });
  it('reports network failure and malformed readiness as unavailable', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('network unavailable')));
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Unavailable');
    cleanup();
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({status: 'ready'}), {status: 200})));
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Unavailable');
  });
});
