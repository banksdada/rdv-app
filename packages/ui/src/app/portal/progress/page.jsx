"use client";

// Slice 4: My Progress — attempts, accuracy by subject, weak topics (spec §3.5).
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { apiFetch, getToken } from "@/lib/auth";

export default function ProgressPage() {
  const router = useRouter();
  const [data, setData] = useState(null);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    const token = getToken();
    if (!token) return router.replace("/login");
    apiFetch("/api/progress/me", { token })
      .then(setData)
      .catch((e) => setProblem(e.message));
  }, [router]);

  if (problem) return <p className="mx-auto max-w-3xl px-5 py-20 text-destructive">{problem}</p>;
  if (!data) {
    return (
      <div className="mx-auto max-w-3xl px-5 py-24 text-center text-muted-foreground">
        <Loader2 className="mx-auto h-6 w-6 animate-spin" />
      </div>
    );
  }

  const pct = (x) => `${Math.round((x || 0) * 100)}%`;

  return (
    <div className="mx-auto max-w-4xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">My progress</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        <Link href="/portal/practice" className="text-primary underline-offset-4 hover:underline">Practice more questions</Link>
        {" · "}
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>

      <div className="mt-8 grid gap-4 sm:grid-cols-3">
        {[
          ["Questions answered", data.total_attempts],
          ["Correct", data.correct],
          ["Overall accuracy", pct(data.accuracy)],
        ].map(([label, value]) => (
          <div key={label} className="rounded-[18px] border border-border bg-card p-6 text-center">
            <p className="font-heading text-3xl">{value}</p>
            <p className="mt-1 text-sm text-muted-foreground">{label}</p>
          </div>
        ))}
      </div>

      <section className="mt-10">
        <h2 className="text-2xl">By subject</h2>
        {Object.keys(data.by_subject).length ? (
          <div className="mt-4 overflow-hidden rounded-[18px] border border-border">
            <table className="w-full text-left text-[15px]">
              <thead className="bg-secondary/60">
                <tr><th className="px-5 py-3 font-medium">Subject</th><th className="px-5 py-3 font-medium">Attempted</th><th className="px-5 py-3 font-medium">Accuracy</th></tr>
              </thead>
              <tbody>
                {Object.entries(data.by_subject).map(([subject, v]) => (
                  <tr key={subject} className="border-t border-border">
                    <td className="px-5 py-3">{subject}</td>
                    <td className="px-5 py-3">{v.attempts}</td>
                    <td className="px-5 py-3">{pct(v.accuracy)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="mt-3 text-muted-foreground">No attempts yet — your first practice session will show up here.</p>
        )}
      </section>

      <section className="mt-10">
        <h2 className="text-2xl">Worth another look</h2>
        <p className="mt-2 text-[15px] text-muted-foreground">Topics where you&apos;re scoring lowest — ask your tutor, try the AI assistant, or keep practising.</p>
        {data.weak_topics.length ? (
          <ul className="mt-4 space-y-2">
            {data.weak_topics.map((w) => (
              <li key={`${w.subject}-${w.topic}`} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                <strong>{w.topic || w.subject}</strong> <span className="text-muted-foreground">· {w.subject} · {w.correct}/{w.attempts} correct ({pct(w.accuracy)})</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">Not enough data yet — answer a few more questions per topic and this list will sharpen.</p>
        )}
      </section>
    </div>
  );
}
