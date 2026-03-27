"use client";

import { use } from "react";
import Link from "next/link";
import { useSession } from "next-auth/react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Button, Card, CardContent } from "@/components/ui";

interface Section {
  id: string;
  title: string;
  content: string | null;
  order_index: number;
  module_id: string;
  has_quiz: boolean;
  quiz_id: string | null;
}

interface Module {
  id: string;
  title: string;
  course_id: string;
  order_index: number;
  sections: Section[];
}

interface Course {
  id: string;
  title: string;
  modules: { id: string; title: string; order_index: number }[];
}

export default function SectionPage({
  params,
}: {
  params: Promise<{ courseId: string; sectionId: string }>;
}) {
  const { courseId, sectionId } = use(params);
  const { data: session } = useSession();
  const token = session?.accessToken;

  // Fetch section details
  const { data: sectionResponse, isLoading: sectionLoading } = useQuery({
    queryKey: ["sections", sectionId],
    queryFn: () => api.get<Section>(`/courses/sections/${sectionId}`, token),
    enabled: !!sectionId && !!token,
  });

  // Fetch course for navigation
  const { data: courseResponse } = useQuery({
    queryKey: ["courses", courseId],
    queryFn: () => api.get<Course>(`/courses/${courseId}`, token),
    enabled: !!courseId && !!token,
  });

  // Fetch module for section list
  const { data: moduleResponse } = useQuery({
    queryKey: ["modules", sectionResponse?.data?.module_id],
    queryFn: () =>
      api.get<Module>(`/courses/modules/${sectionResponse?.data?.module_id}`, token),
    enabled: !!sectionResponse?.data?.module_id && !!token,
  });

  const section = sectionResponse?.data;
  const course = courseResponse?.data;
  const moduleData = moduleResponse?.data;

  // Find previous and next sections
  const allSections = moduleData?.sections?.sort((a, b) => a.order_index - b.order_index) || [];
  const currentIndex = allSections.findIndex((s) => s.id === sectionId);
  const prevSection = currentIndex > 0 ? allSections[currentIndex - 1] : null;
  const nextSection =
    currentIndex < allSections.length - 1 ? allSections[currentIndex + 1] : null;

  if (sectionLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  if (!section) {
    return (
      <div className="text-center">
        <h1 className="text-2xl font-bold">Section not found</h1>
        <Link href={`/dashboard/courses/${courseId}`}>
          <Button className="mt-4">Back to Course</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      {/* Breadcrumb */}
      <nav className="flex items-center gap-2 text-sm text-muted-foreground">
        <Link href="/dashboard/courses" className="hover:text-foreground">
          Courses
        </Link>
        <span>/</span>
        <Link
          href={`/dashboard/courses/${courseId}`}
          className="hover:text-foreground"
        >
          {course?.title || "Course"}
        </Link>
        <span>/</span>
        <span className="text-foreground">{section.title}</span>
      </nav>

      {/* Section Header */}
      <div>
        <p className="text-sm text-muted-foreground">
          {moduleData?.title || "Module"}
        </p>
        <h1 className="text-3xl font-bold">{section.title}</h1>
      </div>

      {/* Section Content */}
      <Card>
        <CardContent className="prose prose-invert max-w-none p-6">
          {section.content ? (
            <div
              dangerouslySetInnerHTML={{ __html: section.content }}
              className="whitespace-pre-wrap"
            />
          ) : (
            <p className="text-muted-foreground">
              Content for this section is coming soon.
            </p>
          )}
        </CardContent>
      </Card>

      {/* Quiz Section */}
      {section.has_quiz && section.quiz_id && (
        <Card className="border-primary/50 bg-primary/5">
          <CardContent className="flex items-center justify-between py-4">
            <div>
              <h3 className="font-semibold">Section Quiz</h3>
              <p className="text-sm text-muted-foreground">
                Complete the quiz to unlock the next section
              </p>
            </div>
            <Link href={`/dashboard/courses/${courseId}/sections/${sectionId}/quiz`}>
              <Button>Take Quiz</Button>
            </Link>
          </CardContent>
        </Card>
      )}

      {/* Navigation */}
      <div className="flex items-center justify-between border-t border-border pt-6">
        {prevSection ? (
          <Link href={`/dashboard/courses/${courseId}/sections/${prevSection.id}`}>
            <Button variant="outline">
              <ChevronLeftIcon className="mr-2 h-4 w-4" />
              {prevSection.title}
            </Button>
          </Link>
        ) : (
          <div />
        )}
        {nextSection ? (
          <Link href={`/dashboard/courses/${courseId}/sections/${nextSection.id}`}>
            <Button>
              {nextSection.title}
              <ChevronRightIcon className="ml-2 h-4 w-4" />
            </Button>
          </Link>
        ) : (
          <Link href={`/dashboard/courses/${courseId}`}>
            <Button>Complete Module</Button>
          </Link>
        )}
      </div>
    </div>
  );
}

function ChevronLeftIcon({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={2}
    >
      <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
    </svg>
  );
}

function ChevronRightIcon({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={2}
    >
      <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
    </svg>
  );
}
