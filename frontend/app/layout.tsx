import type { Metadata, Viewport } from "next";
import { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "STAFF: your personal AI department",
  description: "Three AI agents research, write and fact-check your work. Nothing leaves until you approve it.",
  icons: { icon: "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%23febd17'/%3E%3Crect x='11' y='4' width='10' height='3.500' rx='1.700' fill='%23242424'/%3E%3Ccircle cx='16' cy='15.500' r='4.500' fill='%23242424'/%3E%3Cpath d='M6 32c0-12 20-12 20 0Z' fill='%238460b5' stroke='%23242424' stroke-width='1.500'/%3E%3C/svg%3E" },
};
export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
