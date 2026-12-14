"use client";

// Website enquiries for admin accounts: read them and track follow-up.
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { apiFetch, getToken } from "@/lib/auth";
import { fmtDateTime } from "@/lib/format";

const STATUSES = [["new", "New"], ["contacted", "Contacted"], ["booked", "Booked"]];

export default function EnquiriesPage() {
  const router = useRouter();
  const [rows, setRows] = useState(null);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    const token = getToken();
    if (!token) return router.replace("/login");
    apiFetch("/api/enquiries", { token })
      .then(setRows)
      .catch((e) => setProblem(e.message === "Forbidden" ? "This page is for admin accounts." : e.message));
  }, [router]);

  async function setStatus(id, status) {
    setProblem("");
    try {
      const saved = await apiFetch(`/api/enquiries/${id}`, { method: "PATCH", token: getToken(), body: { status } });
      setRows((all) => all.map((r) => (r.id === id ? saved : r)));
    } catch (e) {
      setProblem(e.message);
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub · Admin</p>
      <h1 className="mt-3 text-4xl">Website enquiries</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>
      {problem && <p className="mt-4 text-sm text-destructive">{problem}</p>}
      {!rows && !problem && <Loader2 className="mt-8 h-6 w-6 animate-spin text-muted-foreground" />}
      {rows && !rows.length && <p className="mt-8 text-muted-foreground">No enquiries yet.</p>}
      <ul className="mt-8 space-y-4">
        {(rows || []).map((r) => (
          <li key={r.id} className="rounded-[16px] border border-border bg-card p-5 text-[15px]">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p><strong>{r.name}</strong> · {r.enquiry_type}</p>
                <p className="text-sm text-muted-foreground">{fmtDateTime(r.created_at)}</p>
              </div>
              <label className="flex items-center gap-2 text-sm">
                Status
                <select value={r.status} onChange={(e) => setStatus(r.id, e.target.value)} className="h-10 rounded-lg border border-input bg-background px-3 text-sm">
                  {STATUSES.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
                </select>
              </label>
            </div>
            <p className="mt-3 break-words">
              <a href={`mailto:${r.email}`} className="text-primary underline-offset-4 hover:underline">{r.email}</a>
              {r.phone ? <> · <a href={`tel:${r.phone}`} className="text-primary underline-offset-4 hover:underline">{r.phone}</a></> : null}
            </p>
            <p className="mt-2 text-sm text-muted-foreground">
              {[r.student_name && `Student: ${r.student_name}`, r.year_group, (r.subjects || []).join(", "), r.tuition_model, (r.availability || []).join(", ")].filter(Boolean).join(" · ")}
            </p>
            {r.learning_needs && <p className="mt-2 whitespace-pre-wrap break-words text-sm">{r.learning_needs}</p>}
          </li>
        ))}
      </ul>
    </div>
  );
}
