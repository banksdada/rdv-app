"use client";

// Slice 8: tutor dashboard (spec §7) — students, lesson requests to confirm,
// AI-marking review queue, question builder. Tutor/admin accounts only.
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch, getToken } from "@/lib/auth";
import { fmtDateTime } from "@/lib/format";

export default function TutorPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [students, setStudents] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [markings, setMarkings] = useState([]);
  const [links, setLinks] = useState({});
  const [attendance, setAttendance] = useState({});
  const [notes, setNotes] = useState({});
  const [q, setQ] = useState({ subject: "Maths", level: "GCSE", topic: "", type: "mcq", prompt: "", options: "", answer: "", explanation: "" });
  const [problem, setProblem] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    const token = getToken();
    if (!token) return router.replace("/login");
    try {
      const me = await apiFetch("/api/auth/me", { token });
      if (!["tutor", "admin"].includes(me.role)) {
        setProblem("This dashboard is for tutor and admin accounts.");
        setReady(true);
        return;
      }
      const [sList, bList, mList] = await Promise.all([
        apiFetch("/api/tutor/students", { token }),
        apiFetch("/api/bookings/mine", { token }),
        apiFetch("/api/marking/mine", { token }),
      ]);
      setStudents(sList);
      setBookings(bList);
      setMarkings(mList.filter((m) => m.status === "ai_done"));
      setReady(true);
    } catch (e) {
      setProblem(e.message);
      setReady(true);
    }
  }, [router]);

  useEffect(() => {
    load();
  }, [load]);

  async function act(fn, okMsg) {
    setProblem("");
    setNotice("");
    try {
      await fn();
      setNotice(okMsg);
      await load();
    } catch (e) {
      setProblem(e.message);
    }
  }

  async function confirmBooking(b) {
    await act(
      () => apiFetch(`/api/bookings/${b.id}`, { method: "PATCH", token: getToken(), body: { status: "confirmed", meeting_link: links[b.id] || "" } }),
      "Lesson confirmed — the family can see the link in their portal."
    );
  }

  async function reviewMark(m) {
    await act(
      () => apiFetch(`/api/marking/${m.id}/review`, { method: "PATCH", token: getToken(), body: { tutor_note: notes[m.id] || "" } }),
      "Review saved."
    );
  }

  async function addQuestion(e) {
    e.preventDefault();
    await act(
      () =>
        apiFetch("/api/questions", {
          method: "POST",
          token: getToken(),
          body: { ...q, options: q.options.split(",").map((s) => s.trim()).filter(Boolean) },
        }),
      "Question added to the bank."
    );
  }

  if (!ready) {
    return (
      <div className="mx-auto max-w-3xl px-5 py-24 text-center text-muted-foreground">
        <Loader2 className="mx-auto h-6 w-6 animate-spin" />
      </div>
    );
  }

  const requested = bookings.filter((b) => b.status === "requested");
  const confirmed = bookings.filter((b) => b.status === "confirmed");

  async function openWhiteboard(b) {
    // Open the tab first so the browser does not block it as a pop-up.
    const tab = window.open("", "_blank");
    setProblem("");
    try {
      const saved = await apiFetch(`/api/bookings/${b.id}/whiteboard`, { method: "POST", token: getToken() });
      setBookings((all) => all.map((x) => (x.id === b.id ? saved : x)));
      if (tab) tab.location.href = saved.whiteboard_link;
    } catch (e) {
      if (tab) tab.close();
      setProblem(e.message);
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub · Tutor</p>
      <h1 className="mt-3 text-4xl">Tutor dashboard</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>
      {problem && <p className="mt-4 text-sm text-destructive">{problem}</p>}
      {notice && <p className="mt-4 text-sm text-green-700">{notice}</p>}

      <section className="mt-10">
        <h2 className="text-2xl">Lesson requests to confirm ({requested.length})</h2>
        {requested.length ? (
          <ul className="mt-4 space-y-3">
            {requested.map((b) => (
              <li key={b.id} className="rounded-[14px] border border-border bg-card px-5 py-4">
                <p className="text-[15px]">
                  <strong>{b.subject}</strong> · {b.type} · {fmtDateTime(b.starts_at)} · {b.duration_minutes} min · for {b.student_name}
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Input
                    placeholder="Google Meet link (https://meet.google.com/…)"
                    value={links[b.id] || ""}
                    onChange={(e) => setLinks((l) => ({ ...l, [b.id]: e.target.value }))}
                    className="h-11 max-w-md"
                  />
                  <Button className="h-11 rounded-full px-5" onClick={() => confirmBooking(b)}>Confirm lesson</Button>
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">Nothing waiting — new requests appear here.</p>
        )}
      </section>

      <section className="mt-12">
        <h2 className="text-2xl">Lessons &amp; attendance</h2>
        {bookings.filter((b) => ["confirmed", "completed"].includes(b.status)).length ? (
          <ul className="mt-4 space-y-3">
            {bookings.filter((b) => ["confirmed", "completed"].includes(b.status)).map((b) => (
              <li key={b.id} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                <p><strong>{b.subject}</strong> · {fmtDateTime(b.starts_at)} · for {b.student_name} <span className="text-muted-foreground">({b.status}{b.attendance ? ` · ${b.attendance}` : ""})</span></p>
                <div className="mt-3 flex gap-2">
                  <select value={attendance[b.id] ?? b.attendance ?? ""} onChange={(e) => setAttendance((a) => ({ ...a, [b.id]: e.target.value }))} className="h-10 rounded-lg border border-input bg-background px-3 text-sm">
                    <option value="">Attendance…</option>
                    <option value="attended">Attended</option>
                    <option value="late">Late</option>
                    <option value="absent">Absent</option>
                  </select>
                  <Button variant="outline" className="h-10 rounded-full px-5" onClick={() => act(() => apiFetch(`/api/bookings/${b.id}`, { method: "PATCH", token: getToken(), body: { attendance: attendance[b.id] || b.attendance, status: "completed" } }), "Attendance saved.")}>
                    Save attendance
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">No confirmed lessons yet.</p>
        )}
      </section>

      <section className="mt-12">
        <h2 className="text-2xl">Confirmed lessons ({confirmed.length})</h2>
        {confirmed.length ? (
          <ul className="mt-4 space-y-3">
            {confirmed.map((b) => (
              <li key={b.id} className="flex flex-wrap items-center justify-between gap-3 rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                <span>
                  <strong>{b.subject}</strong> · {fmtDateTime(b.starts_at)} · {b.duration_minutes} min · {b.student_name}
                </span>
                <span className="flex flex-wrap gap-2">
                  {b.meeting_link && (
                    <a href={b.meeting_link} target="_blank" rel="noreferrer" className="inline-flex h-10 items-center rounded-full bg-primary px-5 text-sm font-medium text-primary-foreground">
                      Join lesson
                    </a>
                  )}
                  <Button variant="outline" className="h-10 rounded-full px-5" onClick={() => openWhiteboard(b)}>
                    {b.whiteboard_link ? "Open whiteboard" : "Start whiteboard"}
                  </Button>
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">Confirmed lessons appear here, with a button to start a shared whiteboard.</p>
        )}
      </section>

      <section className="mt-12">
        <h2 className="text-2xl">AI markings to review ({markings.length})</h2>
        {markings.length ? (
          <ul className="mt-4 space-y-3">
            {markings.map((m) => (
              <li key={m.id} className="rounded-[14px] border border-border bg-card px-5 py-4">
                <p className="text-[15px]">
                  <strong>{m.subject}</strong> · {m.score}/{m.max_marks} · {fmtDateTime(m.created_at)}
                </p>
                <p className="mt-1 text-sm text-muted-foreground">{m.question}</p>
                {m.summary && <p className="mt-1 text-sm">{m.summary}</p>}
                <div className="mt-3 flex flex-wrap gap-2">
                  <Input
                    placeholder="Tutor note (optional)"
                    value={notes[m.id] || ""}
                    onChange={(e) => setNotes((n) => ({ ...n, [m.id]: e.target.value }))}
                    className="h-11 max-w-md"
                  />
                  <Button variant="outline" className="h-11 rounded-full px-5" onClick={() => reviewMark(m)}>Mark reviewed</Button>
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">All caught up — AI-marked answers awaiting review appear here.</p>
        )}
      </section>

      <section className="mt-12">
        <h2 className="text-2xl">Students ({students.length})</h2>
        {students.length ? (
          <div className="mt-4 overflow-hidden rounded-[18px] border border-border">
            <table className="w-full text-left text-[15px]">
              <thead className="bg-secondary/60">
                <tr><th className="px-5 py-3 font-medium">Name</th><th className="px-5 py-3 font-medium">Email</th><th className="px-5 py-3 font-medium">Year</th><th className="px-5 py-3 font-medium">Subjects</th></tr>
              </thead>
              <tbody>
                {students.map((s) => (
                  <tr key={s.id} className="border-t border-border">
                    <td className="px-5 py-3">{s.name}</td>
                    <td className="px-5 py-3">{s.email}</td>
                    <td className="px-5 py-3">{s.year_group || "—"}</td>
                    <td className="px-5 py-3">{(s.subjects || []).join(", ") || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="mt-3 text-muted-foreground">No student accounts yet.</p>
        )}
      </section>

      <section className="mt-12">
        <h2 className="text-2xl">Add a practice question</h2>
        <form onSubmit={addQuestion} className="mt-4 grid max-w-2xl gap-4 rounded-[22px] border border-border bg-card p-6 sm:grid-cols-2">
          <div className="space-y-2"><Label htmlFor="tq-subject">Subject</Label><Input id="tq-subject" required value={q.subject} onChange={(e) => setQ({ ...q, subject: e.target.value })} className="h-11" /></div>
          <div className="space-y-2"><Label htmlFor="tq-level">Level</Label>
            <select id="tq-level" value={q.level} onChange={(e) => setQ({ ...q, level: e.target.value })} className="h-11 w-full rounded-lg border border-input bg-background px-3 text-sm">
              {["KS2", "KS3", "GCSE", "A-Level", "BTEC", "11+"].map((l) => <option key={l}>{l}</option>)}
            </select>
          </div>
          <div className="space-y-2"><Label htmlFor="tq-topic">Topic</Label><Input id="tq-topic" value={q.topic} onChange={(e) => setQ({ ...q, topic: e.target.value })} className="h-11" /></div>
          <div className="space-y-2"><Label htmlFor="tq-type">Type</Label>
            <select id="tq-type" value={q.type} onChange={(e) => setQ({ ...q, type: e.target.value })} className="h-11 w-full rounded-lg border border-input bg-background px-3 text-sm">
              <option value="mcq">Multiple choice</option>
              <option value="short">Short answer</option>
            </select>
          </div>
          <div className="space-y-2 sm:col-span-2"><Label htmlFor="tq-prompt">Question</Label><Input id="tq-prompt" required value={q.prompt} onChange={(e) => setQ({ ...q, prompt: e.target.value })} className="h-11" /></div>
          {q.type === "mcq" && (
            <div className="space-y-2 sm:col-span-2"><Label htmlFor="tq-options">Options (comma-separated)</Label><Input id="tq-options" required value={q.options} onChange={(e) => setQ({ ...q, options: e.target.value })} className="h-11" placeholder="Paris, London, Berlin" /></div>
          )}
          <div className="space-y-2"><Label htmlFor="tq-answer">Correct answer</Label><Input id="tq-answer" required value={q.answer} onChange={(e) => setQ({ ...q, answer: e.target.value })} className="h-11" /></div>
          <div className="space-y-2"><Label htmlFor="tq-expl">Explanation (shown after answering)</Label><Input id="tq-expl" value={q.explanation} onChange={(e) => setQ({ ...q, explanation: e.target.value })} className="h-11" /></div>
          <Button type="submit" className="h-11 rounded-full px-6 sm:col-span-2 sm:w-fit">Add question</Button>
        </form>
      </section>
    </div>
  );
}
