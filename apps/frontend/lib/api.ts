/**
 * API client for communicating with the backend.
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export interface ApiResponse<T> {
  data: T | null;
  error: ApiError | null;
  meta?: {
    cursor?: string;
    hasMore?: boolean;
    total?: number;
  };
}

export interface ApiError {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance?: string;
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private async getAuthHeaders(): Promise<HeadersInit> {
    // In client components, we'll pass the token explicitly
    // In server components, we can use the auth() function
    return {
      "Content-Type": "application/json",
    };
  }

  async request<T>(
    endpoint: string,
    options: RequestInit = {},
    token?: string
  ): Promise<ApiResponse<T>> {
    const url = `${this.baseUrl}${endpoint}`;
    const headers: HeadersInit = {
      "Content-Type": "application/json",
      ...options.headers,
    };

    if (token) {
      (headers as Record<string, string>)["Authorization"] = `Bearer ${token}`;
    }

    try {
      const response = await fetch(url, {
        ...options,
        headers,
      });

      const json = await response.json();

      if (!response.ok) {
        return {
          data: null,
          error: json.error || {
            type: "api_error",
            title: "API Error",
            status: response.status,
            detail: json.detail || "An error occurred",
          },
        };
      }

      return json as ApiResponse<T>;
    } catch (error) {
      return {
        data: null,
        error: {
          type: "network_error",
          title: "Network Error",
          status: 0,
          detail: error instanceof Error ? error.message : "Unknown error occurred",
        },
      };
    }
  }

  get<T>(endpoint: string, token?: string) {
    return this.request<T>(endpoint, { method: "GET" }, token);
  }

  post<T>(endpoint: string, body: unknown, token?: string) {
    return this.request<T>(
      endpoint,
      {
        method: "POST",
        body: JSON.stringify(body),
      },
      token
    );
  }

  put<T>(endpoint: string, body: unknown, token?: string) {
    return this.request<T>(
      endpoint,
      {
        method: "PUT",
        body: JSON.stringify(body),
      },
      token
    );
  }

  patch<T>(endpoint: string, body: unknown, token?: string) {
    return this.request<T>(
      endpoint,
      {
        method: "PATCH",
        body: JSON.stringify(body),
      },
      token
    );
  }

  delete<T>(endpoint: string, token?: string) {
    return this.request<T>(endpoint, { method: "DELETE" }, token);
  }
}

export const api = new ApiClient(API_BASE_URL);
