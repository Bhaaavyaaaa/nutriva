import { clsx, type ClassValue } from "clsx";

/** Merge class names conditionally. Thin wrapper so components read cleanly. */
export function cn(...inputs: ClassValue[]) {
  return clsx(inputs);
}
