import type { Metadata } from "next";
import { ReactNode } from "react";
import { Shell } from "@/components/shell";

export const metadata: Metadata = { title: "STAFF", robots: { index: false } };

export default function DeskLayout({ children }: { children: ReactNode }) { return <Shell>{children}</Shell>; }
