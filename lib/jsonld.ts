import { CHART_RATIOS, type Article } from "@/content/articles";
import { profile } from "@/content/profile";
import { getCaseStudy, type CaseStudy } from "@/content/projects";
import { SITE_NAME, SITE_URL, absoluteUrl } from "@/lib/site";

const PERSON_ID = `${SITE_URL}/#person`;
const WEBSITE_ID = `${SITE_URL}/#website`;

/** Midnight in Malaysia (UTC+8): without a time zone, Google assumes Googlebot's. */
export function dateTime(day: string) {
  return `${day}T00:00:00+08:00`;
}

export function personLd() {
  return {
    "@type": "Person",
    "@id": PERSON_ID,
    name: profile.name,
    url: SITE_URL,
    image: absoluteUrl("/images/nabil-takiyuddin.jpg"),
    jobTitle: profile.role,
    description: profile.answer,
    email: `mailto:${profile.email}`,
    worksFor: { "@type": "Organization", name: profile.employer, url: profile.employerUrl },
    alumniOf: [
      { "@type": "CollegeOrUniversity", name: "Universiti Teknologi MARA (UiTM)" },
      { "@type": "CollegeOrUniversity", name: "Yarmouk University" },
    ],
    knowsAbout: [...profile.knowsAbout],
    knowsLanguage: profile.languages.map((l) => l.name),
    sameAs: [profile.linkedin, profile.github, ...profile.profiles.map((p) => p.url)],
    address: {
      "@type": "PostalAddress",
      addressLocality: profile.location.locality,
      addressRegion: profile.location.region,
      addressCountry: profile.location.countryCode,
    },
  };
}

export function homeLd() {
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "WebSite",
        "@id": WEBSITE_ID,
        url: SITE_URL,
        name: SITE_NAME,
        description: profile.answer,
        inLanguage: "en",
        publisher: { "@id": PERSON_ID },
      },
      {
        "@type": "ProfilePage",
        "@id": `${SITE_URL}/#profilepage`,
        url: SITE_URL,
        name: `${profile.name} | ${profile.role}`,
        inLanguage: "en",
        dateModified: dateTime(profile.updated),
        isPartOf: { "@id": WEBSITE_ID },
        about: { "@id": PERSON_ID },
        mainEntity: { "@id": PERSON_ID },
      },
      personLd(),
    ],
  };
}

export function caseStudyLd(cs: CaseStudy) {
  const url = absoluteUrl(`/projects/${cs.slug}`);
  const contributors = (cs.team ?? [])
    .filter((n) => n !== profile.name)
    .map((name) => ({ "@type": "Person", name }));
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": cs.schemaType,
        "@id": `${url}#work`,
        url,
        mainEntityOfPage: url,
        name: cs.title,
        headline: cs.title.length > 110 ? cs.shortTitle : cs.title,
        description: cs.summary,
        inLanguage: "en",
        keywords: cs.keywords.join(", "),
        datePublished: dateTime(cs.published),
        dateModified: dateTime(cs.updated),
        image: absoluteUrl(`/projects/${cs.slug}/opengraph-image`),
        author: {
          "@type": "Person",
          "@id": PERSON_ID,
          name: profile.name,
          url: SITE_URL,
        },
        ...(contributors.length ? { contributor: contributors } : {}),
        ...(cs.recognition ? { award: cs.recognition.title } : {}),
        isPartOf: { "@type": "WebSite", "@id": WEBSITE_ID, url: SITE_URL, name: SITE_NAME },
      },
      ...(cs.sourceCode
        ? [
            {
              "@type": "SoftwareSourceCode",
              "@id": `${url}#code`,
              name: cs.shortTitle,
              codeRepository: cs.sourceCode.url,
              programmingLanguage: cs.sourceCode.languages,
              author: { "@id": PERSON_ID },
              isBasedOn: { "@id": `${url}#work` },
            },
          ]
        : []),
      ...(cs.video
        ? [
            {
              "@type": "VideoObject",
              "@id": `${url}#video`,
              name: cs.video.title,
              description: cs.video.note ?? cs.summary,
              thumbnailUrl: `https://i.ytimg.com/vi/${cs.video.youtubeId}/hqdefault.jpg`,
              uploadDate: dateTime(cs.video.uploadDate),
              duration: cs.video.duration,
              embedUrl: `https://www.youtube-nocookie.com/embed/${cs.video.youtubeId}`,
              contentUrl: `https://www.youtube.com/watch?v=${cs.video.youtubeId}`,
              author: { "@id": PERSON_ID },
              isPartOf: { "@id": `${url}#work` },
            },
          ]
        : []),
      ...(cs.faq?.length
        ? [
            {
              "@type": "FAQPage",
              "@id": `${url}#faq`,
              url,
              mainEntity: cs.faq.map((f) => ({
                "@type": "Question",
                name: f.q,
                acceptedAnswer: { "@type": "Answer", text: f.a },
              })),
            },
          ]
        : []),
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Home", item: SITE_URL },
          { "@type": "ListItem", position: 2, name: "Case studies", item: `${SITE_URL}/#work` },
          { "@type": "ListItem", position: 3, name: cs.shortTitle, item: url },
        ],
      },
    ],
  };
}

export function articleLd(a: Article) {
  const url = absoluteUrl(`/articles/${a.slug}`);
  const cs = a.caseStudy ? getCaseStudy(a.caseStudy) : undefined;
  const person = { "@type": "Person", "@id": PERSON_ID, name: profile.name, url: SITE_URL };
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Article",
        "@id": `${url}#article`,
        url,
        mainEntityOfPage: url,
        headline: a.title.length > 110 ? a.shortTitle : a.title,
        description: a.summary,
        inLanguage: "en",
        keywords: a.keywords.join(", "),
        datePublished: dateTime(a.published),
        dateModified: dateTime(a.updated),
        image: CHART_RATIOS.map((r) => absoluteUrl(`/images/articles/${a.slug}/chart-${r}.png`)),
        author: person,
        publisher: person,
        about: [
          ...a.topics.map((t) => ({ "@type": "Thing", name: t.name, sameAs: t.url })),
          ...(cs
            ? [
                {
                  "@type": "CreativeWork",
                  "@id": `${absoluteUrl(`/projects/${cs.slug}`)}#work`,
                  name: cs.title,
                  url: absoluteUrl(`/projects/${cs.slug}`),
                },
              ]
            : []),
        ],
        citation: a.sources.map((s) => ({ "@type": "CreativeWork", name: s.name, url: s.url })),
        isPartOf: { "@type": "WebSite", "@id": WEBSITE_ID, url: SITE_URL, name: SITE_NAME },
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Home", item: SITE_URL },
          { "@type": "ListItem", position: 2, name: "Articles", item: absoluteUrl("/articles") },
          { "@type": "ListItem", position: 3, name: a.shortTitle, item: url },
        ],
      },
    ],
  };
}

export function articlesIndexLd(list: Article[]) {
  const url = absoluteUrl("/articles");
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "CollectionPage",
        "@id": `${url}#page`,
        url,
        name: "Articles",
        inLanguage: "en",
        isPartOf: { "@id": WEBSITE_ID },
        author: { "@id": PERSON_ID },
        mainEntity: {
          "@type": "ItemList",
          itemListElement: list.map((a, i) => ({
            "@type": "ListItem",
            position: i + 1,
            url: absoluteUrl(`/articles/${a.slug}`),
            name: a.title,
          })),
        },
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Home", item: SITE_URL },
          { "@type": "ListItem", position: 2, name: "Articles", item: url },
        ],
      },
    ],
  };
}
