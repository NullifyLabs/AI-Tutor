"use client";

import { use, useState } from "react";
import Link from "next/link";
import { useSession } from "next-auth/react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Button, Card, CardHeader, CardTitle, CardContent } from "@/components/ui";
import { CodeEditor } from "@/components/code";

interface TestCase {
  id: string;
  name: string;
  is_hidden: boolean;
  order_index: number;
}

interface Project {
  id: string;
  module_id: string;
  title: string;
  description: string | null;
  starter_code: string | null;
  language: string;
  test_case_count: number;
  test_cases: TestCase[];
}

interface Module {
  id: string;
  title: string;
  course_id: string;
}

interface TestResultItem {
  test_case_id: string;
  test_case_name: string;
  passed: boolean;
  is_hidden: boolean;
  output: string | null;
  expected_output: string | null;
  error: string | null;
  time_seconds: number | null;
  memory_kb: number | null;
}

interface SubmissionResult {
  id: string;
  project_id: string;
  status: string;
  passed: boolean;
  submitted_at: string;
  completed_at: string | null;
  test_results: {
    total_tests: number;
    passed_tests: number;
    failed_tests: number;
    results: TestResultItem[];
  } | null;
}

interface SubmissionHistoryItem {
  id: string;
  status: string;
  passed: boolean;
  submitted_at: string;
  passed_tests: number;
  total_tests: number;
}

export default function ProjectPage({
  params,
}: {
  params: Promise<{ courseId: string; moduleId: string }>;
}) {
  const { courseId, moduleId } = use(params);
  const queryClient = useQueryClient();
  const { data: session } = useSession();
  const token = session?.accessToken;
  const [code, setCode] = useState("");
  const [showHistory, setShowHistory] = useState(false);
  const [result, setResult] = useState<SubmissionResult | null>(null);

  // Fetch module info
  const { data: moduleResponse } = useQuery({
    queryKey: ["modules", moduleId],
    queryFn: () => api.get<Module>(`/courses/modules/${moduleId}`, token),
    enabled: !!moduleId && !!token,
  });

  // Fetch project status for this module
  const { data: statusResponse } = useQuery({
    queryKey: ["projects", "module", moduleId, "status"],
    queryFn: () => api.get<{ has_project: boolean; project_id: string | null }>(`/projects/module/${moduleId}/status`, token),
    enabled: !!moduleId && !!token,
  });

  // Fetch project details
  const { data: projectResponse, isLoading: projectLoading } = useQuery({
    queryKey: ["projects", statusResponse?.data?.project_id],
    queryFn: () => api.get<Project>(`/projects/${statusResponse?.data?.project_id}`, token),
    enabled: !!statusResponse?.data?.project_id && !!token,
  });

  // Fetch submission history
  const { data: historyResponse } = useQuery({
    queryKey: ["projects", statusResponse?.data?.project_id, "submissions"],
    queryFn: () => api.get<SubmissionHistoryItem[]>(`/projects/${statusResponse?.data?.project_id}/submissions`, token),
    enabled: !!statusResponse?.data?.project_id && showHistory && !!token,
  });

  // Submit mutation
  const submitMutation = useMutation({
    mutationFn: async () => {
      return api.post<SubmissionResult>(`/projects/${project?.id}/submit`, { code }, token);
    },
    onSuccess: (response) => {
      if (response.data) {
        setResult(response.data);
        queryClient.invalidateQueries({ queryKey: ["projects", "module", moduleId, "status"] });
        queryClient.invalidateQueries({ queryKey: ["projects", project?.id, "submissions"] });
      }
    },
  });

  const moduleData = moduleResponse?.data;
  const project = projectResponse?.data;
  const history = historyResponse?.data || [];

  // Initialize code with starter code
  useState(() => {
    if (project?.starter_code && !code) {
      setCode(project.starter_code);
    }
  });

  // Set starter code when project loads
  if (project?.starter_code && !code) {
    setCode(project.starter_code);
  }

  if (projectLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  if (!statusResponse?.data?.has_project || !project) {
    return (
      <div className="mx-auto max-w-2xl text-center">
        <h1 className="text-2xl font-bold text-foreground">No Project Available</h1>
        <p className="mt-2 text-muted-foreground">
          This module does not have a project assignment.
        </p>
        <Link href={`/dashboard/courses/${courseId}`}>
          <Button className="mt-4">Back to Course</Button>
        </Link>
      </div>
    );
  }

  const testResults = result?.test_results;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <nav className="mb-2 flex items-center gap-2 text-sm text-muted-foreground">
          <Link href={`/dashboard/courses/${courseId}`} className="hover:text-foreground transition-colors">
            Course
          </Link>
          <span>/</span>
          <span>{moduleData?.title || "Module"}</span>
          <span>/</span>
          <span className="text-foreground">Project</span>
        </nav>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-foreground">{project.title}</h1>
            <p className="mt-1 text-muted-foreground">
              {project.test_case_count} test cases &middot; {project.language}
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowHistory(!showHistory)}
            >
              {showHistory ? "Hide" : "Show"} History
            </Button>
          </div>
        </div>
      </div>

      {/* Description */}
      {project.description && (
        <Card className="hover:shadow-sm hover:translate-y-0">
          <CardHeader className="py-3">
            <CardTitle className="text-base">Instructions</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="prose max-w-none text-sm text-foreground">
              <p className="whitespace-pre-wrap">{project.description}</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Main Content */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Code Editor */}
        <div className="space-y-4">
          <Card className="hover:shadow-sm hover:translate-y-0">
            <CardHeader className="flex flex-row items-center justify-between py-3">
              <CardTitle className="text-base">Your Solution</CardTitle>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCode(project.starter_code || "")}
                >
                  Reset
                </Button>
                <Button
                  size="sm"
                  onClick={() => submitMutation.mutate()}
                  isLoading={submitMutation.isPending}
                  disabled={!code.trim()}
                >
                  Submit
                </Button>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              <CodeEditor
                value={code}
                onChange={setCode}
                language={project.language}
                height="450px"
                onSubmit={() => submitMutation.mutate()}
              />
            </CardContent>
          </Card>
        </div>

        {/* Results Panel */}
        <div className="space-y-4">
          {/* Test Results */}
          <Card className="hover:shadow-sm hover:translate-y-0">
            <CardHeader className="py-3">
              <CardTitle className="text-base">Test Results</CardTitle>
            </CardHeader>
            <CardContent>
              {submitMutation.isPending ? (
                <div className="flex items-center gap-3 py-4">
                  <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
                  <span className="text-muted-foreground">Running tests...</span>
                </div>
              ) : testResults ? (
                <div className="space-y-4">
                  {/* Summary */}
                  <div className={`rounded-lg p-4 ${result?.passed ? "bg-success-light" : "bg-error-light"}`}>
                    <div className="flex items-center justify-between">
                      <span className={`text-lg font-semibold ${result?.passed ? "text-success" : "text-error"}`}>
                        {result?.passed ? "All Tests Passed!" : "Some Tests Failed"}
                      </span>
                      <span className="text-muted-foreground">
                        {testResults.passed_tests} / {testResults.total_tests} passed
                      </span>
                    </div>
                  </div>

                  {/* Individual Results */}
                  <div className="space-y-2">
                    {testResults.results.map((tr, index) => (
                      <div
                        key={tr.test_case_id}
                        className={`rounded border p-3 ${
                          tr.passed ? "border-success/30 bg-success-light/50" : "border-error/30 bg-error-light/50"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-foreground">
                            {index + 1}. {tr.test_case_name}
                            {tr.is_hidden && (
                              <span className="ml-2 text-xs text-muted-foreground">(hidden)</span>
                            )}
                          </span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                              tr.passed
                                ? "bg-success-light text-success"
                                : "bg-error-light text-error"
                            }`}
                          >
                            {tr.passed ? "Passed" : "Failed"}
                          </span>
                        </div>

                        {/* Show details for non-hidden tests */}
                        {!tr.is_hidden && !tr.passed && (
                          <div className="mt-2 space-y-1 text-sm">
                            {tr.output !== null && (
                              <div>
                                <span className="text-muted-foreground">Your output: </span>
                                <code className="text-error font-mono">{tr.output || "(empty)"}</code>
                              </div>
                            )}
                            {tr.expected_output !== null && (
                              <div>
                                <span className="text-muted-foreground">Expected: </span>
                                <code className="text-success font-mono">{tr.expected_output}</code>
                              </div>
                            )}
                            {tr.error && (
                              <div className="mt-1 rounded bg-error-light p-2 text-error text-xs font-mono">
                                {tr.error}
                              </div>
                            )}
                          </div>
                        )}

                        {/* Show time/memory for passed tests */}
                        {tr.passed && tr.time_seconds !== null && (
                          <div className="mt-1 text-xs text-muted-foreground">
                            {(tr.time_seconds * 1000).toFixed(0)}ms
                            {tr.memory_kb && ` · ${(tr.memory_kb / 1024).toFixed(1)}MB`}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="py-4 text-center text-muted-foreground">
                  <p>Submit your code to see test results.</p>
                  <p className="mt-1 text-sm">
                    Tip: Use <kbd className="rounded bg-secondary border border-border px-1.5 py-0.5 text-xs font-mono">Ctrl+Shift+Enter</kbd> to submit.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Test Cases List */}
          <Card className="hover:shadow-sm hover:translate-y-0">
            <CardHeader className="py-3">
              <CardTitle className="text-base">Test Cases</CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="space-y-2">
                {project.test_cases.map((tc, index) => (
                  <li
                    key={tc.id}
                    className="flex items-center justify-between rounded bg-secondary px-3 py-2 text-sm"
                  >
                    <span className="text-foreground">
                      {index + 1}. {tc.name}
                    </span>
                    {tc.is_hidden && (
                      <span className="text-xs text-muted-foreground">Hidden</span>
                    )}
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          {/* Submission History */}
          {showHistory && (
            <Card className="hover:shadow-sm hover:translate-y-0">
              <CardHeader className="py-3">
                <CardTitle className="text-base">Submission History</CardTitle>
              </CardHeader>
              <CardContent>
                {history.length === 0 ? (
                  <p className="text-center text-sm text-muted-foreground">
                    No submissions yet.
                  </p>
                ) : (
                  <ul className="space-y-2">
                    {history.map((sub) => (
                      <li
                        key={sub.id}
                        className={`flex items-center justify-between rounded border px-3 py-2 text-sm ${
                          sub.passed
                            ? "border-success/30 bg-success-light/50"
                            : "border-border bg-white"
                        }`}
                      >
                        <div>
                          <span className={sub.passed ? "text-success" : "text-foreground"}>
                            {sub.passed_tests}/{sub.total_tests} tests passed
                          </span>
                          <span className="ml-2 text-xs text-muted-foreground">
                            {new Date(sub.submitted_at).toLocaleString()}
                          </span>
                        </div>
                        <span
                          className={`rounded-full px-2 py-0.5 text-xs ${
                            sub.passed
                              ? "bg-success-light text-success"
                              : "bg-secondary text-muted-foreground"
                          }`}
                        >
                          {sub.passed ? "Passed" : sub.status}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
