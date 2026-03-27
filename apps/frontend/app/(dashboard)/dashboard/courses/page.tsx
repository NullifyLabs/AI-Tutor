"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { api } from "@/lib/api";
import { Button, Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui";

interface Course {
  id: string;
  title: string;
  slug: string;
  description: string | null;
  language: string;
  level: string;
  is_published: boolean;
  image_url: string | null;
  module_count: number;
  section_count: number;
}

interface Enrollment {
  id: string;
  course_id: string;
  enrolled_at: string;
  course: Course;
}

const levelColors: Record<string, string> = {
  beginner: "bg-primary/10 text-primary",
  intermediate: "bg-yellow-500/10 text-yellow-500",
  advanced: "bg-red-500/10 text-red-500",
};

export default function CoursesPage() {
  const { data: session } = useSession();
  const token = session?.accessToken;
  const queryClient = useQueryClient();
  const [enrollingCourseId, setEnrollingCourseId] = useState<string | null>(null);

  // Fetch all published courses
  const { data: coursesResponse, isLoading: coursesLoading } = useQuery({
    queryKey: ["courses"],
    queryFn: () => api.get<Course[]>("/courses", token),
    enabled: !!token,
  });

  // Fetch user's enrollments
  const { data: enrollmentsResponse } = useQuery({
    queryKey: ["enrollments", "me"],
    queryFn: () => api.get<Enrollment[]>("/courses/enrollments/me", token),
    enabled: !!token,
  });

  // Enroll mutation
  const enrollMutation = useMutation({
    mutationFn: async (courseId: string) => {
      return api.post(`/courses/${courseId}/enroll`, {}, token);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["enrollments"] });
    },
    onSettled: () => {
      setEnrollingCourseId(null);
    },
  });

  const courses = coursesResponse?.data || [];
  const enrollments = enrollmentsResponse?.data || [];
  const enrolledCourseIds = new Set(enrollments.map((e) => e.course_id));

  const handleEnroll = (courseId: string) => {
    setEnrollingCourseId(courseId);
    enrollMutation.mutate(courseId);
  };

  if (coursesLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold">Courses</h1>
        <p className="mt-2 text-muted-foreground">
          Browse and enroll in courses to start learning
        </p>
      </div>

      {enrollments.length > 0 && (
        <div>
          <h2 className="mb-4 text-xl font-semibold">My Courses</h2>
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {enrollments.map((enrollment) => (
              <Link
                key={enrollment.id}
                href={`/dashboard/courses/${enrollment.course.id}`}
              >
                <Card className="h-full cursor-pointer transition-colors hover:bg-secondary/80">
                  <CardHeader>
                    <div
                      className={`mb-2 inline-block rounded px-2 py-1 text-xs font-medium capitalize ${
                        levelColors[enrollment.course.level] || levelColors.beginner
                      }`}
                    >
                      {enrollment.course.level}
                    </div>
                    <CardTitle className="text-lg">{enrollment.course.title}</CardTitle>
                    <CardDescription className="line-clamp-2">
                      {enrollment.course.description || "No description"}
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="flex items-center gap-4 text-sm text-muted-foreground">
                      <span>{enrollment.course.module_count} modules</span>
                      <span>{enrollment.course.section_count} sections</span>
                    </div>
                    <div className="mt-3">
                      <Button size="sm" className="w-full">
                        Continue Learning
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        </div>
      )}

      <div>
        <h2 className="mb-4 text-xl font-semibold">
          {enrollments.length > 0 ? "Browse More Courses" : "All Courses"}
        </h2>
        {courses.length === 0 ? (
          <Card>
            <CardContent className="py-8 text-center text-muted-foreground">
              No courses available yet. Check back soon!
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {courses
              .filter((course) => !enrolledCourseIds.has(course.id))
              .map((course) => (
                <Card key={course.id} className="h-full">
                  <CardHeader>
                    <div
                      className={`mb-2 inline-block rounded px-2 py-1 text-xs font-medium capitalize ${
                        levelColors[course.level] || levelColors.beginner
                      }`}
                    >
                      {course.level}
                    </div>
                    <CardTitle className="text-lg">{course.title}</CardTitle>
                    <CardDescription className="line-clamp-2">
                      {course.description || "No description"}
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="flex items-center gap-4 text-sm text-muted-foreground">
                      <span>{course.module_count} modules</span>
                      <span>{course.section_count} sections</span>
                    </div>
                    <div className="mt-3">
                      <Button
                        size="sm"
                        className="w-full"
                        onClick={() => handleEnroll(course.id)}
                        isLoading={enrollingCourseId === course.id}
                        disabled={enrollMutation.isPending}
                      >
                        Enroll Now
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
          </div>
        )}
      </div>
    </div>
  );
}
