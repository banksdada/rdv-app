"use client";

// Slice 2 dashboard v1: who am I, my linked children (parents), platform links.
// Lessons/progress/practice arrive in slices 3–4.
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ExternalLink, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiFetch, clearToken, getToken } from "@/lib/auth";
import { PLATFORMS } from "@/lib/platforms";

export default function PortalPage() {
  const router = useRouter();
  const [me, setMe] = useState(null);
  const [students, setStudents] = useState([]);
  const [studentEmail, setStudentEmail] = useState("");
  const [problem, setProblem] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      router.replace("/login");
      return;
    }
    (async () => {
      try {
        const user = await apiFetch("/api/auth/me", { token });
        setMe(user);
        if (user.role === "parent") {
          setStudents(await apiFetch("/api/auth/my-students", { token }));
        }
      } catch {
        clearToken();
        router.replace("/login");
      } finally {
        setLoading(false);
      }
    })();
  }, [router]);

  async function linkStudent(e) {
    e.preventDefault();
    setProblem("");
    try {
      const token = getToken();
      await apiFetch("/api/auth/link-student", { method: "POST", token, body: { student_email: studentEmail } });
      setStudents(await apiFetch("/api/auth/my-students", { token }));
      setStudentEmail("");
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

  return (
    <div className="mx-auto max-w-5xl px-5 py-14 md:px-8 md:py-20">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="eyebrow">Smart Learning Hub</p>
          <h1 className="mt-3 text-4xl">Welcome, {me.display_name.split(" ")[0]}</h1>
          <p className="mt-2 text-[15px] text-muted-foreground">
            {me.role} · {me.email}
          </p>
        </div>
        <Button variant="outline" className="rounded-full" onClick={logout}>
          Sign out
        </Button>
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
            <Input
              type="email"
              required
              placeholder="Student account email"
              value={studentEmail}
              onChange={(e) => setStudentEmail(e.target.value)}
              className="h-11"
            />
            <Button type="submit" className="h-11 rounded-full px-5">Link</Button>
          </form>
          {problem && <p className="mt-3 text-sm text-destructive">{problem}</p>}
        </section>
      )}

      <section className="mt-14">
        <h2 className="text-2xl">Your learning platforms</h2>
        <p className="mt-3 max-w-2xl text-[15px] text-muted-foreground">
          Each platform opens in a new tab. Sign in there with the account your tutor gave you —
          the portal brings your links together in one place.
        </p>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {PLATFORMS.map((p) => (
            <a
              key={p.name}
              href={p.url}
              target="_blank"
              rel="noreferrer"
              className="rounded-[18px] border border-border bg-card p-6 transition-shadow hover:shadow-lg"
            >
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
