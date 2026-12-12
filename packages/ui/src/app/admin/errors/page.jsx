"use client";

// Item 5: one admin page to read server errors. Credentials stay in this
// browser tab (sessionStorage only). Path defaults to /admin; set
// NEXT_PUBLIC_ADMIN_PATH to match the API's ADMIN_PATH.
import { useEffect, useState } from "react";

const ADMIN_PATH = process.env.NEXT_PUBLIC_ADMIN_PATH || "/admin";

export default function ErrorLogPage() {
  const [token, setToken] = useState("");
  useEffect(() => {
    setToken(sessionStorage.getItem("rdv_admin_token") || "");
  }, []);
  const [totp, setTotp] = useState("");
  const [rows, setRows] = useState(null);
  const [problem, setProblem] = useState("");

  async function load() {
    setProblem("");
    sessionStorage.setItem("rdv_admin_token", token);
    const headers = { Authorization: `Bearer ${token}` };
    if (totp) headers["X-Admin-TOTP"] = totp;
    try {
      const res = await fetch(`${ADMIN_PATH}/errors?limit=50`, { headers });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setRows(await res.json());
    } catch (e) {
      setProblem(`Could not load errors (${e.message}). Check the token${totp ? "/TOTP" : ""} and that the API is reachable at ${ADMIN_PATH}/errors.`);
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-5 py-16 md:px-8">
      <p className="eyebrow">Admin</p>
      <h1 className="mt-3 text-4xl">Server error log</h1>
      <p className="mt-3 max-w-2xl text-[15px] text-muted-foreground">
        Every server error with its URL, user and stack trace. Admin API base path:{" "}
        <code>{ADMIN_PATH}</code>.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <input
          type="password"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          placeholder="Admin token"
          className="h-11 rounded-lg border border-input bg-background px-3 text-sm"
        />
        <input
          value={totp}
          onChange={(e) => setTotp(e.target.value)}
          placeholder="TOTP code (if enabled)"
          className="h-11 rounded-lg border border-input bg-background px-3 text-sm"
        />
        <button
          onClick={load}
          className="inline-flex h-11 items-center rounded-full bg-primary px-6 text-sm font-medium text-primary-foreground"
        >
          Load errors
        </button>
      </div>
      {problem && <p className="mt-4 text-sm text-destructive">{problem}</p>}
      {rows && (
        <div className="mt-8 space-y-4">
          {rows.length === 0 && <p className="text-muted-foreground">No server errors logged.</p>}
          {rows.map((r) => (
            <article key={r.id} className="rounded-[16px] border border-border bg-card p-5">
              <p className="text-sm">
                <strong>{r.method} {r.path}</strong> · {r.status_code} · {r.user_label} ·{" "}
                <time>{new Date(r.created_at).toLocaleString("en-GB")}</time>
              </p>
              <p className="mt-2 text-sm text-muted-foreground">{r.detail}</p>
              {r.trace && (
                <pre className="mt-3 overflow-x-auto rounded-lg bg-secondary p-3 text-xs">{r.trace}</pre>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
