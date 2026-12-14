import type { Metadata } from "next";
import { connection } from "next/server";
import { Suspense } from "react";
import { Breadcrumbs } from "@/components/Breadcrumbs";
import { CategoryTree } from "@/components/CategoryTree";
import { LoadingBlock } from "@/components/LoadingBlock";
import { getCategoryTree } from "@/lib/api/catalog";

export const metadata: Metadata = { title: "Все категории" };

export default function CategoriesPage() {
  return (
    <>
      <Breadcrumbs items={[{ label: "Главная", href: "/" }, { label: "Все категории" }]} />
      <h1>Все категории</h1>
      <Suspense fallback={<LoadingBlock />}>
        <AllCategories />
      </Suspense>
    </>
  );
}

async function AllCategories() {
  await connection();
  return <CategoryTree categories={await getCategoryTree()} />;
}
