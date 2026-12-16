/** Пускает только пути внутри сайта: `//host` и `/\host` браузер откроет как чужой адрес. */
export function safeNextPath(raw: string | null | undefined): string {
  if (!raw || !raw.startsWith("/")) return "/";
  if (raw[1] === "/" || raw[1] === "\\") return "/";
  return raw;
}
