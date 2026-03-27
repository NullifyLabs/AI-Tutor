"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { api, ApiResponse } from "@/lib/api";

/**
 * Hook for making authenticated GET requests with TanStack Query.
 */
export function useApiQuery<T>(
  queryKey: string[],
  endpoint: string,
  options?: {
    enabled?: boolean;
    staleTime?: number;
    refetchOnWindowFocus?: boolean;
  }
) {
  const { data: session } = useSession();
  const token = session?.accessToken;

  return useQuery({
    queryKey,
    queryFn: async (): Promise<T | null> => {
      const response = await api.get<T>(endpoint, token);
      if (response.error) {
        throw new Error(response.error.detail);
      }
      return response.data;
    },
    enabled: options?.enabled ?? !!session,
    staleTime: options?.staleTime,
    refetchOnWindowFocus: options?.refetchOnWindowFocus,
  });
}

/**
 * Hook for making authenticated POST/PUT/PATCH/DELETE requests.
 */
export function useApiMutation<TData, TVariables>(
  endpoint: string,
  method: "POST" | "PUT" | "PATCH" | "DELETE" = "POST",
  options?: {
    onSuccess?: (data: TData | null) => void;
    onError?: (error: Error) => void;
    invalidateQueries?: string[][];
  }
) {
  const { data: session } = useSession();
  const token = session?.accessToken;
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (variables: TVariables): Promise<TData | null> => {
      let response: ApiResponse<TData>;

      switch (method) {
        case "POST":
          response = await api.post<TData>(endpoint, variables, token);
          break;
        case "PUT":
          response = await api.put<TData>(endpoint, variables, token);
          break;
        case "PATCH":
          response = await api.patch<TData>(endpoint, variables, token);
          break;
        case "DELETE":
          response = await api.delete<TData>(endpoint, token);
          break;
      }

      if (response.error) {
        throw new Error(response.error.detail);
      }

      return response.data;
    },
    onSuccess: (data) => {
      // Invalidate specified queries
      if (options?.invalidateQueries) {
        options.invalidateQueries.forEach((queryKey) => {
          queryClient.invalidateQueries({ queryKey });
        });
      }
      options?.onSuccess?.(data);
    },
    onError: options?.onError,
  });
}

/**
 * Hook for fetching the current user's profile.
 */
export function useCurrentUser() {
  return useApiQuery<{
    id: string;
    email: string;
    name: string | null;
    role: string;
    image: string | null;
  }>(["user", "me"], "/users/me");
}

/**
 * Hook for fetching courses.
 */
export function useCourses() {
  return useApiQuery<
    Array<{
      id: string;
      title: string;
      slug: string;
      description: string | null;
      level: string;
      language: string;
      is_published: boolean;
    }>
  >(["courses"], "/courses");
}

/**
 * Hook for fetching a single course.
 */
export function useCourse(courseId: string) {
  return useApiQuery<{
    id: string;
    title: string;
    slug: string;
    description: string | null;
    level: string;
    language: string;
    modules: Array<{
      id: string;
      title: string;
      order_index: number;
    }>;
  }>(["courses", courseId], `/courses/${courseId}`, {
    enabled: !!courseId,
  });
}
