"use client";

import { useState } from "react";
import { Topbar } from "@/components/nav/Topbar";
import { MainFooter } from "@/components/nav/MainFooter";
import { CommandPaletteRoot } from "@/components/search/CommandPaletteRoot";
import { ComparatorProvider } from "@/components/compare/ComparatorContext";
import { ComparatorBar } from "@/components/compare/ComparatorBar";
import { PartialEnglishNotice } from "@/components/nav/PartialEnglishNotice";
import { LocaleProvider } from "@/lib/i18n";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <LocaleProvider>
      <ComparatorProvider>
        <div className="app-frame flex flex-col">
          <Topbar onOpenSearch={() => setOpen(true)} />
          <PartialEnglishNotice />
          <main className="flex-1">{children}</main>
          <MainFooter />
          <CommandPaletteRoot open={open} setOpen={setOpen} />
          <ComparatorBar />
        </div>
      </ComparatorProvider>
    </LocaleProvider>
  );
}
