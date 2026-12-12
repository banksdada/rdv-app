"use client";

// Last-resort page if the root layout itself fails (item 2). Must render its
// own <html>/<body> and cannot rely on globals.css.
export default function GlobalError() {
  return (
    <html lang="en-GB">
      <body style={{ fontFamily: "system-ui, sans-serif", textAlign: "center", padding: "6rem 1.5rem" }}>
        <h1 style={{ fontSize: "2rem" }}>Something went wrong</h1>
        <p>Sorry — please try again shortly, or return to the RDV Tutors home page.</p>
        <p>
          <a href="/">Back to home</a>
        </p>
      </body>
    </html>
  );
}
