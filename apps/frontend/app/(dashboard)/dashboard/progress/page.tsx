"use client";

import Link from "next/link";
import { useSession } from "next-auth/react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, Button } from "@/components/ui";

interface Course {
  id: string;
  title: string;
  slug: string;
  description: string | null;
  level: string;
  module_count: number;
  section_count: number;
}

interface Enrollment {
  id: string;
  course_id: string;
  enrolled_at: string;
  completed_at: string | null;
  course: Course;
}

interface CourseProgress {
  course_id: string;
  total_sections: number;
  completed_sections: number;
  progress_percent: number;
}

export default function ProgressPage() {
  const { data: session } = useSession();
  const token = session?.accessToken;

  // Fetch user's enrollments
  const { data: enrollmentsResponse, isLoading } = useQuery({
    queryKey: ["enrollments", "me"],
    queryFn: () => api.get<Enrollment[]>("/courses/enrollments/me", token),
    enabled: !!token,
  });

  const enrollments = enrollmentsResponse?.data || [];
  const completedCourses = enrollments.filter((e) => e.completed_at);
  const inProgressCourses = enrollments.filter((e) => !e.completed_at);

  if (isLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold">Your Progress</h1>
        <p className="mt-2 text-muted-foreground">
          Track your learning journey
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-6 md:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Courses Enrolled</CardDescription>
            <CardTitle className="text-4xl">{enrollments.length}</CardTitle>
          </CardHeader>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription>In Progress</CardDescription>
            <CardTitle className="text-4xl">{inProgressCourses.length}</CardTitle>
          </CardHeader>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Completed</CardDescription>
            <CardTitle className="text-4xl">{completedCourses.length}</CardTitle>
          </CardHeader>
        </Card>
      </div>

      {/* In Progress Courses */}
      <div>
        <h2 className="mb-4 text-xl font-semibold">In Progress</h2>
        {inProgressCourses.length === 0 ? (
          <Card>
            <CardContent className="py-8 text-center">
              <p className="text-muted-foreground">
                You haven&apos;t started any courses yet.
              </p>
              <Link href="/dashboard/courses">
                <Button className="mt-4">Browse Courses</Button>
              </Link>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {inProgressCourses.map((enrollment) => (
              <EnrollmentCard
                key={enrollment.id}
                enrollment={enrollment}
                token={token}
              />
            ))}
          </div>
        )}
      </div>

      {/* Completed Courses */}
      {completedCourses.length > 0 && (
        <div>
          <h2 className="mb-4 text-xl font-semibold">Completed</h2>
          <div className="space-y-4">
            {completedCourses.map((enrollment) => (
              <EnrollmentCard
                key={enrollment.id}
                enrollment={enrollment}
                completed
                token={token}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function EnrollmentCard({
  enrollment,
  completed = false,
  token,
}: {
  enrollment: Enrollment;
  completed?: boolean;
  token?: string;
}) {
  // Fetch progress for this course
  const { data: progressResponse } = useQuery({
    queryKey: ["courses", enrollment.course_id, "progress"],
    queryFn: () =>
      api.get<CourseProgress>(`/courses/${enrollment.course_id}/progress`, token),
    enabled: !!token,
  });

  const progress = progressResponse?.data;

  return (
    <Card>
      <CardContent className="flex items-center gap-6 py-4">
        <div className="flex-1">
          <Link
            href={`/dashboard/courses/${enrollment.course_id}`}
            className="font-semibold hover:underline"
          >
            {enrollment.course.title}
          </Link>
          <p className="text-sm text-muted-foreground">
            {enrollment.course.module_count} modules &middot;{" "}
            {enrollment.course.section_count} sections
          </p>
          {progress && (
            <div className="mt-2">
              <div className="mb-1 flex justify-between text-sm">
                <span className="text-muted-foreground">Progress</span>
                <span className="font-medium">{progress.progress_percent}%</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-secondary">
                <div
                  className={`h-full transition-all ${
                    completed ? "bg-green-500" : "bg-primary"
                  }`}
                  style={{ width: `${progress.progress_percent}%` }}
                />
              </div>
            </div>
          )}
        </div>
        <div className="flex items-center gap-2">
          {completed ? (
            <span className="rounded-full bg-green-500/10 px-3 py-1 text-sm font-medium text-green-500">
              Completed
            </span>
          ) : (
            <Link href={`/dashboard/courses/${enrollment.course_id}`}>
              <Button size="sm">Continue</Button>
            </Link>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
