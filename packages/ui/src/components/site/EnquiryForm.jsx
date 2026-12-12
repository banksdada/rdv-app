"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import ChipGroup from "@/components/site/ChipGroup";
import EnquirySuccess from "@/components/site/EnquirySuccess";
import { ENQUIRY_TYPES, YEAR_GROUPS, ENQUIRY_SUBJECTS, TUITION_MODELS, AVAILABILITY, EMPTY_ENQUIRY } from "@/lib/enquiry";

const Field = ({ id, label, ...props }) => (
  <div className="space-y-2"><Label htmlFor={id}>{label}</Label><Input id={id} className="h-12" {...props} /></div>
);

export default function EnquiryForm() {
  const [form, setForm] = useState(EMPTY_ENQUIRY);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("idle"); // idle | pending | success
  const set = (k) => (v) => setForm((f) => ({ ...f, [k]: v?.target ? v.target.value : v }));

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!form.year_group) return setError("Please choose the student's year group.");
    if (!form.subjects.length) return setError("Please choose at least one subject.");
    setError("");
    setStatus("pending");
    try {
      const res = await fetch("/api/taster-requests", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...form, tuition_model: form.tuition_model || undefined }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        if (res.status === 503) {
          throw new Error("We're temporarily read-only while we do some maintenance. Please try again later, or call us.");
        }
        throw new Error(body.detail || "Something went wrong. Please try again.");
      }
      setStatus("success");
    } catch (err) {
      setStatus("idle");
      setError(err.message || "Something went wrong. Please try again.");
    }
  };

  if (status === "success") {
    return <EnquirySuccess name={form.name} type={form.enquiry_type} onReset={() => { setForm(EMPTY_ENQUIRY); setStatus("idle"); }} />;
  }

  return (
    <form onSubmit={onSubmit} className="space-y-6 rounded-[22px] border border-border bg-card p-7 shadow-[0_30px_80px_-40px_rgba(16,40,80,0.35)] md:p-10">
      <ChipGroup label="I'd like to" options={ENQUIRY_TYPES} value={form.enquiry_type} onChange={set("enquiry_type")} />
      <div className="grid gap-5 sm:grid-cols-2">
        <Field id="e-name" label="Parent / guardian name" required value={form.name} onChange={set("name")} />
        <Field id="e-student" label="Student name" value={form.student_name} onChange={set("student_name")} />
        <Field id="e-email" label="Email" type="email" required value={form.email} onChange={set("email")} />
        <Field id="e-phone" label="Phone number" type="tel" value={form.phone} onChange={set("phone")} />
      </div>
      <div className="space-y-2">
        <Label>Current year group *</Label>
        <Select value={form.year_group} onValueChange={set("year_group")}>
          <SelectTrigger className="h-12"><SelectValue placeholder="Choose a year group" /></SelectTrigger>
          <SelectContent>{YEAR_GROUPS.map((y) => <SelectItem key={y} value={y}>{y}</SelectItem>)}</SelectContent>
        </Select>
      </div>
      <ChipGroup label="Subjects required *" options={ENQUIRY_SUBJECTS} value={form.subjects} onChange={set("subjects")} multiple />
      <ChipGroup label="Preferred tuition model" options={TUITION_MODELS} value={form.tuition_model} onChange={set("tuition_model")} />
      <ChipGroup label="Preferred availability" options={AVAILABILITY} value={form.availability} onChange={set("availability")} multiple />
      <div className="space-y-2">
        <Label htmlFor="e-needs">About the student's learning needs</Label>
        <Textarea id="e-needs" rows={4} value={form.learning_needs} onChange={set("learning_needs")} placeholder="School, targets, upcoming exams, topics they find difficult, any additional needs" />
      </div>
      {error && <p className="text-sm text-destructive">{error}</p>}
      <Button type="submit" disabled={status === "pending"} className="h-12 w-full rounded-full text-sm">
        {status === "pending" && <Loader2 className="h-4 w-4 animate-spin" />} Send enquiry
      </Button>
    </form>
  );
}