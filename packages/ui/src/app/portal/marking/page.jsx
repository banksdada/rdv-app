"use client";

// Slice 6: AI answer marking (spec §3.4). Upload a photo of a written answer;
// feedback identifies marks gained/lost. Always labelled AI-generated,
// never presented as official exam-board marking; tutors can review.
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { getToken } from "@/lib/auth";
import { fmtDateTime } from "@/lib/format";

export default function MarkingPage() {
  const router = useRouter();
  const [form, setForm] = useState({ subject: "Maths", question: "", max_marks: 6 });
  const [file, setFile] = useState(null);
  const [history, setHistory] = useState([]);
  const [latest, setLatest] = useState(null);
  const [problem, setProblem] = useState("");
  const [pending, setPending] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function loadHistory() {
    const token = getToken();
    if (!token) return router.replace("/login");
    const res = await fetch("/api/marking/mine", { headers: { Authorization: `Bearer ${token}` } });
    if (res.ok) setHistory(await res.json());
  }

  useEffect(() => {
    loadHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function submit(e) {
    e.preventDefault();
    setProblem("");
    if (!file) return setProblem("Choose a photo of your answer first.");
    setPending(true);
    try {
      const body = new FormData();
      body.append("file", file);
      body.append("subject", form.subject);
      body.append("question", form.question);
      body.append("max_marks", String(form.max_marks));
      const res = await fetch("/api/marking", {
        method: "POST",
        headers: { Authorization: `Bearer ${getToken()}` },
        body,
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || `Marking failed (${res.status})`);
      setLatest(data);
      await loadHistory();
    } catch (err) {
      setProblem(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">Mark my answer</h1>
      <p className="mt-3 max-w-2xl text-[15px] text-muted-foreground">
        Photograph a written answer and get examiner-style feedback: what earned marks, what was missed, and what to practise next.{" "}
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>
      <p className="mt-2 rounded-xl bg-secondary px-4 py-3 text-[13px] text-secondary-foreground">
        This is AI-generated feedback, not official exam-board marking. Your tutor can review it too.
      </p>

      <form onSubmit={submit} className="mt-8 space-y-5 rounded-[22px] border border-border bg-card p-7">
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="mk-subject">Subject</Label>
            <Input id="mk-subject" required value={form.subject} onChange={set("subject")} className="h-12" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="mk-marks">Marks available</Label>
            <Input id="mk-marks" type="number" min={1} max={100} required value={form.max_marks} onChange={set("max_marks")} className="h-12" />
          </div>
        </div>
        <div className="space-y-2">
          <Label htmlFor="mk-question">The question</Label>
          <Input id="mk-question" required value={form.question} onChange={set("question")} className="h-12" placeholder="e.g. Describe how electrolysis splits water (6 marks)" />
        </div>
        <div className="space-y-2">
          <Label htmlFor="mk-file">Photo of your answer (JPG/PNG/WebP)</Label>
          <Input id="mk-file" type="file" accept="image/jpeg,image/png,image/webp" required onChange={(e) => setFile(e.target.files?.[0] || null)} className="h-12 py-2" />
        </div>
        {problem && <p className="text-sm text-destructive">{problem}</p>}
        <Button type="submit" disabled={pending} className="h-12 rounded-full px-6">
          {pending && <Loader2 className="h-4 w-4 animate-spin" />} Mark my answer
        </Button>
      </form>

      {latest && (
        <article className="mt-8 rounded-[22px] border border-border bg-card p-7">
          <p className="font-heading text-2xl">
            {latest.score} / {latest.max_marks} marks
            {latest.status === "reviewed" && <span className="ml-3 align-middle text-sm text-muted-foreground">(tutor reviewed)</span>}
          </p>
          {latest.summary && <p className="mt-3 text-[15px]">{latest.summary}</p>}
          {latest.strengths && (
            <>
              <h3 className="mt-5 font-medium text-green-700">What earned marks</h3>
              <p className="mt-1 whitespace-pre-wrap text-[15px] text-muted-foreground">{latest.strengths}</p>
            </>
          )}
          {latest.improvements && (
            <>
              <h3 className="mt-5 font-medium text-primary">To gain the missing marks</h3>
              <p className="mt-1 whitespace-pre-wrap text-[15px] text-muted-foreground">{latest.improvements}</p>
            </>
          )}
          {latest.transcription && (
            <>
              <h3 className="mt-5 font-medium">We read your answer as</h3>
              <p className="mt-1 whitespace-pre-wrap rounded-xl bg-secondary p-4 text-[15px]">{latest.transcription}</p>
            </>
          )}
          {latest.tutor_note && (
            <>
              <h3 className="mt-5 font-medium">From your tutor</h3>
              <p className="mt-1 whitespace-pre-wrap text-[15px] text-muted-foreground">{latest.tutor_note}</p>
            </>
          )}
        </article>
      )}

      {history.length > 0 && (
        <section className="mt-10">
          <h2 className="text-2xl">Previous markings</h2>
          <ul className="mt-4 space-y-2">
            {history.map((m) => (
              <li key={m.id} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                <strong>{m.subject}</strong> · {m.score}/{m.max_marks} · {fmtDateTime(m.created_at)}
                <span className="block truncate text-muted-foreground">{m.question}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
