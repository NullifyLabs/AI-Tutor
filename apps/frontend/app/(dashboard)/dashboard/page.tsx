"use client";

import { useSession } from "next-auth/react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui";

export default function DashboardPage() {
  const { data: session } = useSession();

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-foreground">
          Welcome back, {session?.user?.name?.split(" ")[0] || "Learner"}!
        </h1>
        <p className="mt-2 text-muted-foreground">
          Continue your programming journey
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Continue Learning</CardTitle>
            <CardDescription>Pick up where you left off</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              No courses in progress. Browse courses to get started.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Your Progress</CardTitle>
            <CardDescription>Track your achievements</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Courses completed</span>
                <span className="font-medium text-foreground">0</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Quizzes passed</span>
                <span className="font-medium text-foreground">0</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Projects submitted</span>
                <span className="font-medium text-foreground">0</span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>AI Tutor</CardTitle>
            <CardDescription>Get help anytime</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Stuck on a concept? Ask the AI tutor for guidance.
            </p>
          </CardContent>
        </Card>
      </div>

      <div>
        <h2 className="mb-4 text-xl font-semibold text-foreground">Recommended Courses</h2>
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          <Card className="cursor-pointer">
            <CardHeader>
              <div className="mb-2 inline-block rounded bg-primary-light px-2 py-1 text-xs font-medium text-primary">
                Beginner
              </div>
              <CardTitle className="text-lg">Python Fundamentals</CardTitle>
              <CardDescription>
                Learn the basics of Python programming
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center gap-4 text-sm text-muted-foreground">
                <span>8 modules</span>
                <span>24 sections</span>
              </div>
            </CardContent>
          </Card>

          <Card className="cursor-pointer">
            <CardHeader>
              <div className="mb-2 inline-block rounded bg-primary-light px-2 py-1 text-xs font-medium text-primary">
                Beginner
              </div>
              <CardTitle className="text-lg">Python Data Structures</CardTitle>
              <CardDescription>
                Lists, dictionaries, sets, and more
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center gap-4 text-sm text-muted-foreground">
                <span>6 modules</span>
                <span>18 sections</span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
