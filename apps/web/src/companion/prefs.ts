import { useSyncExternalStore } from "react";
import type { Corner } from "./state";

/** Per-browser companion preferences (Req 3.5, 3.9). A window event keeps Settings and Layout in sync. */
const ENABLED = "pt-companion";
const CORNER = "pt-companion-corner";
const EVENT = "pt:companion";

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* private mode: the choice lasts for this tab only */
  }
  window.dispatchEvent(new Event(EVENT));
}

export function companionEnabled(): boolean {
  return read(ENABLED) !== "off";
}

export function setCompanionEnabled(on: boolean): void {
  write(ENABLED, on ? "on" : "off");
}

export function storedCorner(): Corner {
  return read(CORNER) === "left" ? "left" : "right";
}

export function storeCorner(corner: Corner): void {
  write(CORNER, corner);
}

function subscribe(fn: () => void): () => void {
  window.addEventListener(EVENT, fn);
  window.addEventListener("storage", fn);
  return () => {
    window.removeEventListener(EVENT, fn);
    window.removeEventListener("storage", fn);
  };
}

export function useCompanionEnabled(): boolean {
  return useSyncExternalStore(subscribe, companionEnabled, () => true);
}
