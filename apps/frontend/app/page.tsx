import Link from "next/link";
import { Button } from "@/components/ui";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col">
      {/* Header */}
      <header className="border-b border-border bg-white/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="container flex h-16 items-center justify-between">
          <Link href="/" className="text-xl font-bold text-foreground">
            AI Trainer
          </Link>
          <div className="flex items-center gap-4">
            <Link href="/login">
              <Button variant="ghost">Sign in</Button>
            </Link>
            <Link href="/register">
              <Button>Get Started</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="flex flex-1 items-center justify-center px-4 bg-hero-gradient">
        <div className="max-w-3xl text-center">
          <h1 className="text-5xl font-bold tracking-tight text-foreground sm:text-6xl">
            Learn Programming with{" "}
            <span className="bg-accent-gradient bg-clip-text text-transparent">AI-Powered</span> Guidance
          </h1>
          <p className="mt-6 text-lg text-muted-foreground">
            Master programming through interactive lessons, hands-on projects, and a
            personal AI tutor that guides your learning journey without giving away
            the answers.
          </p>
          <div className="mt-10 flex items-center justify-center gap-4">
            <Link href="/register">
              <Button size="lg">Start Learning Free</Button>
            </Link>
            <Link href="/login">
              <Button variant="outline" size="lg">
                Sign In
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="border-t border-border bg-white py-24">
        <div className="container">
          <h2 className="mb-12 text-center text-3xl font-bold text-foreground">
            How It Works
          </h2>
          <div className="grid gap-8 md:grid-cols-3">
            <div className="text-center p-6 rounded-lg bg-secondary/50 transition-all duration-200 hover:shadow-md hover:-translate-y-1">
              <div className="mb-4 inline-flex h-16 w-16 items-center justify-center rounded-full bg-primary-light text-3xl">
                📚
              </div>
              <h3 className="mb-2 text-xl font-semibold text-foreground">
                Structured Learning
              </h3>
              <p className="text-muted-foreground">
                Progress through carefully designed modules with interactive
                lessons and real-world examples.
              </p>
            </div>
            <div className="text-center p-6 rounded-lg bg-secondary/50 transition-all duration-200 hover:shadow-md hover:-translate-y-1">
              <div className="mb-4 inline-flex h-16 w-16 items-center justify-center rounded-full bg-primary-light text-3xl">
                💻
              </div>
              <h3 className="mb-2 text-xl font-semibold text-foreground">
                Hands-On Projects
              </h3>
              <p className="text-muted-foreground">
                Apply what you learn with coding projects that test your skills
                against real test cases.
              </p>
            </div>
            <div className="text-center p-6 rounded-lg bg-secondary/50 transition-all duration-200 hover:shadow-md hover:-translate-y-1">
              <div className="mb-4 inline-flex h-16 w-16 items-center justify-center rounded-full bg-primary-light text-3xl">
                🤖
              </div>
              <h3 className="mb-2 text-xl font-semibold text-foreground">AI Tutor</h3>
              <p className="text-muted-foreground">
                Get personalized help from an AI that guides your thinking
                without spoiling the learning experience.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border bg-white py-8">
        <div className="container text-center text-sm text-muted-foreground">
          <p>&copy; {new Date().getFullYear()} AI Trainer. All rights reserved.</p>
        </div>
      </footer>
    </main>
  );
}
