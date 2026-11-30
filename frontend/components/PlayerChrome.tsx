"use client";
// Renders the persistent now-playing UI and coordinates with the dedicated
// karaoke/band full-screen modes: on entering those routes the global player
// pauses and its bar hides so audio never double-plays.
import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { usePlayer } from "./PlayerProvider";
import NowPlaying from "./NowPlaying";

export default function PlayerChrome() {
  const pathname = usePathname();
  const { pause } = usePlayer();
  const dedicatedMode = pathname.startsWith("/karaoke") || pathname.startsWith("/band");

  useEffect(() => {
    if (dedicatedMode) pause();
  }, [dedicatedMode, pause]);

  if (dedicatedMode) return null;
  return <NowPlaying />;
}
