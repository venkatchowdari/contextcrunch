/**
 * app/api/convert/route.ts
 * ─────────────────────────
 * Next.js App Router API route — proxies multipart file uploads to the
 * FastAPI backend. This sidesteps browser CORS restrictions during local dev
 * and lets you deploy the frontend independently later.
 *
 * POST /api/convert  →  FastAPI POST /api/v1/convert
 */

import { type NextRequest, NextResponse } from "next/server";

const BACKEND = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function POST(req: NextRequest) {
  try {
    const formData = await req.formData();

    const upstream = await fetch(`${BACKEND}/api/v1/convert`, {
      method: "POST",
      body: formData,
      // Don't set Content-Type — let fetch set it with the correct boundary
    });

    const data = await upstream.json();

    return NextResponse.json(data, { status: upstream.status });
  } catch (err: any) {
    console.error("[proxy /api/convert]", err);
    return NextResponse.json(
      { detail: "Backend unreachable. Is FastAPI running on port 8000?" },
      { status: 502 }
    );
  }
}
