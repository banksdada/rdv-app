"use client";

// Slice 8 rectification: the admin dashboard. One screen for every admin job —
// lessons + attendance, enquiries, users, students, questions, products,
// orders, marking review, resources, maintenance. Signed in as an admin
// account; the API also still accepts the ADMIN_API_TOKEN for scripts.
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch, getToken } from "@/lib/auth";
import { fmtDateTime, fmtGBP } from "@/lib/format";
import { cn } from "@/lib/utils";

const ADMIN_PATH = process.env.NEXT_PUBLIC_ADMIN_PATH || "/admin";
const selectCls = "h-10 rounded-lg border border-input bg-background px-3 text-sm";

function Section({ id, title, children }) {
  return (
    <section id={id} className="mt-12 scroll-mt-24">
      <h2 className="text-2xl">{title}</h2>
      {children}
    </section>
  );
}

export default function AdminPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [denied, setDenied] = useState(false);
  const [bookings, setBookings] = useState([]);
  const [enquiries, setEnquiries] = useState([]);
  const [users, setUsers] = useState([]);
  const [students, setStudents] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [markings, setMarkings] = useState([]);
  const [resources, setResources] = useState([]);
  const [mode, setMode] = useState("off");
  const [problem, setProblem] = useState("");
  const [notice, setNotice] = useState("");
  const [links, setLinks] = useState({});
  const [attendance, setAttendance] = useState({});
  const [notes, setNotes] = useState({});
  const [newUser, setNewUser] = useState({ name: "", email: "", password: "", role: "tutor" });
  const [newProduct, setNewProduct] = useState({ name: "", category: "Revision guide", subject: "", level: "", price_pounds: "", description: "" });
  const [qForm, setQForm] = useState({ id: "", subject: "", level: "GCSE", board: "", topic: "", tier: "", type: "mcq", prompt: "", options: "", answer: "", explanation: "", marks: 1, active: true });
  const [resourceForm, setResourceForm] = useState({ title: "", subject: "", level: "", url: "" });
  const [resourceFile, setResourceFile] = useState(null);

  const load = useCallback(async () => {
    const token = getToken();
    if (!token) return router.replace("/login");
    try {
      const me = await apiFetch("/api/auth/me", { token });
      if (me.role !== "admin") {
        setDenied(true);
        setReady(true);
        return;
      }
      const [bks, enq, us, st, qs, ps, os_, ms, rs, maint] = await Promise.all([
        apiFetch("/api/bookings/mine", { token }),
        apiFetch(`${ADMIN_PATH}/taster-requests`, { token }),
        apiFetch(`${ADMIN_PATH}/users`, { token }),
        apiFetch("/api/tutor/students", { token }),
        apiFetch(`${ADMIN_PATH}/questions`, { token }),
        apiFetch(`${ADMIN_PATH}/products`, { token }),
        apiFetch(`${ADMIN_PATH}/orders`, { token }),
        apiFetch("/api/marking/mine", { token }),
        apiFetch("/api/resources", { token }),
        apiFetch(`${ADMIN_PATH}/settings/maintenance`, { token }),
      ]);
      setBookings(bks);
      setEnquiries(enq);
      setUsers(us);
      setStudents(st);
      setQuestions(qs);
      setProducts(ps);
      setOrders(os_);
      setMarkings(ms.filter((m) => m.status === "ai_done"));
      setResources(rs);
      setMode(maint.mode);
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

  const token = () => getToken();
  const requested = bookings.filter((b) => b.status === "requested");
  const newEnquiries = enquiries.filter((e) => e.status === "new").length;

  if (!ready) {
    return (
      <div className="mx-auto max-w-3xl px-5 py-24 text-center text-muted-foreground">
        <Loader2 className="mx-auto h-6 w-6 animate-spin" />
      </div>
    );
  }
  if (denied) {
    return (
      <div className="mx-auto max-w-2xl px-5 py-20 text-center">
        <h1 className="text-3xl">Admins only</h1>
        <p className="mt-3 text-muted-foreground">This dashboard needs an admin account. Sign in with yours, or ask an admin to create one.</p>
        <Link href="/portal" className="mt-6 inline-block text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-5 py-14 md:py-20">
      <p className="eyebrow">RDV Tutors · Admin</p>
      <h1 className="mt-3 text-4xl">Admin dashboard</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Portal</Link>
        {" · "}
        <Link href="/admin/error-log" className="text-primary underline-offset-4 hover:underline">Error log</Link>
        {" · "}
        {requested.length} lesson request{requested.length === 1 ? "" : "s"} waiting · {newEnquiries} new enquir{newEnquiries === 1 ? "y" : "ies"} · {markings.length} marking{markings.length === 1 ? "" : "s"} to review
      </p>
      {problem && <p className="mt-4 text-sm text-destructive">{problem}</p>}
      {notice && <p className="mt-4 text-sm text-green-700">{notice}</p>}

      <nav className="mt-6 flex flex-wrap gap-2">
        {[["lessons", "Lessons & attendance"], ["enquiries", "Enquiries"], ["users", "Users & students"], ["questions", "Questions"], ["shop", "Shop & orders"], ["markings", "Marking review"], ["resources", "Resources"], ["site", "Site settings"]].map(([id, label]) => (
          <a key={id} href={`#${id}`} className="rounded-full border border-border px-4 py-2 text-sm hover:border-primary/50">{label}</a>
        ))}
      </nav>

      <Section id="lessons" title="Lessons & attendance">
        {bookings.length ? (
          <ul className="mt-4 space-y-3">
            {bookings.map((b) => (
              <li key={b.id} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                <p>
                  <strong>{b.subject}</strong> · {b.type} · {fmtDateTime(b.starts_at)} · {b.duration_minutes} min · for {b.student_name}{" "}
                  <span className="text-muted-foreground">({b.status}{b.attendance ? ` · ${b.attendance}` : ""})</span>
                </p>
                {b.status === "requested" && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Input placeholder="Google Meet link" value={links[b.id] || ""} onChange={(e) => setLinks((l) => ({ ...l, [b.id]: e.target.value }))} className="h-10 max-w-sm" />
                    <Button className="h-10 rounded-full px-5" onClick={() => act(() => apiFetch(`/api/bookings/${b.id}`, { method: "PATCH", token: token(), body: { status: "confirmed", meeting_link: links[b.id] || "" } }), "Lesson confirmed.")}>Confirm</Button>
                    <Button variant="outline" className="h-10 rounded-full px-5" onClick={() => act(() => apiFetch(`/api/bookings/${b.id}`, { method: "PATCH", token: token(), body: { status: "cancelled" } }), "Lesson request cancelled.")}>Cancel</Button>
                  </div>
                )}
                {(b.status === "confirmed" || b.status === "completed") && (
                  <div className="mt-3 flex flex-wrap items-center gap-2">
                    <select value={attendance[b.id] ?? b.attendance ?? ""} onChange={(e) => setAttendance((a) => ({ ...a, [b.id]: e.target.value }))} className={selectCls}>
                      <option value="">Attendance…</option>
                      <option value="attended">Attended</option>
                      <option value="late">Late</option>
                      <option value="absent">Absent</option>
                    </select>
                    <Button variant="outline" className="h-10 rounded-full px-5" onClick={() => act(() => apiFetch(`/api/bookings/${b.id}`, { method: "PATCH", token: token(), body: { attendance: attendance[b.id] || b.attendance, status: "completed" } }), "Attendance saved.")}>
                      Save attendance
                    </Button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">No lesson requests yet — family requests from the portal appear here.</p>
        )}
      </Section>

      <Section id="enquiries" title="Website enquiries">
        {enquiries.length ? (
          <ul className="mt-4 space-y-3">
            {enquiries.map((e) => (
              <li key={e.id} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                <p><strong>{e.name}</strong> · {e.email}{e.phone ? ` · ${e.phone}` : ""} · {fmtDateTime(e.created_at)}</p>
                <p className="mt-1 text-muted-foreground">
                  {e.enquiry_type} · {e.student_name || "—"} · {e.year_group || "—"} · {(e.subjects || []).join(", ") || "—"}
                  {e.tuition_model ? ` · ${e.tuition_model}` : ""}
                </p>
                {e.learning_needs && <p className="mt-1 text-muted-foreground">{e.learning_needs}</p>}
                <div className="mt-3 flex items-center gap-2">
                  <span className="text-sm text-muted-foreground">Status: {e.status}</span>
                  {e.status === "new" && <Button variant="outline" className="h-9 rounded-full px-4" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/taster-requests/${e.id}`, { method: "PATCH", token: token(), body: { status: "contacted" } }), "Marked contacted.")}>Mark contacted</Button>}
                  {e.status === "contacted" && <Button variant="outline" className="h-9 rounded-full px-4" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/taster-requests/${e.id}`, { method: "PATCH", token: token(), body: { status: "booked" } }), "Marked booked.")}>Mark booked</Button>}
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">No enquiries yet — new ones from the home-page form appear here.</p>
        )}
      </Section>

      <Section id="users" title="Users & students">
        <form
          className="mt-4 grid max-w-2xl gap-3 rounded-[18px] border border-border bg-card p-5 sm:grid-cols-4"
          onSubmit={(e) => {
            e.preventDefault();
            act(() => apiFetch(`${ADMIN_PATH}/users`, { method: "POST", token: token(), body: newUser }), "User created — they can sign in now.");
          }}
        >
          <Input required placeholder="Name" value={newUser.name} onChange={(e) => setNewUser({ ...newUser, name: e.target.value })} className="h-10" />
          <Input required type="email" placeholder="Email" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} className="h-10" />
          <Input required type="password" minLength={8} placeholder="Password (8+ chars)" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} className="h-10" />
          <div className="flex gap-2">
            <select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })} className={cn(selectCls, "flex-1")}>
              <option value="tutor">Tutor</option>
              <option value="admin">Admin</option>
              <option value="parent">Parent</option>
              <option value="student">Student</option>
            </select>
            <Button type="submit" className="h-10 rounded-full px-5">Create</Button>
          </div>
        </form>

        <div className="mt-6 overflow-hidden rounded-[18px] border border-border">
          <table className="w-full text-left text-[15px]">
            <thead className="bg-secondary/60"><tr><th className="px-5 py-3 font-medium">Name</th><th className="px-5 py-3 font-medium">Email</th><th className="px-5 py-3 font-medium">Role</th></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-t border-border">
                  <td className="px-5 py-3">{u.display_name}</td><td className="px-5 py-3">{u.email}</td><td className="px-5 py-3">{u.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <h3 className="mt-8 text-xl">Students ({students.length})</h3>
        {students.length ? (
          <ul className="mt-3 space-y-2">
            {students.map((s) => (
              <li key={s.id} className="rounded-[14px] border border-border bg-card px-5 py-3 text-[15px]">
                <strong>{s.name}</strong> <span className="text-muted-foreground">· {s.email} · {s.year_group || "—"} · {(s.subjects || []).join(", ") || "—"}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">No student accounts yet.</p>
        )}
      </Section>

      <Section id="questions" title="Practice questions">
        <form
          className="mt-4 grid max-w-3xl gap-3 rounded-[18px] border border-border bg-card p-5 sm:grid-cols-3"
          onSubmit={(e) => {
            e.preventDefault();
            const body = { ...qForm, marks: Number(qForm.marks), options: qForm.options.split(",").map((s) => s.trim()).filter(Boolean) };
            delete body.id;
            if (qForm.id) {
              act(() => apiFetch(`${ADMIN_PATH}/questions/${qForm.id}`, { method: "PATCH", token: token(), body }), "Question updated.");
            } else {
              act(() => apiFetch(`${ADMIN_PATH}/questions`, { method: "POST", token: token(), body }), "Question added.");
            }
            setQForm({ id: "", subject: "", level: "GCSE", board: "", topic: "", tier: "", type: "mcq", prompt: "", options: "", answer: "", explanation: "", marks: 1, active: true });
          }}
        >
          <Input required placeholder="Subject" value={qForm.subject} onChange={(e) => setQForm({ ...qForm, subject: e.target.value })} className="h-10" />
          <select value={qForm.level} onChange={(e) => setQForm({ ...qForm, level: e.target.value })} className={selectCls}>
            {["KS2", "KS3", "GCSE", "A-Level", "BTEC", "11+"].map((l) => <option key={l}>{l}</option>)}
          </select>
          <Input placeholder="Topic" value={qForm.topic} onChange={(e) => setQForm({ ...qForm, topic: e.target.value })} className="h-10" />
          <Input placeholder="Board (AQA/Edexcel/OCR)" value={qForm.board} onChange={(e) => setQForm({ ...qForm, board: e.target.value })} className="h-10" />
          <select value={qForm.type} onChange={(e) => setQForm({ ...qForm, type: e.target.value })} className={selectCls}>
            <option value="mcq">Multiple choice</option><option value="short">Short answer</option>
          </select>
          <Input type="number" min={1} value={qForm.marks} onChange={(e) => setQForm({ ...qForm, marks: e.target.value })} className="h-10" aria-label="Marks" />
          <Input required placeholder="Question" value={qForm.prompt} onChange={(e) => setQForm({ ...qForm, prompt: e.target.value })} className="h-10 sm:col-span-3" />
          {qForm.type === "mcq" && <Input required placeholder="Options (comma-separated)" value={qForm.options} onChange={(e) => setQForm({ ...qForm, options: e.target.value })} className="h-10 sm:col-span-3" />}
          <Input required placeholder="Correct answer" value={qForm.answer} onChange={(e) => setQForm({ ...qForm, answer: e.target.value })} className="h-10" />
          <Input placeholder="Explanation shown after answering" value={qForm.explanation} onChange={(e) => setQForm({ ...qForm, explanation: e.target.value })} className="h-10 sm:col-span-2" />
          <div className="flex gap-2 sm:col-span-3">
            <Button type="submit" className="h-10 rounded-full px-5">{qForm.id ? "Save changes" : "Add question"}</Button>
            {qForm.id && <Button type="button" variant="outline" className="h-10 rounded-full px-5" onClick={() => setQForm({ id: "", subject: "", level: "GCSE", board: "", topic: "", tier: "", type: "mcq", prompt: "", options: "", answer: "", explanation: "", marks: 1, active: true })}>Cancel edit</Button>}
          </div>
        </form>

        {questions.length ? (
          <ul className="mt-5 space-y-2">
            {questions.map((qq) => (
              <li key={qq.id} className="flex flex-wrap items-center justify-between gap-3 rounded-[14px] border border-border bg-card px-5 py-3 text-[15px]">
                <span>
                  <strong>{qq.subject}</strong> · {qq.topic || "—"} · {qq.type} · {qq.active ? "active" : "hidden"}
                  <span className="block max-w-xl truncate text-muted-foreground">{qq.prompt}</span>
                </span>
                <span className="flex gap-2">
                  <Button variant="outline" className="h-9 rounded-full px-4" onClick={() => setQForm({ ...qq, options: (qq.options || []).join(", ") })}>Edit</Button>
                  <Button variant="outline" className="h-9 rounded-full px-4" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/questions/${qq.id}`, { method: "PATCH", token: token(), body: { active: !qq.active } }), qq.active ? "Question hidden from students." : "Question shown to students.")}>
                    {qq.active ? "Hide" : "Show"}
                  </Button>
                  <Button variant="outline" className="h-9 rounded-full px-4 text-destructive" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/questions/${qq.id}`, { method: "DELETE", token: token() }), "Question deleted.")}>Delete</Button>
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-4 text-muted-foreground">No questions yet — add the first one above. Students practise them in the portal.</p>
        )}
      </Section>

      <Section id="shop" title="Shop & orders">
        <div className="grid gap-6 lg:grid-cols-2">
          <div>
            <form
              className="grid gap-3 rounded-[18px] border border-border bg-card p-5"
              onSubmit={(e) => {
                e.preventDefault();
                act(() => apiFetch(`${ADMIN_PATH}/products`, { method: "POST", token: token(), body: { name: newProduct.name, category: newProduct.category, subject: newProduct.subject, level: newProduct.level, description: newProduct.description, price_pence: Math.round(Number(newProduct.price_pounds || 0) * 100), active: true } }), "Product added to the shop.");
              }}
            >
              <h3 className="text-lg">Add a product</h3>
              <Input required placeholder="Product name" value={newProduct.name} onChange={(e) => setNewProduct({ ...newProduct, name: e.target.value })} className="h-10" />
              <div className="grid grid-cols-2 gap-3">
                <select value={newProduct.category} onChange={(e) => setNewProduct({ ...newProduct, category: e.target.value })} className={selectCls}>
                  {["Revision guide", "Workbook", "Mock exam", "Past paper pack", "Lesson bundle"].map((c) => <option key={c}>{c}</option>)}
                </select>
                <Input required type="number" step="0.01" min="0" placeholder="Price £" value={newProduct.price_pounds} onChange={(e) => setNewProduct({ ...newProduct, price_pounds: e.target.value })} className="h-10" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <Input placeholder="Subject" value={newProduct.subject} onChange={(e) => setNewProduct({ ...newProduct, subject: e.target.value })} className="h-10" />
                <Input placeholder="Level (GCSE…)" value={newProduct.level} onChange={(e) => setNewProduct({ ...newProduct, level: e.target.value })} className="h-10" />
              </div>
              <Input placeholder="Description" value={newProduct.description} onChange={(e) => setNewProduct({ ...newProduct, description: e.target.value })} className="h-10" />
              <Button type="submit" className="h-10 w-fit rounded-full px-5">Add to shop</Button>
            </form>
            <ul className="mt-4 space-y-2">
              {products.map((p) => (
                <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 rounded-[14px] border border-border bg-card px-4 py-3 text-[15px]">
                  <span><strong>{p.name}</strong> · {fmtGBP((p.price_pence || 0) / 100)} {p.active ? "" : "· hidden"}</span>
                  <span className="flex gap-2">
                    <Button variant="outline" className="h-9 rounded-full px-4" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/products/${p.id}`, { method: "PATCH", token: token(), body: { active: !p.active } }), p.active ? "Product hidden." : "Product shown.")}>{p.active ? "Hide" : "Show"}</Button>
                    <Button variant="outline" className="h-9 rounded-full px-4 text-destructive" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/products/${p.id}`, { method: "DELETE", token: token() }), "Product deleted.")}>Delete</Button>
                  </span>
                </li>
              ))}
              {products.length === 0 && <p className="text-muted-foreground">Shop is empty — add your first product above.</p>}
            </ul>
          </div>

          <div>
            <h3 className="text-lg">Orders ({orders.length})</h3>
            {orders.length ? (
              <ul className="mt-3 space-y-2">
                {orders.map((o) => (
                  <li key={o.id} className="rounded-[14px] border border-border bg-card px-4 py-3 text-[15px]">
                    <p><strong>{o.reference}</strong> · {fmtGBP(o.total_pence / 100)} · {o.payment_method} · <span className="text-muted-foreground">{o.status}</span></p>
                    <p className="text-muted-foreground">{o.name} · {o.email} · {fmtDateTime(o.created_at)}</p>
                    <p className="text-muted-foreground">{(o.items || []).map((i) => `${i.name} ×${i.qty}`).join(", ")}</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {o.status === "awaiting_payment" && <Button className="h-9 rounded-full px-4" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/orders/${o.id}`, { method: "PATCH", token: token(), body: { status: "paid" } }), "Marked paid.")}>Mark paid</Button>}
                      {o.status === "paid" && <Button className="h-9 rounded-full px-4" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/orders/${o.id}`, { method: "PATCH", token: token(), body: { status: "fulfilled" } }), "Marked fulfilled.")}>Mark fulfilled</Button>}
                      {["awaiting_payment", "paid"].includes(o.status) && <Button variant="outline" className="h-9 rounded-full px-4 text-destructive" onClick={() => act(() => apiFetch(`${ADMIN_PATH}/orders/${o.id}`, { method: "PATCH", token: token(), body: { status: "cancelled" } }), "Order cancelled.")}>Cancel</Button>}
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-3 text-muted-foreground">No orders yet.</p>
            )}
          </div>
        </div>
      </Section>

      <Section id="markings" title="AI marking review">
        {markings.length ? (
          <ul className="mt-4 space-y-3">
            {markings.map((m) => (
              <li key={m.id} className="rounded-[14px] border border-border bg-card px-5 py-4 text-[15px]">
                <p><strong>{m.subject}</strong> · {m.score}/{m.max_marks} · {fmtDateTime(m.created_at)}</p>
                <p className="mt-1 text-muted-foreground">{m.question}</p>
                {m.summary && <p className="mt-1">{m.summary}</p>}
                <div className="mt-3 flex gap-2">
                  <Input placeholder="Tutor note shown to the family" value={notes[m.id] || ""} onChange={(e) => setNotes((n) => ({ ...n, [m.id]: e.target.value }))} className="h-10 max-w-md" />
                  <Button variant="outline" className="h-10 rounded-full px-5" onClick={() => act(() => apiFetch(`/api/marking/${m.id}/review`, { method: "PATCH", token: token(), body: { tutor_note: notes[m.id] || "" } }), "Review saved.")}>Mark reviewed</Button>
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-muted-foreground">Nothing waiting for review.</p>
        )}
      </Section>

      <Section id="resources" title="Learning resources">
        <form
          className="mt-4 grid max-w-2xl gap-3 rounded-[18px] border border-border bg-card p-5 sm:grid-cols-2"
          onSubmit={async (e) => {
            e.preventDefault();
            const body = new FormData();
            body.append("title", resourceForm.title);
            body.append("subject", resourceForm.subject);
            body.append("level", resourceForm.level);
            body.append("url", resourceForm.url);
            if (resourceFile) body.append("file", resourceFile);
            setProblem("");
            try {
              const res = await fetch("/api/resources", { method: "POST", headers: { Authorization: `Bearer ${getToken()}` }, body });
              const data = await res.json().catch(() => ({}));
              if (!res.ok) throw new Error(data.detail || `Upload failed (${res.status})`);
              setNotice("Resource added — students can see it in Practice.");
              setResourceForm({ title: "", subject: "", level: "", url: "" });
              setResourceFile(null);
              await load();
            } catch (err) {
              setProblem(err.message);
            }
          }}
        >
          <Input required placeholder="Title" value={resourceForm.title} onChange={(e) => setResourceForm({ ...resourceForm, title: e.target.value })} className="h-10 sm:col-span-2" />
          <Input placeholder="Subject" value={resourceForm.subject} onChange={(e) => setResourceForm({ ...resourceForm, subject: e.target.value })} className="h-10" />
          <Input placeholder="Level" value={resourceForm.level} onChange={(e) => setResourceForm({ ...resourceForm, level: e.target.value })} className="h-10" />
          <Input placeholder="Or a link (https://…)" value={resourceForm.url} onChange={(e) => setResourceForm({ ...resourceForm, url: e.target.value })} className="h-10 sm:col-span-2" />
          <Input type="file" onChange={(e) => setResourceFile(e.target.files?.[0] || null)} className="h-10 py-1.5 sm:col-span-2" aria-label="Resource file" />
          <Button type="submit" className="h-10 w-fit rounded-full px-5">Upload resource</Button>
        </form>
        <ul className="mt-4 space-y-2">
          {resources.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 rounded-[14px] border border-border bg-card px-4 py-3 text-[15px]">
              <span><strong>{r.title}</strong> <span className="text-muted-foreground">· {r.subject || "—"} · {r.level || "—"}</span></span>
              <span className="flex gap-2">
                {r.has_file && <a href={`/api/resources/${r.id}/download`} className="inline-flex h-9 items-center rounded-full border border-border px-4 text-sm">Download</a>}
                {r.url && <a href={r.url} target="_blank" rel="noreferrer" className="inline-flex h-9 items-center rounded-full border border-border px-4 text-sm">Open link</a>}
                <Button variant="outline" className="h-9 rounded-full px-4 text-destructive" onClick={() => act(() => apiFetch(`/api/resources/${r.id}`, { method: "DELETE", token: token() }), "Resource deleted.")}>Delete</Button>
              </span>
            </li>
          ))}
          {resources.length === 0 && <p className="text-muted-foreground">No resources yet.</p>}
        </ul>
      </Section>

      <Section id="site" title="Site settings">
        <p className="mt-3 text-[15px] text-muted-foreground">
          Current mode: <strong className="text-foreground">{mode}</strong> —{" "}
          <em>closed</em> shows visitors a friendly holding page; <em>readonly</em> lets people browse but blocks new enquiries/orders.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          {(["off", "readonly", "closed"]).map((m) => (
            <Button
              key={m}
              variant={mode === m ? "default" : "outline"}
              className="h-10 rounded-full px-5 capitalize"
              onClick={() => act(() => apiFetch(`${ADMIN_PATH}/settings/maintenance`, { method: "PATCH", token: token(), body: { mode: m } }), `Site mode: ${m}.`)}
            >
              {m === "off" ? "Live (off)" : m}
            </Button>
          ))}
        </div>
        <p className="mt-6 text-[15px] text-muted-foreground">
          Server errors:{" "}
          <Link href="/admin/error-log" className="text-primary underline-offset-4 hover:underline">open the error log page</Link>{" "}
          (uses your admin login token from this browser, or the `ADMIN_API_TOKEN` for scripts).
        </p>
      </Section>
    </div>
  );
}
