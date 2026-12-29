"use client";

// Portal v1 (slice 2) + lessons/profile (slice 3): identity, linked children,
// student profile, lesson requests + upcoming lessons, platform links.
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ExternalLink, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch, clearToken, getToken } from "@/lib/auth";
import { PLATFORMS } from "@/lib/platforms";
import { fmtDateTime } from "@/lib/format";

const SUBJECTS = ["Maths", "English", "Combined Science", "Biology", "Chemistry", "Physics"];

export default function PortalPage() {
  const router = useRouter();
  const [me, setMe] = useState(null);
  const [students, setStudents] = useState([]);
  const [studentEmail, setStudentEmail] = useState("");
  const [profile, setProfile] = useState({ year_group: "", subjects: [], target_grade: "", school: "", notes: "" });
  const [subjectsText, setSubjectsText] = useState("");
  const [bookings, setBookings] = useState([]);
  const [lesson, setLesson] = useState({ student_id: "", subject: "Maths", type: "one_to_one", starts_at: "", duration_minutes: 60 });
  const [problem, setProblem] = useState("");
  const [loading, setLoading] = useState(true);

  async function loadAll(token) {
    const user = await apiFetch("/api/auth/me", { token });
    setMe(user);
    if (user.role === "parent") {
      const kids = await apiFetch("/api/auth/my-students", { token });
      setStudents(kids);
      setLesson((l) => ({ ...l, student_id: l.student_id || (kids[0]?.id ?? "") }));
    }
    if (user.role === "student") {
      setLesson((l) => ({ ...l, student_id: user.id }));
      const p = await apiFetch("/api/profile/me", { token });
      setProfile(p);
      setSubjectsText((p.subjects || []).join(", "));
    }
    setBookings(await apiFetch("/api/bookings/mine", { token }));
  }

  useEffect(() => {
    const token = getToken();
    if (!token) {
      router.replace("/login");
      return;
    }
    loadAll(token)
      .catch(() => {
        clearToken();
        router.replace("/login");
      })
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  async function linkStudent(e) {
    e.preventDefault();
    setProblem("");
    try {
      const token = getToken();
      await apiFetch("/api/auth/link-student", { method: "POST", token, body: { student_email: studentEmail } });
      const kids = await apiFetch("/api/auth/my-students", { token });
      setStudents(kids);
      setLesson((l) => ({ ...l, student_id: l.student_id || (kids[0]?.id ?? "") }));
      setStudentEmail("");
    } catch (err) {
      setProblem(err.message);
    }
  }

  async function saveProfile(e) {
    e.preventDefault();
    setProblem("");
    try {
      const token = getToken();
      const subjects = subjectsText.split(",").map((s) => s.trim()).filter(Boolean);
      await apiFetch("/api/profile/me", { method: "PUT", token, body: { ...profile, subjects } });
    } catch (err) {
      setProblem(err.message);
    }
  }

  async function requestLesson(e) {
    e.preventDefault();
    setProblem("");
    try {
      const token = getToken();
      await apiFetch("/api/bookings", {
        method: "POST",
        token,
        body: { ...lesson, starts_at: new Date(lesson.starts_at).toISOString(), duration_minutes: Number(lesson.duration_minutes) },
      });
      setBookings(await apiFetch("/api/bookings/mine", { token }));
    } catch (err) {
      setProblem(err.message);
    }
  }

  async function cancelLesson(id) {
    try {
      const token = getToken();
      await apiFetch(`/api/bookings/${id}`, { method: "PATCH", token, body: { status: "cancelled" } });
      setBookings(await apiFetch("/api/bookings/mine", { token }));
    } catch (err) {
      setProblem(err.message);
    }
  }

  function logout() {
    clearToken();
    router.push("/login");
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-5 py-24 text-center text-muted-foreground">
        <Loader2 className="mx-auto h-6 w-6 animate-spin" />
      </div>
    );
  }
  if (!me) return null;

  const upcoming = bookings.filter((b) => b.status === "confirmed" || b.status === "requested");

  return (
    <div className="mx-auto max-w-5xl px-5 py-14 md:px-8 md:py-20">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="eyebrow">Smart Learning Hub</p>
          <h1 className="mt-3 text-4xl">Welcome, {me.display_name.split(" ")[0]}</h1>
          <p className="mt-2 text-[15px] text-muted-foreground">{me.role} · {me.email}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button asChild variant="outline" className="rounded-full">
            <a href="/portal/password">Change password</a>
          </Button>
          <Button variant="outline" className="rounded-full" onClick={logout}>Sign out</Button>
        </div>
      </div>
      {problem && <p className="mt-4 text-sm text-destructive">{problem}</p>}

      <div className="mt-10 rounded-[18px] border border-border bg-secondary/60 p-6">
        <h2 className="font-heading text-xl">AI Study Assistant</h2>
        <p className="mt-2 max-w-xl text-[15px] text-muted-foreground">
          Stuck between lessons? Get step-by-step help and hints on any topic.
        </p>
        <a href="/portal/assistant" className="mt-4 inline-flex h-11 items-center rounded-full bg-primary px-6 text-sm font-medium text-primary-foreground">
          Open the assistant
        </a>
      </div>

      {me.role === "parent" && (
        <section className="mt-12">
          <h2 className="text-2xl">Your children</h2>
          {students.length ? (
            <ul className="mt-4 space-y-2">
              {students.map((s) => (
                <li key={s.id} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                  <strong>{s.display_name}</strong> <span className="text-muted-foreground">· {s.email}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-[15px] text-muted-foreground">Link your child&apos;s student account by email to see their learning here.</p>
          )}
          <form onSubmit={linkStudent} className="mt-4 flex max-w-md gap-2">
            <Input type="email" required placeholder="Student account email" value={studentEmail} onChange={(e) => setStudentEmail(e.target.value)} className="h-11" />
            <Button type="submit" className="h-11 rounded-full px-5">Link</Button>
          </form>
        </section>
      )}

      {me.role === "student" && (
        <section className="mt-12">
          <h2 className="text-2xl">My profile</h2>
          <form onSubmit={saveProfile} className="mt-4 grid max-w-2xl gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="pf-year">Year group</Label>
              <Input id="pf-year" value={profile.year_group} onChange={(e) => setProfile((p) => ({ ...p, year_group: e.target.value }))} className="h-11" placeholder="Year 11" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="pf-target">Target grade</Label>
              <Input id="pf-target" value={profile.target_grade} onChange={(e) => setProfile((p) => ({ ...p, target_grade: e.target.value }))} className="h-11" placeholder="8" />
            </div>
            <div className="space-y-2 sm:col-span-2">
              <Label htmlFor="pf-subjects">Subjects (comma-separated)</Label>
              <Input id="pf-subjects" value={subjectsText} onChange={(e) => setSubjectsText(e.target.value)} className="h-11" placeholder={SUBJECTS.join(", ")} />
            </div>
            <Button type="submit" className="h-11 rounded-full px-6 sm:col-span-2 sm:w-fit">Save profile</Button>
          </form>
        </section>
      )}

      {(me.role === "student" || me.role === "parent") && (
        <section className="mt-14">
          <h2 className="text-2xl">Lessons</h2>
          {upcoming.length ? (
            <ul className="mt-4 space-y-3">
              {upcoming.map((b) => (
                <li key={b.id} className="flex flex-wrap items-center justify-between gap-3 rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                  <span>
                    <strong>{b.subject}</strong> · {fmtDateTime(b.starts_at)} · {b.duration_minutes} min
                    {me.role === "parent" ? ` · ${b.student_name}` : ""}{" "}
                    <span className="text-muted-foreground">({b.status})</span>
                  </span>
                  <span className="flex gap-2">
                    {b.status === "confirmed" && b.meeting_link && (
                      <a href={b.meeting_link} target="_blank" rel="noreferrer" className="inline-flex h-9 items-center rounded-full bg-primary px-4 text-sm font-medium text-primary-foreground">
                        Join lesson
                      </a>
                    )}
                    {b.status === "confirmed" && b.whiteboard_link && (
                      <a href={b.whiteboard_link} target="_blank" rel="noreferrer" className="inline-flex h-9 items-center rounded-full border border-border px-4 text-sm font-medium">
                        Join whiteboard
                      </a>
                    )}
                    {b.status === "requested" && (
                      <Button variant="outline" className="h-9 rounded-full px-4" onClick={() => cancelLesson(b.id)}>Cancel request</Button>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-[15px] text-muted-foreground">No upcoming lessons yet — request one below.</p>
          )}

          <form onSubmit={requestLesson} className="mt-6 grid max-w-2xl gap-4 sm:grid-cols-2">
            {me.role === "parent" && (
              <div className="space-y-2">
                <Label htmlFor="bk-student">Student</Label>
                <select id="bk-student" required value={lesson.student_id} onChange={(e) => setLesson((l) => ({ ...l, student_id: e.target.value }))} className="h-11 w-full rounded-lg border border-input bg-background px-3 text-sm">
                  <option value="">Choose…</option>
                  {students.map((s) => <option key={s.id} value={s.id}>{s.display_name}</option>)}
                </select>
              </div>
            )}
            <div className="space-y-2">
              <Label htmlFor="bk-subject">Subject</Label>
              <select id="bk-subject" value={lesson.subject} onChange={(e) => setLesson((l) => ({ ...l, subject: e.target.value }))} className="h-11 w-full rounded-lg border border-input bg-background px-3 text-sm">
                {SUBJECTS.map((s) => <option key={s}>{s}</option>)}
              </select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="bk-type">Type</Label>
              <select id="bk-type" value={lesson.type} onChange={(e) => setLesson((l) => ({ ...l, type: e.target.value }))} className="h-11 w-full rounded-lg border border-input bg-background px-3 text-sm">
                <option value="one_to_one">One-to-one</option>
                <option value="group">Group</option>
                <option value="taster">Taster session</option>
              </select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="bk-when">Preferred date &amp; time</Label>
              <Input id="bk-when" type="datetime-local" required value={lesson.starts_at} onChange={(e) => setLesson((l) => ({ ...l, starts_at: e.target.value }))} className="h-11" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="bk-duration">Length</Label>
              <select id="bk-duration" value={lesson.duration_minutes} onChange={(e) => setLesson((l) => ({ ...l, duration_minutes: e.target.value }))} className="h-11 w-full rounded-lg border border-input bg-background px-3 text-sm">
                <option value={30}>30 minutes</option>
                <option value={60}>60 minutes</option>
                <option value={90}>90 minutes</option>
                <option value={120}>2 hours</option>
              </select>
            </div>
            <Button type="submit" disabled={me.role === "parent" && !lesson.student_id} className="h-11 rounded-full px-6 sm:col-span-2 sm:w-fit">
              Request lesson
            </Button>
          </form>
          <p className="mt-3 max-w-2xl text-sm text-muted-foreground">
            Your tutor confirms and sends the lesson link — it will appear here.
          </p>
        </section>
      )}

      <section className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {[
          ...(me.role === "admin" ? [["/portal/enquiries", "Website enquiries", "New families who have asked about tuition."]] : []),
          ...(me.role === "admin" ? [["/portal/admin", "Admin dashboard", "Lessons, enquiries, users, shop, orders and site settings."]] : []),
          ["/portal/practice", "Practice questions", "Exam-style questions with instant feedback."],
          ["/portal/progress", "My progress", "Your scores, trends and weak topics."],
          ["/portal/assistant", "AI Study Assistant", "Step-by-step help between lessons."],
          ["/portal/flashcards", "Flashcards", "Active recall that reschedules itself."],
          ["/portal/planner", "Revision planner", "A dated plan to your exam, weak topics first."],
          ["/portal/marking", "Mark my answer", "Examiner-style feedback on a photo of your work."],
          ["/portal/child", "Child overview (parents)", "Progress, lessons and markings for your child."],
          ["/portal/tutor", "Tutor dashboard", "Confirm lessons, review AI marking, add questions."],
          ["/help", "Help & guides", "Guides for parents, students, tutors and admins."],
        ].map(([href, title, text]) => (
          <a key={href} href={href} className="rounded-[18px] border border-border bg-card p-6 transition-shadow hover:shadow-lg">
            <p className="font-heading text-lg">{title}</p>
            <p className="mt-2 text-sm text-muted-foreground">{text}</p>
          </a>
        ))}
      </section>

      <section className="mt-14">
        <h2 className="text-2xl">Your learning platforms</h2>
        <p className="mt-3 max-w-2xl text-[15px] text-muted-foreground">
          Each platform opens in a new tab. Sign in there with the account your tutor gave you —
          the portal brings your links together in one place.
        </p>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {PLATFORMS.map((p) => (
            <a key={p.name} href={p.url} target="_blank" rel="noreferrer" className="rounded-[18px] border border-border bg-card p-6 transition-shadow hover:shadow-lg">
              <p className="flex items-center justify-between font-heading text-lg">
                {p.name} <ExternalLink className="h-4 w-4 text-muted-foreground" />
              </p>
              <p className="mt-2 text-sm text-muted-foreground">{p.purpose}</p>
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}
