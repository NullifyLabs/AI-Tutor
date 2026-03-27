"use client";

import { use, useState } from "react";
import Link from "next/link";
import { useSession } from "next-auth/react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Button, Card, CardHeader, CardTitle, CardContent } from "@/components/ui";

interface QuestionOption {
  id: string;
  text: string;
}

interface Question {
  id: string;
  quiz_id: string;
  question_type: "multiple_choice" | "multi_select" | "code_output";
  question_text: string;
  options: QuestionOption[] | { code: string; language: string };
  points: number;
  order_index: number;
}

interface Quiz {
  id: string;
  section_id: string;
  title: string | null;
  pass_threshold: number;
  question_count: number;
  total_points: number;
  questions: Question[];
}

interface Section {
  id: string;
  title: string;
  module_id: string;
}

interface QuestionResult {
  question_id: string;
  correct: boolean;
  user_answer: string | string[];
  correct_answer: string | string[];
  explanation: string | null;
  points_earned: number;
  points_possible: number;
}

interface QuizResult {
  id: string;
  quiz_id: string;
  score: number;
  passed: boolean;
  results: QuestionResult[];
  total_points_earned: number;
  total_points_possible: number;
  pass_threshold: number;
}

export default function QuizPage({
  params,
}: {
  params: Promise<{ courseId: string; sectionId: string }>;
}) {
  const { courseId, sectionId } = use(params);
  const { data: session } = useSession();
  const token = session?.accessToken;
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string | string[]>>({});
  const [showResults, setShowResults] = useState(false);
  const [quizResult, setQuizResult] = useState<QuizResult | null>(null);

  // Fetch section info
  const { data: sectionResponse } = useQuery({
    queryKey: ["sections", sectionId],
    queryFn: () => api.get<Section>(`/courses/sections/${sectionId}`, token),
    enabled: !!sectionId && !!token,
  });

  // Fetch quiz status
  const { data: statusResponse } = useQuery({
    queryKey: ["quizzes", "section", sectionId, "status"],
    queryFn: () => api.get<{ has_quiz: boolean; quiz_id: string | null }>(`/quizzes/section/${sectionId}/status`, token),
    enabled: !!sectionId && !!token,
  });

  // Fetch quiz with questions
  const { data: quizResponse, isLoading: quizLoading } = useQuery({
    queryKey: ["quizzes", statusResponse?.data?.quiz_id],
    queryFn: () => api.get<Quiz>(`/quizzes/${statusResponse?.data?.quiz_id}`, token),
    enabled: !!statusResponse?.data?.quiz_id && !!token,
  });

  // Submit mutation
  const submitMutation = useMutation({
    mutationFn: async (data: { answers: { question_id: string; answer: string | string[] }[] }) => {
      return api.post<QuizResult>(`/quizzes/${quiz?.id}/submit`, data, token);
    },
    onSuccess: (response) => {
      if (response.data) {
        setQuizResult(response.data);
        setShowResults(true);
      }
    },
  });

  const section = sectionResponse?.data;
  const status = statusResponse?.data;
  const quiz = quizResponse?.data;
  const questions = quiz?.questions || [];

  const handleSelectAnswer = (questionId: string, answer: string, isMultiSelect: boolean) => {
    if (isMultiSelect) {
      const current = (answers[questionId] as string[]) || [];
      const updated = current.includes(answer)
        ? current.filter((a) => a !== answer)
        : [...current, answer];
      setAnswers({ ...answers, [questionId]: updated });
    } else {
      setAnswers({ ...answers, [questionId]: answer });
    }
  };

  const handleSubmit = () => {
    const formattedAnswers = Object.entries(answers).map(([question_id, answer]) => ({
      question_id,
      answer,
    }));
    submitMutation.mutate({ answers: formattedAnswers });
  };

  const currentQ = questions[currentQuestion];
  const isLastQuestion = currentQuestion === questions.length - 1;
  const allAnswered = questions.every((q) => {
    const answer = answers[q.id];
    if (Array.isArray(answer)) return answer.length > 0;
    return !!answer;
  });

  if (quizLoading || !quiz) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  if (!status?.has_quiz) {
    return (
      <div className="mx-auto max-w-2xl text-center">
        <h1 className="text-2xl font-bold text-foreground">No Quiz Available</h1>
        <p className="mt-2 text-muted-foreground">
          This section does not have a quiz.
        </p>
        <Link href={`/dashboard/courses/${courseId}/sections/${sectionId}`}>
          <Button className="mt-4">Back to Section</Button>
        </Link>
      </div>
    );
  }

  // Results view
  if (showResults && quizResult) {
    const passedBorder = quizResult.passed ? "border-success" : "border-error";
    const passedBg = quizResult.passed ? "bg-success-light" : "bg-error-light";
    const scoreColor = quizResult.passed ? "text-success" : "text-error";

    return (
      <div className="mx-auto max-w-3xl space-y-6">
        <Card className={`${passedBorder} ${passedBg} hover:shadow-sm hover:translate-y-0`}>
          <CardHeader className="text-center">
            <CardTitle className="text-2xl">
              {quizResult.passed ? "Congratulations!" : "Keep Trying!"}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-center">
            <div className="mb-4">
              <p className={`text-5xl font-bold ${scoreColor}`}>
                {quizResult.score.toFixed(0)}%
              </p>
              <p className="text-muted-foreground">
                {quizResult.total_points_earned} / {quizResult.total_points_possible} points
              </p>
            </div>
            <p className={`text-lg font-medium ${scoreColor}`}>
              {quizResult.passed
                ? "You passed the quiz!"
                : `You need ${(quizResult.pass_threshold * 100).toFixed(0)}% to pass`}
            </p>
          </CardContent>
        </Card>

        <h2 className="text-xl font-semibold text-foreground">Review Your Answers</h2>

        {quizResult.results.map((result, index) => {
          const question = questions.find((q) => q.id === result.question_id);
          const resultBorder = result.correct ? "border-success/50" : "border-error/50";
          const resultBg = result.correct ? "bg-success-light/50" : "bg-error-light/50";
          const badgeClass = result.correct
            ? "bg-success-light text-success"
            : "bg-error-light text-error";
          const answerClass = result.correct ? "text-success" : "text-error";

          return (
            <Card key={result.question_id} className={`${resultBorder} ${resultBg} hover:shadow-sm hover:translate-y-0`}>
              <CardContent className="pt-4">
                <div className="flex items-start justify-between">
                  <p className="font-medium text-foreground">
                    {index + 1}. {question?.question_text}
                  </p>
                  <span className={`rounded-full px-2 py-1 text-xs font-medium ${badgeClass}`}>
                    {result.correct ? "Correct" : "Incorrect"}
                  </span>
                </div>

                <div className="mt-3 space-y-2 text-sm">
                  <p>
                    <span className="text-muted-foreground">Your answer: </span>
                    <span className={answerClass}>
                      {Array.isArray(result.user_answer)
                        ? result.user_answer.join(", ")
                        : result.user_answer || "(no answer)"}
                    </span>
                  </p>
                  {!result.correct && (
                    <p>
                      <span className="text-muted-foreground">Correct answer: </span>
                      <span className="text-success">
                        {Array.isArray(result.correct_answer)
                          ? result.correct_answer.join(", ")
                          : result.correct_answer}
                      </span>
                    </p>
                  )}
                  {result.explanation && (
                    <p className="mt-2 rounded bg-secondary p-2 text-muted-foreground">
                      {result.explanation}
                    </p>
                  )}
                </div>
              </CardContent>
            </Card>
          );
        })}

        <div className="flex gap-4">
          {!quizResult.passed && (
            <Button
              onClick={() => {
                setShowResults(false);
                setQuizResult(null);
                setAnswers({});
                setCurrentQuestion(0);
              }}
            >
              Try Again
            </Button>
          )}
          <Link href={`/dashboard/courses/${courseId}/sections/${sectionId}`}>
            <Button variant={quizResult.passed ? "primary" : "outline"}>
              {quizResult.passed ? "Continue" : "Back to Section"}
            </Button>
          </Link>
        </div>
      </div>
    );
  }

  // Quiz taking view
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      {/* Header */}
      <div>
        <nav className="mb-2 flex items-center gap-2 text-sm text-muted-foreground">
          <Link href={`/dashboard/courses/${courseId}`} className="hover:text-foreground transition-colors">
            Course
          </Link>
          <span>/</span>
          <Link
            href={`/dashboard/courses/${courseId}/sections/${sectionId}`}
            className="hover:text-foreground transition-colors"
          >
            {section?.title || "Section"}
          </Link>
          <span>/</span>
          <span className="text-foreground">Quiz</span>
        </nav>
        <h1 className="text-2xl font-bold text-foreground">{quiz.title || "Section Quiz"}</h1>
        <p className="text-muted-foreground">
          {quiz.question_count} questions &middot; {quiz.total_points} points &middot;{" "}
          {(quiz.pass_threshold * 100).toFixed(0)}% to pass
        </p>
      </div>

      {/* Progress */}
      <div className="flex items-center gap-2">
        {questions.map((q, index) => {
          const isActive = index === currentQuestion;
          const isAnswered = !!answers[q.id];
          let bgClass = "bg-secondary";
          if (isActive) bgClass = "bg-primary";
          else if (isAnswered) bgClass = "bg-primary/50";

          return (
            <button
              key={q.id}
              onClick={() => setCurrentQuestion(index)}
              className={`h-2 flex-1 rounded-full transition-all duration-200 ${bgClass}`}
            />
          );
        })}
      </div>

      {/* Question */}
      {currentQ && (
        <Card className="hover:shadow-sm hover:translate-y-0">
          <CardHeader>
            <div className="flex items-center justify-between">
              <span className="text-sm text-muted-foreground">
                Question {currentQuestion + 1} of {questions.length}
              </span>
              <span className="text-sm text-muted-foreground">
                {currentQ.points} {currentQ.points === 1 ? "point" : "points"}
              </span>
            </div>
            <CardTitle className="text-lg">{currentQ.question_text}</CardTitle>
          </CardHeader>
          <CardContent>
            {currentQ.question_type === "code_output" && !Array.isArray(currentQ.options) ? (
              <div className="space-y-4">
                <pre className="overflow-x-auto rounded bg-code-bg border border-border p-4 text-sm font-mono">
                  <code>{currentQ.options.code}</code>
                </pre>
                <input
                  type="text"
                  placeholder="Enter the output..."
                  value={(answers[currentQ.id] as string) || ""}
                  onChange={(e) => setAnswers({ ...answers, [currentQ.id]: e.target.value })}
                  className="w-full rounded border border-input bg-white px-4 py-2 text-foreground focus:border-primary focus:outline-none focus:ring-2 focus:ring-ring transition-all"
                />
              </div>
            ) : (
              <div className="space-y-3">
                {Array.isArray(currentQ.options) &&
                  currentQ.options.map((option) => {
                    const isMultiSelect = currentQ.question_type === "multi_select";
                    const isSelected = isMultiSelect
                      ? ((answers[currentQ.id] as string[]) || []).includes(option.id)
                      : answers[currentQ.id] === option.id;

                    const buttonClass = isSelected
                      ? "border-primary bg-primary-light"
                      : "border-border hover:border-primary/50 bg-white";

                    const circleClass = isSelected
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-input bg-white";

                    return (
                      <button
                        key={option.id}
                        onClick={() => handleSelectAnswer(currentQ.id, option.id, isMultiSelect)}
                        className={`w-full rounded-lg border p-4 text-left transition-all duration-200 ${buttonClass}`}
                      >
                        <div className="flex items-center gap-3">
                          <span
                            className={`flex h-6 w-6 items-center justify-center rounded-full border text-sm transition-all ${circleClass}`}
                          >
                            {isMultiSelect ? (
                              isSelected ? <CheckIcon /> : null
                            ) : (
                              option.id.toUpperCase()
                            )}
                          </span>
                          <span className="text-foreground">{option.text}</span>
                        </div>
                      </button>
                    );
                  })}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Navigation */}
      <div className="flex items-center justify-between">
        <Button
          variant="outline"
          onClick={() => setCurrentQuestion((prev) => prev - 1)}
          disabled={currentQuestion === 0}
        >
          Previous
        </Button>

        <span className="text-sm text-muted-foreground">
          {Object.keys(answers).length} of {questions.length} answered
        </span>

        {isLastQuestion ? (
          <Button
            onClick={handleSubmit}
            disabled={!allAnswered || submitMutation.isPending}
            isLoading={submitMutation.isPending}
          >
            Submit Quiz
          </Button>
        ) : (
          <Button onClick={() => setCurrentQuestion((prev) => prev + 1)}>
            Next
          </Button>
        )}
      </div>
    </div>
  );
}

function CheckIcon() {
  return (
    <svg
      className="h-4 w-4"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={3}
    >
      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
    </svg>
  );
}
