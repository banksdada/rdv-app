"use client";

// Slice 6: revision planner (spec §3.6) — exam date + available time -> dated plan,
// weaker topics get extra slots.
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch, getToken } from "@/lib/auth";
import { fmtDate } from "@/lib/format";

export default function PlannerPage() {
  const router = useRouter();
  const [form, setForm] = useState({ exam_date: "", subjects: "", minutes_per_day: 60, weak_topics: "" });
  const [plan, setPlan] = useState(null);
  const [problem, setProblem] = useState("");
  const [pending, setPending] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  useEffect(() => {
    const token = getToken();
    if (!token) return router.replace("/login");
    apiFetch("/api/planner/me", { token }).then(setPlan).catch(() => {});
  }, [router]);

  async function generate(e) {
    e.preventDefault();
    setProblem("");
    setPending(true);
    try {
      const data = await apiFetch("/api/planner/generate", {
        method: "POST",
        token: getToken(),
        body: {
          exam_date: new Date(form.exam_date).toISOString(),
          subjects: form.subjects.split(",").map((s) => s.trim()).filter(Boolean),
          minutes_per_day: Number(form.minutes_per_day),
          weak_topics: form.weak_topics.split(",").map((s) => s.trim()).filter(Boolean),
        },
      });
      setPlan(data);
    } catch (err) {
      setProblem(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">Revision planner</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        Tell it your exam date and how long you can revise each day — weaker topics get extra sessions.{" "}
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>

      <form onSubmit={generate} className="mt-8 grid gap-4 rounded-[22px] border border-border bg-card p-7 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="pl-date">Exam date</Label>
          <Input id="pl-date" type="date" required value={form.exam_date} onChange={set("exam_date")} className="h-12" />
        </div>
        <div className="space-y-2">
          <Label htmlFor="pl-mins">Minutes per day</Label>
          <Input id="pl-mins" type="number" min={10} max={480} required value={form.minutes_per_day} onChange={set("minutes_per_day")} className="h-12" />
        </div>
        <div className="space-y-2 sm:col-span-2">
          <Label htmlFor="pl-subjects">Subjects (comma-separated)</Label>
          <Input id="pl-subjects" required value={form.subjects} onChange={set("subjects")} className="h-12" placeholder="Maths, Biology, English" />
        </div>
        <div className="space-y-2 sm:col-span-2">
          <Label htmlFor="pl-weak">Your weakest topics (optional, comma-separated)</Label>
          <Input id="pl-weak" value={form.weak_topics} onChange={set("weak_topics")} className="h-12" placeholder="e.g. algebra, homeostasis" />
        </div>
        {problem && <p className="text-sm text-destructive sm:col-span-2">{problem}</p>}
        <Button type="submit" disabled={pending} className="h-12 rounded-full px-6 sm:col-span-2 sm:w-fit">
          {pending && <Loader2 className="h-4 w-4 animate-spin" />} Build my plan
        </Button>
      </form>

      {plan && (
        <section className="mt-10">
          <h2 className="text-2xl">Your plan — exam {fmtDate(plan.exam_date)}</h2>
          <div className="mt-4 max-h-[480px] overflow-y-auto rounded-[18px] border border-border">
            <table className="w-full text-left text-[15px]">
              <thead className="sticky top-0 bg-secondary/80">
                <tr><th className="px-5 py-3 font-medium">Date</th><th className="px-5 py-3 font-medium">Subject</th><th className="px-5 py-3 font-medium">Focus</th><th className="px-5 py-3 font-medium">Time</th></tr>
              </thead>
              <tbody>
                {plan.plan.map((p, i) => (
                  <tr key={i} className="border-t border-border">
                    <td className="px-5 py-2.5">{fmtDate(p.date)}</td>
                    <td className="px-5 py-2.5">{p.subject}</td>
                    <td className="px-5 py-2.5">{p.focus || "—"}</td>
                    <td className="px-5 py-2.5">{p.minutes} min</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-sm text-muted-foreground">
            Tick sessions off as you study them in practice and flashcards — weak topics come round twice as often.
          </p>
        </section>
      )}
    </div>
  );
}
