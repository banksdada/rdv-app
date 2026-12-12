"use client";

// Slice 6: flashcards with spaced repetition (spec §3.7).
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch, getToken } from "@/lib/auth";
import { cn } from "@/lib/utils";

export default function FlashcardsPage() {
  const router = useRouter();
  const [due, setDue] = useState([]);
  const [revealed, setRevealed] = useState(false);
  const [card, setCard] = useState({ front: "", back: "", topic: "" });
  const [gen, setGen] = useState({ topic: "", material: "" });
  const [problem, setProblem] = useState("");
  const [loading, setLoading] = useState(true);

  async function loadDue() {
    const token = getToken();
    if (!token) return router.replace("/login");
    setDue(await apiFetch("/api/flashcards/due", { token }));
    setRevealed(false);
  }

  useEffect(() => {
    loadDue().catch((e) => setProblem(e.message)).finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function grade(g) {
    try {
      await apiFetch(`/api/flashcards/${due[0].id}/review`, { method: "POST", token: getToken(), body: { grade: g } });
      await loadDue();
    } catch (e) {
      setProblem(e.message);
    }
  }

  async function addCard(e) {
    e.preventDefault();
    setProblem("");
    try {
      await apiFetch("/api/flashcards", { method: "POST", token: getToken(), body: card });
      setCard({ front: "", back: "", topic: "" });
      await loadDue();
    } catch (err) {
      setProblem(err.message);
    }
  }

  async function generate(e) {
    e.preventDefault();
    setProblem("");
    try {
      await apiFetch("/api/flashcards/generate", { method: "POST", token: getToken(), body: gen });
      setGen({ topic: "", material: "" });
      await loadDue();
    } catch (err) {
      setProblem(err.message);
    }
  }

  const current = due[0];

  return (
    <div className="mx-auto max-w-3xl px-5 py-14 md:py-20">
      <p className="eyebrow">Smart Learning Hub</p>
      <h1 className="mt-3 text-4xl">Flashcards</h1>
      <p className="mt-3 text-[15px] text-muted-foreground">
        Active recall, scheduled for you.{" "}
        <Link href="/portal" className="text-primary underline-offset-4 hover:underline">Back to portal</Link>
      </p>
      {problem && <p className="mt-4 text-sm text-destructive">{problem}</p>}

      {loading ? (
        <p className="mt-12 text-center text-muted-foreground"><Loader2 className="mx-auto h-6 w-6 animate-spin" /></p>
      ) : current ? (
        <div className="mt-8">
          <button
            type="button"
            onClick={() => setRevealed((r) => !r)}
            className="block min-h-[180px] w-full rounded-[22px] border border-border bg-card p-8 text-center shadow-[0_30px_80px_-40px_rgba(16,40,80,0.35)]"
          >
            <p className="eyebrow">{current.topic || "Flashcard"}</p>
            <p className="mt-4 whitespace-pre-wrap text-xl leading-relaxed">{revealed ? current.back : current.front}</p>
            <p className="mt-4 text-sm text-muted-foreground">{revealed ? "Tap to flip back" : "Tap to reveal the answer"}</p>
          </button>
          {revealed && (
            <div className="mt-4 flex justify-center gap-3">
              <Button variant="outline" className="h-11 rounded-full px-6" onClick={() => grade("again")}>Again — see soon</Button>
              <Button className="h-11 rounded-full px-6" onClick={() => grade("remember")}>Got it</Button>
            </div>
          )}
          <p className="mt-4 text-center text-sm text-muted-foreground">
            {due.length} card{due.length === 1 ? "" : "s"} due now
          </p>
        </div>
      ) : (
        <p className="mt-8 rounded-[18px] border border-border bg-card p-6 text-[15px] text-muted-foreground">
          All caught up — nothing due right now. Add cards below and they&apos;ll come back spaced out over time.
        </p>
      )}

      <div className="mt-12 grid gap-6 md:grid-cols-2">
        <form onSubmit={addCard} className="space-y-4 rounded-[22px] border border-border bg-card p-6">
          <h2 className="text-xl">Add a card</h2>
          <div className="space-y-2">
            <Label htmlFor="fc-front">Front (question / term)</Label>
            <Input id="fc-front" required value={card.front} onChange={(e) => setCard((c) => ({ ...c, front: e.target.value }))} className="h-11" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="fc-back">Back (answer)</Label>
            <Input id="fc-back" required value={card.back} onChange={(e) => setCard((c) => ({ ...c, back: e.target.value }))} className="h-11" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="fc-topic">Topic</Label>
            <Input id="fc-topic" value={card.topic} onChange={(e) => setCard((c) => ({ ...c, topic: e.target.value }))} className="h-11" placeholder="e.g. Cells" />
          </div>
          <Button type="submit" className="h-11 rounded-full px-6">Add card</Button>
        </form>

        <form onSubmit={generate} className="space-y-4 rounded-[22px] border border-border bg-card p-6">
          <h2 className="text-xl">Make cards with AI</h2>
          <p className="text-sm text-muted-foreground">
            Paste approved learning material (your notes, a textbook section) and we&apos;ll draft 5 cards from it — check them before you study.
          </p>
          <div className="space-y-2">
            <Label htmlFor="fc-gtopic">Topic</Label>
            <Input id="fc-gtopic" required value={gen.topic} onChange={(e) => setGen((g) => ({ ...g, topic: e.target.value }))} className="h-11" placeholder="e.g. Photosynthesis" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="fc-gmaterial">Learning material</Label>
            <textarea
              id="fc-gmaterial"
              required
              minLength={100}
              rows={5}
              value={gen.material}
              onChange={(e) => setGen((g) => ({ ...g, material: e.target.value }))}
              className={cn("w-full rounded-lg border border-input bg-background px-3 py-2 text-sm")}
              placeholder="Paste the approved material here (at least a paragraph)…"
            />
          </div>
          <Button type="submit" variant="outline" className="h-11 rounded-full px-6">Generate 5 cards</Button>
        </form>
      </div>
    </div>
  );
}
