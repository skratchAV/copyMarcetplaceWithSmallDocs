"use client";

import { useRouter } from "next/navigation";
import styles from "@/components/form/Form.module.css";
import { FormField } from "@/components/form/FormField";
import type { TreeChoice } from "@/lib/categoryTree";

/** Характеристики зависят от рубрики, поэтому выбор рубрики перезагружает форму с её полями. */
export function CategoryPicker({ choices, selected }: { choices: TreeChoice[]; selected: string }) {
  const router = useRouter();

  return (
    <FormField controlId="category" label="Рубрика">
      <select
        id="category"
        className={styles.control}
        value={selected}
        onChange={(event) => router.push(`/listings/new?category=${encodeURIComponent(event.target.value)}`)}
      >
        <option value="" disabled>
          Выберите рубрику
        </option>
        {choices.map((choice) => (
          <option key={choice.value} value={choice.value}>
            {choice.label}
          </option>
        ))}
      </select>
    </FormField>
  );
}
