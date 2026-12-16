import { articles } from "@/content/articles";
import { OG_SIZE, renderOg } from "@/lib/og";

export const alt = "Articles by Nabil Takiyuddin on marketing analytics and AI";
export const size = OG_SIZE;
export const contentType = "image/png";

export default function Image() {
  return renderOg({
    eyebrow: "Field notes",
    title: "Articles",
    subtitle: "Marketing mix models, AI ontology layers and other experiments, with the numbers.",
    metric: { value: String(articles.length), label: "long-form write-ups" },
  });
}
