export function formatDateJST(date: Date, dateOnly = false): string {
  const options: Intl.DateTimeFormatOptions = dateOnly
    ? { year: "numeric", month: "long", day: "numeric", timeZone: "Asia/Tokyo" }
    : {
        month: "long",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
        timeZone: "Asia/Tokyo",
      };
  return new Intl.DateTimeFormat("ja-JP", options).format(date);
}

export function extractDomain(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "";
  }
}
