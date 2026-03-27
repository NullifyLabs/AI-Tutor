"use client";

interface OutputPanelProps {
  stdout: string | null;
  stderr: string | null;
  compileOutput: string | null;
  status: string;
  statusId: number;
  time: number | null;
  memory: number | null;
  isLoading?: boolean;
}

// Status classifications
const SUCCESS_STATUSES = [3]; // Accepted
const ERROR_STATUSES = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14];
const PENDING_STATUSES = [1, 2];

export function OutputPanel({
  stdout,
  stderr,
  compileOutput,
  status,
  statusId,
  time,
  memory,
  isLoading = false,
}: OutputPanelProps) {
  const isSuccess = SUCCESS_STATUSES.includes(statusId);
  const isError = ERROR_STATUSES.includes(statusId);
  const isPending = PENDING_STATUSES.includes(statusId);

  const getStatusColor = () => {
    if (isSuccess) return "text-success";
    if (isError) return "text-error";
    if (isPending) return "text-warning";
    return "text-muted-foreground";
  };

  const getStatusBg = () => {
    if (isSuccess) return "bg-success-light";
    if (isError) return "bg-error-light";
    if (isPending) return "bg-warning-light";
    return "bg-secondary";
  };

  if (isLoading) {
    return (
      <div className="rounded-lg border border-border bg-code-bg p-4">
        <div className="flex items-center gap-3">
          <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          <span className="text-muted-foreground">Running code...</span>
        </div>
      </div>
    );
  }

  const hasOutput = stdout || stderr || compileOutput;

  return (
    <div className="rounded-lg border border-border bg-code-bg">
      {/* Status Header */}
      <div className="flex items-center justify-between border-b border-border bg-white px-4 py-2">
        <div className="flex items-center gap-3">
          <span className={`font-medium ${getStatusColor()}`}>{status}</span>
          {(isSuccess || isError) && (
            <span
              className={`rounded px-2 py-0.5 text-xs font-medium ${getStatusBg()} ${getStatusColor()}`}
            >
              {isSuccess ? "Passed" : "Failed"}
            </span>
          )}
        </div>
        <div className="flex items-center gap-4 text-xs text-muted-foreground">
          {time !== null && <span>Time: {(time * 1000).toFixed(0)}ms</span>}
          {memory !== null && <span>Memory: {(memory / 1024).toFixed(2)}MB</span>}
        </div>
      </div>

      {/* Output Content */}
      <div className="max-h-[300px] overflow-auto p-4">
        {!hasOutput ? (
          <p className="text-muted-foreground">No output</p>
        ) : (
          <div className="space-y-4 font-mono text-sm">
            {compileOutput && (
              <div>
                <p className="mb-1 text-xs font-medium text-error">
                  Compilation Error:
                </p>
                <pre className="whitespace-pre-wrap text-error">{compileOutput}</pre>
              </div>
            )}
            {stderr && (
              <div>
                <p className="mb-1 text-xs font-medium text-error">Error:</p>
                <pre className="whitespace-pre-wrap text-error">{stderr}</pre>
              </div>
            )}
            {stdout && (
              <div>
                <p className="mb-1 text-xs font-medium text-muted-foreground">
                  Output:
                </p>
                <pre className="whitespace-pre-wrap text-foreground">{stdout}</pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
