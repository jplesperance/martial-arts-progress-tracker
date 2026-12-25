export type Identity = {
  account_id: string;
  username: string;
  role: 'student' | 'instructor';
  csrf_token: string;
};

export class SessionRequestError extends Error {
  constructor(readonly status: number) {
    super('Session request failed');
  }
}

function identity(value: unknown): Identity {
  if (typeof value !== 'object' || value === null) throw new SessionRequestError(503);
  const fields = value as Record<string, unknown>;
  if (
    Object.keys(fields).length !== 4 ||
    typeof fields.account_id !== 'string' ||
    !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(fields.account_id) ||
    typeof fields.username !== 'string' ||
    !/^[a-z0-9][a-z0-9._-]{2,31}$/.test(fields.username) ||
    (fields.role !== 'student' && fields.role !== 'instructor') ||
    typeof fields.csrf_token !== 'string' ||
    !/^[A-Za-z0-9_-]{43}$/.test(fields.csrf_token)
  ) {
    throw new SessionRequestError(503);
  }
  return {
    account_id: fields.account_id,
    username: fields.username,
    role: fields.role,
    csrf_token: fields.csrf_token,
  };
}

async function request(
  path: '' | '/login' | '/logout' | '/password' | '/activity',
  signal: AbortSignal,
  csrf?: string,
  input?: Record<string, string>,
): Promise<Response> {
  const headers: Record<string, string> = {};
  if (path) headers['X-R002-Request'] = '1';
  if (csrf !== undefined) headers['X-CSRF-Token'] = csrf;
  if (input !== undefined) headers['Content-Type'] = 'application/json';
  const response = await fetch('/api/v1/session' + path, {
    method: path ? 'POST' : 'GET',
    credentials: 'same-origin',
    cache: 'no-store',
    redirect: 'error',
    headers,
    signal,
    ...(input === undefined ? {} : {body: JSON.stringify(input)}),
  });
  if (!response.ok) throw new SessionRequestError(response.status);
  return response;
}

export async function viewSession(signal: AbortSignal): Promise<Identity | null> {
  try {
    return identity(await (await request('', signal)).json());
  } catch (error) {
    if (error instanceof SessionRequestError && error.status === 401) return null;
    throw error;
  }
}

export async function signIn(username: string, password: string, signal: AbortSignal) {
  return identity(await (await request('/login', signal, undefined, {username, password})).json());
}

export async function signOut(csrf: string, signal: AbortSignal) {
  await request('/logout', signal, csrf);
}

export async function changePassword(csrf: string, current: string, updated: string, signal: AbortSignal) {
  await request('/password', signal, csrf, {current_password: current, new_password: updated});
}

export async function recordActivity(csrf: string, signal: AbortSignal) {
  await request('/activity', signal, csrf);
}
