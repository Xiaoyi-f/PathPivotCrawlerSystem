/** 常用 Cron 模板：6 位，空格分隔（秒 分 时 日 月 周），不用 / 步进 */

export const CRON_TEMPLATES = [
  { label: "每小时整点", expr: "0 0 * * * *" },
  { label: "每小时 :30", expr: "0 30 * * * *" },
  { label: "每天 00:00", expr: "0 0 0 * * *" },
  { label: "每天 02:00", expr: "0 0 2 * * *" },
  { label: "每天 08:00", expr: "0 0 8 * * *" },
  { label: "每天 12:00", expr: "0 0 12 * * *" },
  { label: "工作日 09:00", expr: "0 0 9 * * 1-5" },
  { label: "工作日 18:00", expr: "0 0 18 * * 1-5" }
] as const;

/** 将常见 6 位 Cron 转成中文说明 */
export function describeCron(expr?: string | null): string {
  if (!expr?.trim()) return "";
  const raw = expr.trim();
  const hit = CRON_TEMPLATES.find(t => t.expr === raw);
  if (hit) return hit.label;

  const parts = raw.split(/\s+/);
  if (parts.length !== 6) return parts.length === 5 ? "请使用 6 位：秒 分 时 日 月 周" : "自定义表达式";

  const [second, minute, hour, day, month, week] = parts;

  if (second === "0" && minute === "0" && hour === "*" && day === "*" && month === "*" && week === "*") {
    return "每小时整点";
  }
  if (second === "0" && minute === "30" && hour === "*" && day === "*" && month === "*" && week === "*") {
    return "每小时 :30";
  }
  if (
    second === "0" &&
    /^\d+$/.test(minute) &&
    /^\d+$/.test(hour) &&
    day === "*" &&
    month === "*" &&
    week === "*"
  ) {
    return `每天 ${hour.padStart(2, "0")}:${minute.padStart(2, "0")}`;
  }
  if (
    second === "0" &&
    /^\d+$/.test(minute) &&
    /^\d+$/.test(hour) &&
    day === "*" &&
    month === "*" &&
    week === "1-5"
  ) {
    return `工作日 ${hour.padStart(2, "0")}:${minute.padStart(2, "0")}`;
  }

  return "自定义表达式";
}
