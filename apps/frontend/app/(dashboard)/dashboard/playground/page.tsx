"use client";

import { useState } from "react";
import { useSession } from "next-auth/react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Button, Card, CardHeader, CardTitle, CardContent } from "@/components/ui";
import { CodeEditor, OutputPanel } from "@/components/code";

interface Language {
  id: number;
  name: string;
  version: string | null;
  is_compiled: boolean;
}

interface ExecutionResult {
  token: string;
  status: string;
  status_id: number;
  stdout: string | null;
  stderr: string | null;
  compile_output: string | null;
  message: string | null;
  time: number | null;
  memory: number | null;
  exit_code: number | null;
}

// Default code templates
const CODE_TEMPLATES: Record<string, string> = {
  python: `# Python 3
# Press Ctrl+Enter to run

def greet(name):
    return f"Hello, {name}!"

print(greet("World"))
`,
  javascript: `// JavaScript (Node.js)
// Press Ctrl+Enter to run

function greet(name) {
    return \`Hello, \${name}!\`;
}

console.log(greet("World"));
`,
  typescript: `// TypeScript
// Press Ctrl+Enter to run

function greet(name: string): string {
    return \`Hello, \${name}!\`;
}

console.log(greet("World"));
`,
  java: `// Java
// Press Ctrl+Enter to run

public class Main {
    public static void main(String[] args) {
        System.out.println(greet("World"));
    }

    public static String greet(String name) {
        return "Hello, " + name + "!";
    }
}
`,
  cpp: `// C++
// Press Ctrl+Enter to run

#include <iostream>
#include <string>

std::string greet(const std::string& name) {
    return "Hello, " + name + "!";
}

int main() {
    std::cout << greet("World") << std::endl;
    return 0;
}
`,
  c: `// C
// Press Ctrl+Enter to run

#include <stdio.h>

int main() {
    printf("Hello, World!\\n");
    return 0;
}
`,
  go: `// Go
// Press Ctrl+Enter to run

package main

import "fmt"

func greet(name string) string {
    return "Hello, " + name + "!"
}

func main() {
    fmt.Println(greet("World"))
}
`,
  rust: `// Rust
// Press Ctrl+Enter to run

fn greet(name: &str) -> String {
    format!("Hello, {}!", name)
}

fn main() {
    println!("{}", greet("World"));
}
`,
};

export default function PlaygroundPage() {
  const { data: session } = useSession();
  const token = session?.accessToken;
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState(CODE_TEMPLATES.python);
  const [stdin, setStdin] = useState("");
  const [showStdin, setShowStdin] = useState(false);
  const [result, setResult] = useState<ExecutionResult | null>(null);

  // Fetch supported languages
  const { data: languagesResponse } = useQuery({
    queryKey: ["execute", "languages"],
    queryFn: () => api.get<Language[]>("/execute/languages", token),
    enabled: !!token,
  });

  // Run code mutation
  const runMutation = useMutation({
    mutationFn: async () => {
      return api.post<ExecutionResult>("/execute/run", {
        code,
        language,
        stdin: stdin || null,
      }, token);
    },
    onSuccess: (response) => {
      if (response.data) {
        setResult(response.data);
      }
    },
  });

  const languages = languagesResponse?.data || [];

  const handleLanguageChange = (newLanguage: string) => {
    setLanguage(newLanguage);
    // Load template if available and code is default/empty
    const currentTemplate = CODE_TEMPLATES[language];
    if (code === currentTemplate || code.trim() === "") {
      setCode(CODE_TEMPLATES[newLanguage] || "");
    }
  };

  const handleRun = () => {
    runMutation.mutate();
  };

  const handleReset = () => {
    setCode(CODE_TEMPLATES[language] || "");
    setResult(null);
    setStdin("");
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Code Playground</h1>
          <p className="mt-1 text-muted-foreground">
            Practice coding in your browser with instant feedback
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <kbd className="rounded bg-secondary px-2 py-1">Ctrl</kbd>
          <span>+</span>
          <kbd className="rounded bg-secondary px-2 py-1">Enter</kbd>
          <span>to run</span>
        </div>
      </div>

      {/* Controls */}
      <Card>
        <CardContent className="flex items-center gap-4 py-3">
          <div className="flex items-center gap-2">
            <label htmlFor="language" className="text-sm font-medium">
              Language:
            </label>
            <select
              id="language"
              value={language}
              onChange={(e) => handleLanguageChange(e.target.value)}
              className="rounded border border-border bg-background px-3 py-1.5 text-sm focus:border-primary focus:outline-none"
            >
              {languages.length > 0 ? (
                languages.map((lang) => (
                  <option key={lang.id} value={lang.name.toLowerCase()}>
                    {lang.name} {lang.version ? `(${lang.version})` : ""}
                  </option>
                ))
              ) : (
                <>
                  <option value="python">Python</option>
                  <option value="javascript">JavaScript</option>
                  <option value="typescript">TypeScript</option>
                  <option value="java">Java</option>
                  <option value="cpp">C++</option>
                  <option value="c">C</option>
                  <option value="go">Go</option>
                  <option value="rust">Rust</option>
                </>
              )}
            </select>
          </div>

          <div className="flex-1" />

          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowStdin(!showStdin)}
          >
            {showStdin ? "Hide" : "Show"} Input
          </Button>

          <Button variant="outline" size="sm" onClick={handleReset}>
            Reset
          </Button>

          <Button
            onClick={handleRun}
            isLoading={runMutation.isPending}
            disabled={!code.trim()}
          >
            Run Code
          </Button>
        </CardContent>
      </Card>

      {/* Editor and Output */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Code Editor */}
        <div className="space-y-4">
          <Card>
            <CardHeader className="py-3">
              <CardTitle className="text-base">Code</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <CodeEditor
                value={code}
                onChange={setCode}
                language={language}
                height="400px"
                onRun={handleRun}
              />
            </CardContent>
          </Card>

          {/* Standard Input */}
          {showStdin && (
            <Card>
              <CardHeader className="py-3">
                <CardTitle className="text-base">Standard Input (stdin)</CardTitle>
              </CardHeader>
              <CardContent className="p-0">
                <textarea
                  value={stdin}
                  onChange={(e) => setStdin(e.target.value)}
                  placeholder="Enter input for your program..."
                  className="h-24 w-full resize-none rounded-b-lg border-0 bg-[#1e1e1e] p-4 font-mono text-sm text-foreground placeholder:text-muted-foreground focus:outline-none"
                />
              </CardContent>
            </Card>
          )}
        </div>

        {/* Output Panel */}
        <div>
          <Card>
            <CardHeader className="py-3">
              <CardTitle className="text-base">Output</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              {result ? (
                <OutputPanel
                  stdout={result.stdout}
                  stderr={result.stderr}
                  compileOutput={result.compile_output}
                  status={result.status}
                  statusId={result.status_id}
                  time={result.time}
                  memory={result.memory}
                  isLoading={runMutation.isPending}
                />
              ) : runMutation.isPending ? (
                <OutputPanel
                  stdout={null}
                  stderr={null}
                  compileOutput={null}
                  status="Processing"
                  statusId={2}
                  time={null}
                  memory={null}
                  isLoading={true}
                />
              ) : (
                <div className="rounded-b-lg bg-[#1e1e1e] p-4 text-muted-foreground">
                  <p>Run your code to see the output here.</p>
                  <p className="mt-2 text-sm">
                    Tip: Use <kbd className="rounded bg-secondary px-1">Ctrl+Enter</kbd> to
                    run quickly.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Execution Info */}
          <div className="mt-4 rounded-lg border border-border bg-card p-4">
            <h3 className="mb-2 font-medium">Execution Limits</h3>
            <ul className="space-y-1 text-sm text-muted-foreground">
              <li>Time limit: 5 seconds</li>
              <li>Memory limit: 256 MB</li>
              <li>Output limit: 10 KB</li>
              <li>Code size limit: 64 KB</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
