const CONTROL_CHARACTERS = /[\u0000-\u001f\u007f]/;

/**
 * Пускает только пути внутри сайта. `//host` и `/\host` браузер откроет как чужой адрес,
 * а табуляцию и переводы строк он вырезает из URL, так что `/<TAB>/host` превращается в `//host`.
 */
export function safeNextPath(raw: string | null | undefined): string {
  if (!raw || CONTROL_CHARACTERS.test(raw) || !raw.startsWith("/")) return "/";
  if (raw[1] === "/" || raw[1] === "\\") return "/";
  return raw;
}
