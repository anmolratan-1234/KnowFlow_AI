import { useEffect, useState } from "react";
import axios from "axios";

type Ready = { status: string; database: string; version: string };

export default function App() {
  const [ready, setReady] = useState<Ready | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    axios.get<Ready>("/health/ready/").then((r) => setReady(r.data)).catch(() => setFailed(true));
  }, []);
  return (
    <main className="min-h-screen grid place-items-center bg-slate-50 text-slate-900">
      <section className="rounded-xl bg-white p-8 shadow max-w-md w-full">
        <h1 className="text-2xl font-semibold">KnowFlow AI</h1>
        <p className="mt-1 text-sm text-slate-500">Phase 1 foundation: backend connectivity check</p>
        <p role="status" className="mt-4 text-sm">
          {failed ? "Backend unreachable." : ready ? `API ${ready.status} · database ${ready.database} · v${ready.version}` : "Checking…"}
        </p>
      </section>
    </main>
  );
}
