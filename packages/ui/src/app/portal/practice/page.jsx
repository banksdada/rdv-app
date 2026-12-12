"use client";

// Slice 4: practice questions with instant feedback (spec §3.3).
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CheckCircle2, Loader2, XCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiFetch, getToken } from "@/lib/auth";
import { cn } from "@/lib/utils";

const LEVELS = ["", "KS2", "KS3", "GCSE", "A-Level", "BTEC", "11+"];

export default function PracticePage() {
  const router = useRouter();
  const [level, setLevel] = useState("");
  const [questions, setQuestions] = useState([]);
  const [index, setIndex] = useState(0);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [score, setScore] = useState({ done: 0, correct: 0 });
  const [problem, setProblem] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async (lvl) => {
    const token = getToken();
    if (!token) return router.replace("/login");
    setLoading(true);
    try {
      const qs = await apiFetch(`/api/questions${lvl ? `?level=${encodeURIComponent(lvl)}` : ""}`, { token });
      setQuestions(qs);
      setIndex(0);
      setResult(null);
      setAnswer("");
    } catch (err) {
      setProblem(err.message);
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    load("");
  }, [load]);

  const current = questions[index];

  async function submit() {
    if (!current || !answer.trim()) return;
    try {
      const data = await apiFetch(`/api/questions/${current.id}/attempts`, {
        method: "POST",
        token: getToken(),
        body: { answer },
      });
      setResult(data);
      setScore((s) => ({ done: s.done + 1, correct: s.correct + (data.correct ? 1 : 0) }));
    } catch (err) {
      setProblem(err.message);
    }
  }

  function next() {
    setIndex((i) => i + 1);
    setResult(null);
    setAnswer("");
  }

  return (
    <div className="mx-auto max-w-3xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">Practice questions</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        Instant feedback on every answer. Score so far: {score.correct}/{score.done}.{" "}
        <Link href="/portal/progress" className="text-primary underline-offset-4 hover:underline">See my progress</Link>
        {" · "}
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>

      <div className="mt-6 flex items-center gap-3">
        <label className="text-sm text-muted-foreground" htmlFor="pr-level">Level</label>
        <select
          id="pr-level"
          value={level}
          onChange={(e) => {
            setLevel(e.target.value);
            load(e.target.value);
          }}
          className="h-11 rounded-lg border border-input bg-background px-3 text-sm"
        >
          <option value="">All levels</option>
          {LEVELS.filter(Boolean).map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
      </div>

      {loading ? (
        <p className="mt-12 text-center text-muted-foreground"><Loader2 className="mx-auto h-6 w-6 animate-spin" /></p>
      ) : problem ? (
        <p className="mt-8 text-destructive">{problem}</p>
      ) : !current ? (
        <p className="mt-12 text-[15px] text-muted-foreground">
          {questions.length === 0 && index === 0
            ? "No questions here yet — your tutor is building the bank."
            : "That's everything for now — well done. Try another level, or check your progress."}
        </p>
      ) : (
        <div className="mt-8 rounded-[22px] border border-border bg-card p-7">
          <p className="eyebrow">
            {current.subject} · {current.level} · {current.topic}
            {current.board ? ` · ${current.board}` : ""}
            {current.tier ? ` · ${current.tier}` : ""}
          </p>
          <p className="mt-3 whitespace-pre-wrap text-lg leading-relaxed">{current.prompt}</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Question {index + 1} of {questions.length} · {current.marks} mark{current.marks === 1 ? "" : "s"}
          </p>

          {current.type === "mcq" ? (
            <div className="mt-6 space-y-2">
              {current.options.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  disabled={!!result}
                  onClick={() => setAnswer(opt)}
                  className={cn(
                    "block w-full rounded-xl border px-4 py-3 text-left text-[15px] transition-colors",
                    answer === opt ? "border-primary bg-primary/5" : "border-border hover:border-primary/50",
                    result && opt === result.correct_answer && "border-green-600 bg-green-50"
                  )}
                >
                  {opt}
                </button>
              ))}
            </div>
          ) : (
            <div className="mt-6">
              <Input value={answer} onChange={(e) => setAnswer(e.target.value)} disabled={!!result} placeholder="Your answer" className="h-12" />
            </div>
          )}

          {result ? (
            <div className="mt-6">
              <p className={cn("flex items-center gap-2 font-medium", result.correct ? "text-green-700" : "text-destructive")}>
                {result.correct ? <CheckCircle2 className="h-5 w-5" /> : <XCircle className="h-5 w-5" />}
                {result.correct ? "Correct — well done!" : `Not quite — the answer is: ${result.correct_answer}`}
              </p>
              {result.explanation && <p className="mt-3 whitespace-pre-wrap text-[15px] text-muted-foreground">{result.explanation}</p>}
              <Button onClick={next} className="mt-5 h-11 rounded-full px-6">Next question</Button>
            </div>
          ) : (
            <Button onClick={submit} disabled={!answer.trim()} className="mt-6 h-11 rounded-full px-6">
              Check answer
            </Button>
          )}
        </div>
      )}
    </div>
  );
}
