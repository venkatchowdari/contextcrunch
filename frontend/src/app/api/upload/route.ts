/**
 * app/api/upload/route.ts
 * ────────────────────────
 * Proxies large file uploads to FastAPI POST /api/v1/upload (async/Celery path).
 */

import { type NextRequest, NextResponse } from "next/server";

const BACKEND = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function POST(req: NextRequest) {
  try {
    const formData = await req.formData();

    const upstream = await fetch(`${BACKEND}/api/v1/upload`, {
      method: "POST",
      body: formData,
    });

    const data = await upstream.json();
    return NextResponse.json(data, { status: upstream.status });
  } catch (err: any) {
    console.error("[proxy /api/upload]", err);
    return NextResponse.json(
      { detail: "Backend unreachable." },
      { status: 502 }
    );
  }
}
