import type { Metadata, Viewport } from "next";
import { Onest } from "next/font/google";
import { ServiceWorkerRegister } from "@/components/ServiceWorkerRegister";
import { SiteHeader } from "@/components/SiteHeader";
import "./globals.css";
import styles from "./layout.module.css";

const onest = Onest({
  variable: "--font-onest",
  subsets: ["latin", "cyrillic"],
});

export const metadata: Metadata = {
  title: { default: "Marketplace", template: "%s — Marketplace" },
  description: "Маркетплейс объявлений",
};

export const viewport: Viewport = {
  themeColor: "#17181f",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ru" className={onest.variable}>
      <body>
        <SiteHeader />
        <main className={styles.content}>{children}</main>
        <ServiceWorkerRegister />
      </body>
    </html>
  );
}
