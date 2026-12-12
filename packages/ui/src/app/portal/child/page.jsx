"use client";

// Slice 8: parent overview for one linked child (spec §6) — progress, lessons, markings.
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { apiFetch, getToken } from "@/lib/auth";
import { fmtDateTime } from "@/lib/format";

export default function ChildOverviewPage() {
  const router = useRouter();
  const [students, setStudents] = useState([]);
  const [selected, setSelected] = useState("");
  const [progress, setProgress] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [markings, setMarkings] = useState([]);
  const [problem, setProblem] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (!token) return router.replace("/login");
    (async () => {
      try {
        const kids = await apiFetch("/api/auth/my-students", { token });
        setStudents(kids);
        if (kids[0]) setSelected(kids[0].id);
      } catch (e) {
        setProblem(e.message);
      } finally {
        setLoading(false);
      }
    })();
  }, [router]);

  useEffect(() => {
    if (!selected) return;
    const token = getToken();
    (async () => {
      try {
        const [prog, mine, marks] = await Promise.all([
          apiFetch(`/api/progress/${selected}`, { token }),
          apiFetch("/api/bookings/mine", { token }),
          apiFetch("/api/marking/mine", { token }),
        ]);
        setProgress(prog);
        setBookings(mine.filter((b) => b.student_id === selected));
        setMarkings(marks.filter((m) => m.student_id === selected));
      } catch (e) {
        setProblem(e.message);
      }
    })();
  }, [selected]);

  const child = useMemo(() => students.find((s) => s.id === selected), [students, selected]);
  const pct = (x) => `${Math.round((x || 0) * 100)}%`;

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-5 py-24 text-center text-muted-foreground">
        <Loader2 className="mx-auto h-6 w-6 animate-spin" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub · Parent</p>
      <h1 className="mt-3 text-4xl">Your child&apos;s learning</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>
      {problem && <p className="mt-4 text-sm text-destructive">{problem}</p>}

      {students.length === 0 ? (
        <p className="mt-8 text-muted-foreground">
          No linked student accounts yet. Link your child from the portal page first, then their progress, lessons and markings appear here.
        </p>
      ) : (
        <>
          <div className="mt-6 flex items-center gap-3">
            <label className="text-sm text-muted-foreground" htmlFor="ch-select">Child</label>
            <select
              id="ch-select"
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
              className="h-11 rounded-lg border border-input bg-background px-3 text-sm"
            >
              {students.map((s) => (
                <option key={s.id} value={s.id}>{s.display_name} — {s.email}</option>
              ))}
            </select>
          </div>

          {progress && (
            <section className="mt-10">
              <h2 className="text-2xl">Practice progress{child ? ` — ${child.display_name}` : ""}</h2>
              <div className="mt-4 grid gap-4 sm:grid-cols-3">
                {[["Answered", progress.total_attempts], ["Correct", progress.correct], ["Accuracy", pct(progress.accuracy)]].map(([label, value]) => (
                  <div key={label} className="rounded-[18px] border border-border bg-card p-6 text-center">
                    <p className="font-heading text-3xl">{value}</p>
                    <p className="mt-1 text-sm text-muted-foreground">{label}</p>
                  </div>
                ))}
              </div>
              {progress.weak_topics.length > 0 && (
                <p className="mt-4 text-[15px] text-muted-foreground">
                  Worth another look: {progress.weak_topics.map((w) => `${w.topic || w.subject} (${w.subject}, ${pct(w.accuracy)})`).join(", ")}.
                </p>
              )}
            </section>
          )}

          <section className="mt-10">
            <h2 className="text-2xl">Lessons</h2>
            {bookings.length ? (
              <ul className="mt-4 space-y-2">
                {bookings.map((b) => (
                  <li key={b.id} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                    <strong>{b.subject}</strong> · {fmtDateTime(b.starts_at)} · {b.duration_minutes} min ·{" "}
                    <span className="text-muted-foreground">{b.status}{b.attendance ? ` · ${b.attendance}` : ""}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-3 text-muted-foreground">No lessons booked yet.</p>
            )}
          </section>

          <section className="mt-10">
            <h2 className="text-2xl">AI-marked answers</h2>
            {markings.length ? (
              <ul className="mt-4 space-y-2">
                {markings.map((m) => (
                  <li key={m.id} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                    <strong>{m.subject}</strong> · {m.score}/{m.max_marks} · {fmtDateTime(m.created_at)}
                    <span className="block truncate text-muted-foreground">{m.question}</span>
                    {m.tutor_note && <span className="block text-muted-foreground">Tutor: {m.tutor_note}</span>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-3 text-muted-foreground">No marked answers yet.</p>
            )}
          </section>
        </>
      )}
    </div>
  );
}
