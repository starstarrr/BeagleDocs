import clsx from "clsx";

/** Req 2: the beagle as the agent's face. The mood shows as a small dot; the same state is always given in text
 * nearby (status line or verification badge), so the image itself is decorative. */
export type Mood = "sniffing" | "happy" | "unsure" | "alert" | "neutral";

const DOT: Record<Mood, string | null> = {
  sniffing: "bg-accent animate-pulse",
  happy: "bg-ok",
  unsure: "bg-warn",
  alert: "bg-danger",
  neutral: null,
};

export function BeagleAvatar({ mood = "neutral", size = 32, className }: { mood?: Mood; size?: number; className?: string }) {
  const dot = DOT[mood];
  return (
    <span className={clsx("relative inline-flex shrink-0", className)} style={{ width: size, height: size }} aria-hidden>
      <img className={clsx("h-full w-full rounded-full object-cover", mood === "sniffing" && "beagle-sniff")} src="/brand/mark.webp" width={size} height={size} alt="" />
      {dot && <span className={clsx("absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full ring-2 ring-elev", dot)} />}
    </span>
  );
}
