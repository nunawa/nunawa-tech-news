export function formatDateJST(
  date: Date,
  type: "date" | "date-ja" | "datetime-ja",
): string {
  switch (type) {
    case "date": // YYYY-MM-DD
      return date
        .toLocaleDateString("ja-JP", {
          year: "numeric",
          month: "2-digit",
          day: "2-digit",
          timeZone: "Asia/Tokyo",
        })
        .replaceAll("/", "-");
    case "date-ja": // YYYY年MM月DD日
      return date.toLocaleDateString("ja-JP", {
        year: "numeric",
        month: "long",
        day: "numeric",
        timeZone: "Asia/Tokyo",
      });
    case "datetime-ja": // MM月DD日 HH:mm
      return date.toLocaleString("ja-JP", {
        month: "long",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
        timeZone: "Asia/Tokyo",
      });
  }
}

export function extractDomain(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "";
  }
}
