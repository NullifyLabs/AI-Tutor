"use client";

import { useState, useMemo, useEffect } from "react";
import { useSession } from "next-auth/react";
import { useRouter } from "next/navigation";
import { useAdminUsers } from "@/hooks/use-admin";
import { UserStatsCards } from "./components/user-stats-cards";
import { UserFilters } from "./components/user-filters";
import { UserTable } from "./components/user-table";

const USERS_PER_PAGE = 10;

export default function AdminUsersPage() {
  const { data: session, status } = useSession();
  const router = useRouter();

  // Filter state
  const [search, setSearch] = useState("");
  const [role, setRole] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [currentPage, setCurrentPage] = useState(1);

  // Debounced search
  const [debouncedSearch, setDebouncedSearch] = useState("");

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setCurrentPage(1); // Reset to first page on search
    }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  // Reset page when filters change
  useEffect(() => {
    setCurrentPage(1);
  }, [role, statusFilter]);

  // Build filter object
  const filters = useMemo(() => {
    const f: {
      search?: string;
      role?: string;
      is_active?: boolean;
      skip: number;
      limit: number;
    } = {
      skip: (currentPage - 1) * USERS_PER_PAGE,
      limit: USERS_PER_PAGE,
    };

    if (debouncedSearch) f.search = debouncedSearch;
    if (role) f.role = role;
    if (statusFilter === "active") f.is_active = true;
    if (statusFilter === "inactive") f.is_active = false;

    return f;
  }, [debouncedSearch, role, statusFilter, currentPage]);

  const { data, isLoading, error } = useAdminUsers(filters);

  // Redirect non-admins
  useEffect(() => {
    if (status === "loading") return;
    if (!session || session.user?.role !== "admin") {
      router.push("/dashboard");
    }
  }, [session, status, router]);

  // Calculate pagination
  const totalPages = data ? Math.ceil(data.total / USERS_PER_PAGE) : 1;

  // Don't render for non-admins
  if (status === "loading") {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  if (!session || session.user?.role !== "admin") {
    return null;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-foreground">User Management</h1>
        <p className="text-muted-foreground">
          Manage users, roles, and account status
        </p>
      </div>

      {/* Stats Cards */}
      <UserStatsCards />

      {/* Filters */}
      <UserFilters
        search={search}
        onSearchChange={setSearch}
        role={role}
        onRoleChange={setRole}
        status={statusFilter}
        onStatusChange={setStatusFilter}
      />

      {/* Error State */}
      {error && (
        <div className="rounded-md bg-red-50 p-4 text-red-700">
          {error.message}
        </div>
      )}

      {/* User Table */}
      <UserTable
        users={data?.users ?? []}
        isLoading={isLoading}
        currentPage={currentPage}
        totalPages={totalPages}
        onPageChange={setCurrentPage}
      />
    </div>
  );
}
