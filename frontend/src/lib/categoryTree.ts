import type { CategoryNode, LocationNode } from "@/lib/api/types";

export type TreeChoice = { value: string; label: string };

/** Объявление подаётся только в рубрику без подрубрик; в списке она подписана полным путём. */
export function leafCategoryChoices(tree: CategoryNode[], parentPath: string[] = []): TreeChoice[] {
  return tree.flatMap((node) => {
    const path = [...parentPath, node.name];
    if (node.children?.length) return leafCategoryChoices(node.children, path);
    return [{ value: node.slug, label: path.join(" → ") }];
  });
}

/** Город и его районы: районы с отступом под своим городом. */
export function locationChoices(tree: LocationNode[], depth = 0): TreeChoice[] {
  return tree.flatMap((node) => [
    { value: String(node.id), label: `${"    ".repeat(depth)}${node.name}` },
    ...locationChoices(node.children ?? [], depth + 1),
  ]);
}
