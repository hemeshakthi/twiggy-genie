export function formatInr(amount: number): string {
  return `₹${Math.round(amount).toLocaleString("en-IN")}`;
}

export function formatIstTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("en-IN", {
      timeZone: "Asia/Kolkata",
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(iso)) + " IST";
  } catch {
    return iso;
  }
}

export function formatPriceBand(band: number): string {
  const clamped = Math.max(1, Math.min(4, band || 1));
  return "₹".repeat(clamped);
}

export function formatRating(rating: number | null | undefined): string {
  if (rating === null || rating === undefined) return "Not provided";
  return rating.toFixed(1);
}

export function formatAllergenLabel(allergen: string): string {
  return allergen
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function formatCountdown(expiresAtIso: string, nowMs: number): {
  expired: boolean;
  label: string;
} {
  const target = Date.parse(expiresAtIso);
  if (Number.isNaN(target)) return { expired: true, label: "00:00" };
  const diffSec = Math.max(0, Math.floor((target - nowMs) / 1000));
  const mins = Math.floor(diffSec / 60);
  const secs = diffSec % 60;
  return {
    expired: diffSec <= 0,
    label: `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`,
  };
}
