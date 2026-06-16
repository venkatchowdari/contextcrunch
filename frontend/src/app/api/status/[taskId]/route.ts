/**
 * app/api/status/[taskId]/route.ts
 * ─────────────────────────────────
 * Proxies Celery task status polling to FastAPI GET /api/v1/status/{task_id}.
 */

import { type NextRequest, NextResponse } from "next/server";

const BACKEND = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function GET(
  _req: NextRequest,
  { params }: { params: { taskId: string } }
) {
  try {
    const upstream = await fetch(
      `${BACKEND}/api/v1/status/${params.taskId}`,
      { cache: "no-store" }
    );
    const data = await upstream.json();
    return NextResponse.json(data, { status: upstream.status });
  } catch (err: any) {
    console.error("[proxy /api/status]", err);
    return NextResponse.json(
      { detail: "Backend unreachable." },
      { status: 502 }
    );
  }
}
