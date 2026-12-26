import { NextResponse } from "next/server";
import { getIndex } from "@/lib/index";

export const dynamic = "force-static";

/** Índice de fichas para el buscador y el comparador, cargado bajo demanda. */
export async function GET() {
  return NextResponse.json(await getIndex());
}
