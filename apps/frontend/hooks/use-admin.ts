"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { api } from "@/lib/api";

// Types
export interface User {
  id: string;
  email: string;
  name: string | null;
  role: "student" | "instructor" | "admin";
  is_active: boolean;
  created_at: string;
}

export interface UserStats {
  total_users: number;
  active_users: number;
  inactive_users: number;
  users_by_role: Record<string, number>;
  new_users_this_week: number;
}

export interface UserListWithTotal {
  users: User[];
  total: number;
}

export interface AdminUserFilters {
  search?: string;
  role?: string;
  is_active?: boolean;
  skip?: number;
  limit?: number;
}

export interface AdminUserUpdate {
  name?: string;
  email?: string;
}

/**
 * Hook for fetching users with filters (admin only).
 */
export function useAdminUsers(filters: AdminUserFilters = {}) {
  const { data: session } = useSession();
  const token = session?.accessToken;

  const queryParams = new URLSearchParams();
  if (filters.search) queryParams.set("search", filters.search);
  if (filters.role) queryParams.set("role", filters.role);
  if (filters.is_active !== undefined) queryParams.set("is_active", String(filters.is_active));
  if (filters.skip !== undefined) queryParams.set("skip", String(filters.skip));
  if (filters.limit !== undefined) queryParams.set("limit", String(filters.limit));

  const queryString = queryParams.toString();
  const endpoint = `/users${queryString ? `?${queryString}` : ""}`;

  return useQuery({
    queryKey: ["admin", "users", filters],
    queryFn: async (): Promise<UserListWithTotal | null> => {
      const response = await api.get<UserListWithTotal>(endpoint, token);
      if (response.error) {
        throw new Error(response.error.detail);
      }
      return response.data;
    },
    enabled: !!session && session.user?.role === "admin",
  });
}

/**
 * Hook for fetching user statistics (admin only).
 */
export function useUserStats() {
  const { data: session } = useSession();
  const token = session?.accessToken;

  return useQuery({
    queryKey: ["admin", "users", "stats"],
    queryFn: async (): Promise<UserStats | null> => {
      const response = await api.get<UserStats>("/users/stats", token);
      if (response.error) {
        throw new Error(response.error.detail);
      }
      return response.data;
    },
    enabled: !!session && session.user?.role === "admin",
  });
}

/**
 * Hook for updating a user's details (admin only).
 */
export function useUpdateUser() {
  const { data: session } = useSession();
  const token = session?.accessToken;
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      userId,
      data,
    }: {
      userId: string;
      data: AdminUserUpdate;
    }) => {
      const response = await api.patch<User>(`/users/${userId}`, data, token);
      if (response.error) {
        throw new Error(response.error.detail);
      }
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "users"] });
    },
  });
}

/**
 * Hook for updating a user's role (admin only).
 */
export function useUpdateUserRole() {
  const { data: session } = useSession();
  const token = session?.accessToken;
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      userId,
      role,
    }: {
      userId: string;
      role: "student" | "instructor" | "admin";
    }) => {
      const response = await api.patch<User>(
        `/users/${userId}/role?role=${role}`,
        {},
        token
      );
      if (response.error) {
        throw new Error(response.error.detail);
      }
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "users"] });
    },
  });
}

/**
 * Hook for activating a user (admin only).
 */
export function useActivateUser() {
  const { data: session } = useSession();
  const token = session?.accessToken;
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (userId: string) => {
      const response = await api.post<User>(
        `/users/${userId}/activate`,
        {},
        token
      );
      if (response.error) {
        throw new Error(response.error.detail);
      }
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "users"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "users", "stats"] });
    },
  });
}

/**
 * Hook for deactivating a user (admin only).
 */
export function useDeactivateUser() {
  const { data: session } = useSession();
  const token = session?.accessToken;
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (userId: string) => {
      const response = await api.post<User>(
        `/users/${userId}/deactivate`,
        {},
        token
      );
      if (response.error) {
        throw new Error(response.error.detail);
      }
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "users"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "users", "stats"] });
    },
  });
}
