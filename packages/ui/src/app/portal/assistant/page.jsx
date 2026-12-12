"use client";

// RDV AI Study Assistant (slice 5): hint-first help between lessons.
// Answers are AI-generated; the API enforces per-user limits and labels them.
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2, Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiFetch, getToken } from "@/lib/auth";

const STARTERS = [
  "Explain electrolysis in simple terms",
  "Help me understand simultaneous equations",
  "Why did I lose marks on this Biology answer?",
  "Give me another question on homeostasis",
];

export default function AssistantPage() {
  const router = useRouter();
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Hi! I'm your RDV AI Study Assistant. Ask me about a topic, a question you're stuck on, or a method you'd like explained step by step." },
  ]);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState(false);
  const [problem, setProblem] = useState("");
  const [disclaimer, setDisclaimer] = useState("");

  useEffect(() => {
    if (!getToken()) router.replace("/login");
  }, [router]);

  async function send(text) {
    const content = (text ?? draft).trim();
    if (!content || pending) return;
    const history = [...messages, { role: "user", content }];
    setMessages(history);
    setDraft("");
    setProblem("");
    setPending(true);
    try {
      const data = await apiFetch("/api/ai/chat", {
        method: "POST",
        token: getToken(),
        body: { messages: history.filter((m) => m.role === "user" || m.role === "assistant").slice(-20) },
      });
      setMessages([...history, { role: "assistant", content: data.reply }]);
      setDisclaimer(data.disclaimer || "");
    } catch (err) {
      setProblem(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">AI Study Assistant</h1>
      <p className="mt-3 max-w-2xl text-[15px] text-muted-foreground">
        Stuck between lessons? Ask for an explanation, a worked example, or a hint —
        I&apos;ll guide you rather than just handing over answers.
      </p>
      <Link href="/portal" className="mt-3 inline-block text-sm text-primary underline-offset-4 hover:underline">
        ← Back to portal
      </Link>

      <div className="mt-8 space-y-3">
        {messages.map((m, i) => (
          <div
            key={i}
            className={
              m.role === "user"
                ? "ml-auto max-w-[85%] rounded-[18px] bg-primary px-5 py-3 text-[15px] text-primary-foreground"
                : "max-w-[85%] whitespace-pre-wrap rounded-[18px] border border-border bg-card px-5 py-3 text-[15px]"
            }
          >
            {m.content}
          </div>
        ))}
        {pending && (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" /> Thinking…
          </p>
        )}
      </div>

      {messages.length === 1 && (
        <div className="mt-6 flex flex-wrap gap-2">
          {STARTERS.map((s) => (
            <button
              key={s}
              onClick={() => send(s)}
              className="rounded-full border border-border px-4 py-2 text-sm hover:border-primary/50"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {problem && <p className="mt-4 text-sm text-destructive">{problem}</p>}
      {disclaimer && <p className="mt-4 text-[13px] text-muted-foreground">{disclaimer}</p>}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
        className="mt-6 flex gap-2"
      >
        <Input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Ask about a topic or a question…"
          className="h-12"
          maxLength={4000}
        />
        <Button type="submit" disabled={pending || !draft.trim()} className="h-12 rounded-full px-5">
          <Send className="h-4 w-4" /> Ask
        </Button>
      </form>
    </div>
  );
}
