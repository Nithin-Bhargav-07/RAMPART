export class ApiClientError extends Error {
  status: number;
  details?: unknown;

  constructor(message: string, status: number, details?: unknown) {
    super(message);
    this.name = 'ApiClientError';
    this.status = status;
    this.details = details;
  }
}

let inMemoryCsrfToken: string | null = null;

export function setCsrfToken(token: string | null): void {
  inMemoryCsrfToken = token;
}

export function getCsrfToken(): string | null {
  return inMemoryCsrfToken;
}

export type QueryParamValue =
  | string
  | number
  | boolean
  | Array<string | number>
  | undefined;

interface RequestOptions extends RequestInit {
  params?: Record<string, QueryParamValue>;
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const { params, headers, ...restOptions } = options;

  let url = endpoint;
  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value === undefined) return;
      if (Array.isArray(value)) {
        value.forEach((item) => searchParams.append(key, String(item)));
      } else {
        searchParams.append(key, String(value));
      }
    });
    const queryString = searchParams.toString();
    if (queryString) {
      url += (url.includes('?') ? '&' : '?') + queryString;
    }
  }

  const reqHeaders = new Headers(headers || {});

  // For non-GET / non-HEAD requests, ensure CSRF token is attached if available
  const method = (restOptions.method || 'GET').toUpperCase();
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    if (inMemoryCsrfToken && !reqHeaders.has('X-CSRF-Token')) {
      reqHeaders.set('X-CSRF-Token', inMemoryCsrfToken);
    }
    if (!reqHeaders.has('Content-Type') && !(restOptions.body instanceof FormData)) {
      reqHeaders.set('Content-Type', 'application/json');
    }
  }

  const response = await fetch(url, {
    ...restOptions,
    headers: reqHeaders,
    credentials: 'include', // Ensures HTTP-only cookie rampart_session is sent
  });

  if (!response.ok) {
    let errorMessage = `HTTP error ${response.status}: ${response.statusText}`;
    let details: unknown = undefined;

    try {
      const data = await response.json();
      details = data;
      if (typeof data.detail === 'string') {
        errorMessage = data.detail;
      } else if (data.detail && typeof data.detail === 'object') {
        errorMessage = (data.detail as { message?: string }).message || JSON.stringify(data.detail);
      } else if (typeof data.message === 'string') {
        errorMessage = data.message;
      }
    } catch {
      // Body is not JSON
    }

    throw new ApiClientError(errorMessage, response.status, details);
  }

  if (response.status === 204) {
    return {} as T;
  }

  try {
    return (await response.json()) as T;
  } catch {
    return {} as T;
  }
}
