"use client";

import { use } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { api } from "@/lib/api";
import { Button, Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui";

interface Section {
  id: string;
  title: string;
  order_index: number;
}

interface Module {
  id: string;
  title: string;
  description: string | null;
  order_index: number;
  sections?: Section[];
}

interface Course {
  id: string;
  title: string;
  slug: string;
  description: string | null;
  language: string;
  level: string;
  is_published: boolean;
  modules: Module[];
}

interface CourseProgress {
  course_id: string;
  total_sections: number;
  completed_sections: number;
  total_modules: number;
  completed_modules: number;
  progress_percent: number;
}

const levelColors: Record<string, string> = {
  beginner: "bg-primary/10 text-primary",
  intermediate: "bg-yellow-500/10 text-yellow-500",
  advanced: "bg-red-500/10 text-red-500",
};

export default function CourseDetailPage({
  params,
}: {
  params: Promise<{ courseId: string }>;
}) {
  const { courseId } = use(params);
  const router = useRouter();
  const queryClient = useQueryClient();
  const { data: session } = useSession();
  const token = session?.accessToken;

  // Fetch course details
  const { data: courseResponse, isLoading: courseLoading } = useQuery({
    queryKey: ["courses", courseId],
    queryFn: () => api.get<Course>(`/courses/${courseId}`, token),
    enabled: !!courseId && !!token,
  });

  // Fetch course progress
  const { data: progressResponse } = useQuery({
    queryKey: ["courses", courseId, "progress"],
    queryFn: () => api.get<CourseProgress>(`/courses/${courseId}/progress`, token),
    enabled: !!courseId && !!token,
  });

  // Fetch module details with sections
  const { data: modulesWithSections } = useQuery({
    queryKey: ["courses", courseId, "modules-full"],
    queryFn: async () => {
      const course = courseResponse?.data;
      if (!course) return [];

      const modulesData = await Promise.all(
        course.modules.map((m) =>
          api.get<Module & { sections: Section[] }>(`/courses/modules/${m.id}`, token)
        )
      );

      return modulesData
        .filter((r) => r.data)
        .map((r) => r.data!)
        .sort((a, b) => a.order_index - b.order_index);
    },
    enabled: !!courseResponse?.data && !!token,
  });

  // Unenroll mutation
  const unenrollMutation = useMutation({
    mutationFn: async () => {
      return api.delete(`/courses/${courseId}/enroll`, token);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["enrollments"] });
      router.push("/dashboard/courses");
    },
  });

  const course = courseResponse?.data;
  const progress = progressResponse?.data;
  const modules = modulesWithSections || course?.modules || [];

  if (courseLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  if (!course) {
    return (
      <div className="text-center">
        <h1 className="text-2xl font-bold">Course not found</h1>
        <p className="mt-2 text-muted-foreground">
          This course may have been removed or you don&apos;t have access.
        </p>
        <Link href="/dashboard/courses">
          <Button className="mt-4">Back to Courses</Button>
        </Link>
      </div>
    );
  }

  // Find the first section to start with
  const firstSection = modules[0]?.sections?.[0];

  return (
    <div className="space-y-8">
      {/* Course Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="mb-2 flex items-center gap-3">
            <span
              className={`rounded px-2 py-1 text-xs font-medium capitalize ${
                levelColors[course.level] || levelColors.beginner
              }`}
            >
              {course.level}
            </span>
            <span className="text-sm text-muted-foreground">{course.language}</span>
          </div>
          <h1 className="text-3xl font-bold">{course.title}</h1>
          {course.description && (
            <p className="mt-2 max-w-2xl text-muted-foreground">{course.description}</p>
          )}
        </div>
        <div className="flex gap-2">
          {firstSection && (
            <Link href={`/dashboard/courses/${courseId}/sections/${firstSection.id}`}>
              <Button>Start Learning</Button>
            </Link>
          )}
          <Button
            variant="outline"
            onClick={() => unenrollMutation.mutate()}
            isLoading={unenrollMutation.isPending}
          >
            Unenroll
          </Button>
        </div>
      </div>

      {/* Progress Card */}
      {progress && (
        <Card>
          <CardContent className="py-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Your Progress</p>
                <p className="text-2xl font-bold">{progress.progress_percent}%</p>
              </div>
              <div className="flex gap-8 text-sm">
                <div>
                  <p className="text-muted-foreground">Sections</p>
                  <p className="font-medium">
                    {progress.completed_sections} / {progress.total_sections}
                  </p>
                </div>
                <div>
                  <p className="text-muted-foreground">Modules</p>
                  <p className="font-medium">
                    {progress.completed_modules} / {progress.total_modules}
                  </p>
                </div>
              </div>
            </div>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-secondary">
              <div
                className="h-full bg-primary transition-all"
                style={{ width: `${progress.progress_percent}%` }}
              />
            </div>
          </CardContent>
        </Card>
      )}

      {/* Course Content */}
      <div>
        <h2 className="mb-4 text-xl font-semibold">Course Content</h2>
        <div className="space-y-4">
          {modules.length === 0 ? (
            <Card>
              <CardContent className="py-8 text-center text-muted-foreground">
                No modules yet. Content coming soon!
              </CardContent>
            </Card>
          ) : (
            modules.map((module, moduleIndex) => (
              <Card key={module.id}>
                <CardHeader className="pb-3">
                  <CardTitle className="text-lg">
                    Module {moduleIndex + 1}: {module.title}
                  </CardTitle>
                  {module.description && (
                    <CardDescription>{module.description}</CardDescription>
                  )}
                </CardHeader>
                <CardContent>
                  {module.sections && module.sections.length > 0 ? (
                    <ul className="space-y-2">
                      {module.sections
                        .sort((a, b) => a.order_index - b.order_index)
                        .map((section, sectionIndex) => (
                          <li key={section.id}>
                            <Link
                              href={`/dashboard/courses/${courseId}/sections/${section.id}`}
                              className="flex items-center gap-3 rounded-md p-2 transition-colors hover:bg-secondary"
                            >
                              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-secondary text-xs">
                                {sectionIndex + 1}
                              </span>
                              <span>{section.title}</span>
                            </Link>
                          </li>
                        ))}
                      {/* Module Project Link */}
                      <li>
                        <Link
                          href={`/dashboard/courses/${courseId}/modules/${module.id}/project`}
                          className="flex items-center gap-3 rounded-md border border-primary/30 bg-primary/5 p-2 transition-colors hover:bg-primary/10"
                        >
                          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-primary/20 text-xs text-primary">
                            <ProjectIcon />
                          </span>
                          <span className="font-medium text-primary">Module Project</span>
                        </Link>
                      </li>
                    </ul>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      No sections in this module yet.
                    </p>
                  )}
                </CardContent>
              </Card>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

function ProjectIcon() {
  return (
    <svg
      className="h-3 w-3"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={2}
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"
      />
    </svg>
  );
}
