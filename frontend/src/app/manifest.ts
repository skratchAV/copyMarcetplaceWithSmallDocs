import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Marketplace",
    short_name: "Marketplace",
    description: "Маркетплейс объявлений",
    start_url: "/",
    display: "standalone",
    background_color: "#17181f",
    theme_color: "#17181f",
    icons: [
      { src: "/icon-192x192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512x512.png", sizes: "512x512", type: "image/png" },
    ],
  };
}
