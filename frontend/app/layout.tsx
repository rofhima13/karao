import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";
import { PlayerProvider } from "@/components/PlayerProvider";
import PlayerChrome from "@/components/PlayerChrome";

export const metadata: Metadata = {
  title: "Karao",
  description: "Self-hosted karaoke and band-mode music library",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <PlayerProvider>
          <nav className="topnav">
            <span className="brand">
              <span className="mi">graphic_eq</span> Karao
            </span>
            <Link href="/">Library</Link>
            <Link href="/tasks">Tasks</Link>
            <Link href="/settings">Settings</Link>
          </nav>
          <main className="main">{children}</main>
          <PlayerChrome />
        </PlayerProvider>
      </body>
    </html>
  );
}
