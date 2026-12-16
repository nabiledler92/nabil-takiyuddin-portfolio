import { OG_SIZE, renderArticleOg } from "@/lib/og";

export const alt = "Article by Nabil Takiyuddin";
export const size = OG_SIZE;
export const contentType = "image/png";

export default function Image() {
  return renderArticleOg("mmm-benchmark-meridian-pymc");
}
