"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useSession } from "next-auth/react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import {
  Button,
  Input,
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  shared_code?: string | null;
  created_at: string;
}

interface Conversation {
  id: string;
  title: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
  messages?: Message[];
}

interface RateLimitStatus {
  daily_limit: number;
  used_today: number;
  remaining: number;
  resets_at: string;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export default function TutorPage() {
  const queryClient = useQueryClient();
  const { data: session } = useSession();
  const token = session?.accessToken;
  const [message, setMessage] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [showHistory, setShowHistory] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Fetch rate limit status
  const { data: rateLimitResponse } = useQuery({
    queryKey: ["tutor", "rate-limit"],
    queryFn: () => api.get<RateLimitStatus>("/tutor/rate-limit", token),
    refetchInterval: 60000, // Refresh every minute
    enabled: !!token,
  });

  // Fetch conversations list
  const { data: conversationsResponse, isLoading: conversationsLoading } = useQuery({
    queryKey: ["tutor", "conversations"],
    queryFn: () => api.get<Conversation[]>("/tutor/conversations", token),
    enabled: showHistory && !!token,
  });

  // Fetch current conversation messages
  const { data: conversationResponse } = useQuery({
    queryKey: ["tutor", "conversations", conversationId],
    queryFn: () =>
      api.get<Conversation & { messages: Message[] }>(
        `/tutor/conversations/${conversationId}`, token
      ),
    enabled: !!conversationId && !!token,
  });

  // Load messages when conversation changes
  useEffect(() => {
    if (conversationResponse?.data?.messages) {
      setMessages(conversationResponse.data.messages);
    }
  }, [conversationResponse]);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  // Stream chat response
  const sendStreamingMessage = useCallback(
    async (content: string) => {
      if (!content.trim() || isStreaming) return;

      setIsStreaming(true);
      setStreamingContent("");

      // Add user message immediately
      const tempUserMessage: Message = {
        id: `temp-${Date.now()}`,
        role: "user",
        content: content,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, tempUserMessage]);

      try {
        const url = new URL(`${API_BASE}/tutor/chat/stream`);
        if (conversationId) {
          url.searchParams.set("conversation_id", conversationId);
        }

        const headers: Record<string, string> = {
          "Content-Type": "application/json",
        };
        if (token) {
          headers["Authorization"] = `Bearer ${token}`;
        }

        const response = await fetch(url.toString(), {
          method: "POST",
          headers,
          body: JSON.stringify({ message: content }),
        });

        if (!response.ok) {
          const error = await response.json();
          throw new Error(error.detail || "Failed to send message");
        }

        const reader = response.body?.getReader();
        if (!reader) throw new Error("No response body");

        const decoder = new TextDecoder();
        let fullContent = "";
        let newConversationId: string | null = null;

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split("\n");

          for (const line of lines) {
            if (line.startsWith("data: ")) {
              try {
                const data = JSON.parse(line.slice(6));

                if (data.type === "conversation") {
                  newConversationId = data.conversation_id;
                  if (!conversationId) {
                    setConversationId(data.conversation_id);
                  }
                } else if (data.type === "content") {
                  fullContent += data.content;
                  setStreamingContent(fullContent);
                } else if (data.type === "done") {
                  // Add assistant message
                  const assistantMessage: Message = {
                    id: `assistant-${Date.now()}`,
                    role: "assistant",
                    content: fullContent,
                    created_at: new Date().toISOString(),
                  };
                  setMessages((prev) => [...prev, assistantMessage]);
                  setStreamingContent("");

                  // Invalidate queries to refresh data
                  queryClient.invalidateQueries({ queryKey: ["tutor", "rate-limit"] });
                  if (newConversationId) {
                    queryClient.invalidateQueries({
                      queryKey: ["tutor", "conversations", newConversationId],
                    });
                  }
                } else if (data.type === "error") {
                  throw new Error(data.error);
                }
              } catch {
                // Ignore JSON parse errors for incomplete chunks
              }
            }
          }
        }
      } catch (error) {
        console.error("Streaming error:", error);
        // Remove the temp user message on error
        setMessages((prev) => prev.filter((m) => m.id !== tempUserMessage.id));
        alert(error instanceof Error ? error.message : "Failed to send message");
      } finally {
        setIsStreaming(false);
        setStreamingContent("");
      }
    },
    [conversationId, isStreaming, queryClient, token]
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim() || isStreaming) return;

    const content = message;
    setMessage("");
    sendStreamingMessage(content);
  };

  const handleSuggestionClick = (suggestion: string) => {
    setMessage(suggestion);
    inputRef.current?.focus();
  };

  const selectConversation = (conv: Conversation) => {
    setConversationId(conv.id);
    setMessages([]);
    setShowHistory(false);
  };

  const startNewConversation = () => {
    setConversationId(null);
    setMessages([]);
    setShowHistory(false);
  };

  const rateLimit = rateLimitResponse?.data;
  const conversations = conversationsResponse?.data || [];

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col">
      <div className="mb-4 flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-bold text-foreground">AI Tutor</h1>
          <p className="mt-1 text-muted-foreground">
            Get help with programming concepts
          </p>
        </div>
        <div className="flex items-center gap-4">
          {rateLimit && (
            <div className="text-right text-sm">
              <span className="text-muted-foreground">Messages today:</span>{" "}
              <span
                className={
                  rateLimit.remaining === 0
                    ? "text-error font-medium"
                    : "font-medium text-foreground"
                }
              >
                {rateLimit.used_today}/{rateLimit.daily_limit}
              </span>
            </div>
          )}
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => setShowHistory(!showHistory)}>
              History
            </Button>
            {conversationId && (
              <Button variant="outline" size="sm" onClick={startNewConversation}>
                New Chat
              </Button>
            )}
          </div>
        </div>
      </div>

      <div className="flex flex-1 gap-4 overflow-hidden">
        {/* Conversation History Sidebar */}
        {showHistory && (
          <Card className="w-64 flex-shrink-0 overflow-hidden hover:shadow-sm hover:translate-y-0">
            <CardHeader className="py-3">
              <CardTitle className="text-sm">Conversations</CardTitle>
            </CardHeader>
            <CardContent className="max-h-full overflow-y-auto p-2">
              {conversationsLoading ? (
                <div className="flex justify-center py-4">
                  <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
                </div>
              ) : conversations.length === 0 ? (
                <p className="py-4 text-center text-sm text-muted-foreground">
                  No conversations yet
                </p>
              ) : (
                <ul className="space-y-1">
                  {conversations.map((conv) => (
                    <li key={conv.id}>
                      <button
                        onClick={() => selectConversation(conv)}
                        className={`w-full rounded px-3 py-2 text-left text-sm transition-colors hover:bg-secondary ${
                          conversationId === conv.id ? "bg-primary-light text-primary" : ""
                        }`}
                      >
                        <div className="truncate font-medium">
                          {conv.title || "Untitled"}
                        </div>
                        <div className="text-xs text-muted-foreground">
                          {conv.message_count} messages
                        </div>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        )}

        {/* Main Chat Area */}
        <Card className="flex flex-1 flex-col overflow-hidden hover:shadow-sm hover:translate-y-0">
          <CardHeader className="flex-shrink-0 border-b border-border py-3">
            <CardTitle className="text-lg">Chat</CardTitle>
            <CardDescription>
              Ask questions about programming concepts, get help debugging, or
              discuss strategies
            </CardDescription>
          </CardHeader>

          <CardContent className="flex-1 overflow-y-auto p-4 bg-secondary/30">
            {messages.length === 0 && !streamingContent ? (
              <div className="flex h-full items-center justify-center">
                <div className="text-center">
                  <div className="mb-4 inline-flex h-20 w-20 items-center justify-center rounded-full bg-primary-light text-5xl">
                    🤖
                  </div>
                  <p className="text-lg font-medium text-foreground">How can I help you today?</p>
                  <p className="mt-2 text-sm text-muted-foreground">
                    Ask me anything about programming. I&apos;m here to guide
                    your learning.
                  </p>
                  <div className="mt-6 flex flex-wrap justify-center gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleSuggestionClick("Explain variables")}
                    >
                      Explain variables
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleSuggestionClick("How do loops work?")}
                    >
                      How do loops work?
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() =>
                        handleSuggestionClick("Help me debug my code")
                      }
                    >
                      Debug my code
                    </Button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                {messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={`flex ${
                      msg.role === "user" ? "justify-end" : "justify-start"
                    }`}
                  >
                    <div
                      className={`max-w-[80%] rounded-lg px-4 py-2 shadow-sm ${
                        msg.role === "user"
                          ? "bg-primary text-primary-foreground"
                          : "bg-white border border-border text-foreground"
                      }`}
                    >
                      <div className="whitespace-pre-wrap">{msg.content}</div>
                      {msg.shared_code && (
                        <pre className="mt-2 overflow-x-auto rounded bg-code-bg p-2 text-sm border border-border">
                          <code>{msg.shared_code}</code>
                        </pre>
                      )}
                    </div>
                  </div>
                ))}
                {streamingContent && (
                  <div className="flex justify-start">
                    <div className="max-w-[80%] rounded-lg bg-white border border-border px-4 py-2 text-foreground shadow-sm">
                      <div className="whitespace-pre-wrap">{streamingContent}</div>
                      <span className="inline-block h-4 w-1 animate-pulse bg-primary" />
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
            )}
          </CardContent>

          <div className="flex-shrink-0 border-t border-border bg-white p-4">
            <form onSubmit={handleSubmit} className="flex gap-2">
              <Input
                ref={inputRef}
                placeholder={
                  rateLimit?.remaining === 0
                    ? "Daily limit reached"
                    : "Type your message..."
                }
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                className="flex-1"
                disabled={isStreaming || rateLimit?.remaining === 0}
              />
              <Button
                type="submit"
                disabled={!message.trim() || isStreaming || rateLimit?.remaining === 0}
                isLoading={isStreaming}
              >
                Send
              </Button>
            </form>
            <p className="mt-2 text-center text-xs text-muted-foreground">
              The AI tutor will guide your thinking but won&apos;t give direct
              answers.
            </p>
          </div>
        </Card>
      </div>
    </div>
  );
}
