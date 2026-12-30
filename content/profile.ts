/**
 * Core profile content. Everything here comes from the resume.
 * Edit this file to change the hero, about, impact tiles, education and contact details.
 */

export const profile = {
  /**
   * Last time the home page content changed (YYYY-MM-DD), not counting case
   * studies: bump it when you edit profile, experience, skills or badges. Used
   * as dateModified in the JSON-LD and for the sitemap lastmod.
   */
  updated: "2026-12-30",
  name: "Nabil Takiyuddin",
  role: "MarTech & Analytics Manager",
  employer: "ReMotive Media",
  employerUrl: "https://www.remotivemedia.com/",
  location: {
    locality: "Puchong",
    region: "Selangor",
    country: "Malaysia",
    countryCode: "MY",
  },
  email: "nabil.takiyuddin92@gmail.com",
  linkedin: "https://www.linkedin.com/in/nabil-takiyuddin-/",
  linkedinLabel: "linkedin.com/in/nabil-takiyuddin-",
  /** Only used in the JSON-LD (sameAs). */
  github: "https://github.com/nabiledler92",
  /** Other public profiles: contact section, footer, command palette, llms.txt and JSON-LD (sameAs). */
  profiles: [
    {
      id: "google_developer",
      name: "Google Developer",
      label: "Badges and learning profile",
      url: "https://me.developers.google.com/u/108731640885852802864",
    },
    {
      id: "kaggle",
      name: "Kaggle",
      label: "nabiltakiyuddin",
      url: "https://www.kaggle.com/nabiltakiyuddin",
    },
  ],
  pitch:
    "I connect marketing technology, digital analytics, data engineering and applied AI: CRM and automation platforms, data pipelines, BigQuery models, automated dashboards and AI-assisted workflows.",
  /** Plain, fact-first answer to "who is Nabil Takiyuddin?" shown near the top of the home page. */
  answer:
    "Nabil Takiyuddin is a MarTech and Analytics Manager at ReMotive Media, based in Puchong, Selangor, Malaysia. He has 6 years of experience across marketing technology, digital analytics and data engineering, and holds a Master of Data Science from Universiti Teknologi MARA (UiTM).",
  summary: [
    "MarTech and Analytics Manager with 6 years of experience across marketing technology, digital analytics, and data engineering.",
    "Configures and maintains CRM and marketing automation platforms (Salesforce, Salesforce Account Engagement/Pardot, HubSpot, Demandbase), builds lead scoring models and lifecycle workflows, and owns monthly performance reporting across paid media, SEO, and attribution.",
    "Builds data pipelines (Google Cloud Dataflow, Airbyte, PySpark), BigQuery data models, and automated dashboards in Looker Studio and Tableau, and uses agentic AI tools to automate reporting and content workflows.",
  ],
  about: {
    arc: "My career started in sales and marketing, moved into performance marketing and web analytics, and then into the systems underneath: tagging frameworks, ETL pipelines, BigQuery warehouses, CRM architecture and lead scoring. Today I manage MarTech and analytics at ReMotive Media and build AI-assisted tools that automate reporting and content workflows.",
    path: "It is an unusual path. Before data, I studied Islamic law: a Bachelor of Syariah (Fiqh wa Usul) at Yarmouk University in Jordan, then a Postgraduate Diploma in Syariah Law and Practice at Universiti Teknologi MARA. I later returned to UiTM for a Master of Data Science.",
  },
  languages: [
    { name: "Malay", level: "Native" },
    { name: "English", level: "Professional working" },
    { name: "Arabic", level: "Professional working" },
    { name: "Mandarin", level: "Elementary" },
    { name: "Hebrew", level: "Elementary" },
  ],
  /** Short facts for the hero telemetry strip. */
  telemetry: [
    { label: "Experience", value: "6 years" },
    { label: "Base", value: "Puchong, Selangor, MY" },
    { label: "Current", value: "ReMotive Media · APAC" },
    { label: "Degree", value: "Master of Data Science, UiTM" },
  ],
  knowsAbout: [
    "Marketing technology",
    "Marketing operations",
    "Digital analytics",
    "Data engineering",
    "Machine learning",
    "Applied AI and workflow automation",
    "Salesforce",
    "HubSpot",
    "Google Analytics 4",
    "Google BigQuery",
    "Looker Studio",
    "Tableau",
  ],
} as const;

export type Metric = {
  /** Numeric part, animated on scroll. */
  value: number;
  prefix?: string;
  suffix?: string;
  /** Short label under the number. */
  label: string;
};

export type Achievement = {
  id: string;
  metrics: Metric[];
  /** Exact wording from the resume. */
  text: string;
  org: string;
  /** Grid span on large screens (out of 6 columns). */
  span: 2 | 3 | 4;
};

/** Key Achievements, with the resume's figures and attributions. */
export const achievements: Achievement[] = [
  {
    id: "reporting",
    metrics: [{ value: 95, suffix: "%", label: "less manual reporting" }],
    text: "Reduced manual reporting by 95% by automating Looker Studio and Tableau dashboards, contributing 15% year-on-year to ROI.",
    org: "AS White Global",
    span: 2,
  },
  {
    id: "implementation",
    metrics: [{ value: 95, suffix: "%", label: "less implementation time" }],
    text: "Cut web analytics implementation time by 95% across multiple APAC markets through standardized frameworks.",
    org: "Chubb",
    span: 2,
  },
  {
    id: "dedupe",
    metrics: [{ value: 160000, suffix: "+", label: "duplicate CRM records cleaned" }],
    text: "Cleaned 160,000+ duplicate CRM records across a Salesforce, HubSpot, and Dynamics 365 database using Insycle.",
    org: "2X Marketing",
    span: 2,
  },
  {
    id: "reporting-cycles",
    metrics: [
      { value: 14, prefix: "+", suffix: "%", label: "ROAS" },
      { value: 20, prefix: "+", suffix: "%", label: "paid media revenue" },
      { value: 58, prefix: "+", suffix: "%", label: "SQLs" },
    ],
    text: "Reported +14% ROAS, +20% paid media revenue, and +58% SQLs month-over-month in recent client reporting cycles.",
    org: "ReMotive Media",
    span: 3,
  },
  {
    id: "pmax",
    metrics: [
      { value: 30, prefix: "~", suffix: "%", label: "CPA below target" },
      { value: 40, prefix: "+", suffix: "%", label: "organic lead volume" },
    ],
    text: "Helped drive Performance Max CPA roughly 30% below target while growing organic lead volume by 40%.",
    org: "ReMotive Media",
    span: 3,
  },
  {
    id: "qa",
    metrics: [{ value: 3, suffix: "-layer", label: "QA/QC process" }],
    text: "Designed a 3-layer QA/QC process (self-check, peer review, lead sign-off) adopted as the account-wide standard.",
    org: "2X Marketing",
    span: 3,
  },
  {
    id: "roas",
    metrics: [{ value: 10, suffix: "x+", label: "paid campaign ROAS" }],
    text: "Optimized paid campaign ROAS above 10x across Google Ads and Facebook Ads.",
    org: "DoctorOnCall",
    span: 3,
  },
];

export type Education = {
  degree: string;
  school: string;
  location?: string;
  period: string;
  note?: string;
  details?: string[];
};

export const education: Education[] = [
  {
    degree: "Master of Data Science",
    school: "Universiti Teknologi MARA (UiTM)",
    period: "Sep 2024 – Jul 2026",
    note: "13 courses. Dissertation: Machine Learning-Based Sentiment Analysis for an Intelligent Decision Support System in Malaysian Kopi F&B SMEs.",
    details: [
      "Analyzed 1,000+ customer reviews in a Kopi Kenangan case study, comparing 20 models across 5 experiments.",
      "Selected Logistic Regression with SMOTE as the best model, reaching 92.9% accuracy in sentiment classification.",
      "Built a Streamlit decision-support app with the open-source Qwen 2.5 72B LLM (Hugging Face) acting as an AI business analyst agent.",
    ],
  },
  {
    degree: "Postgraduate Diploma in Syariah Law and Practice",
    school: "Universiti Teknologi MARA (UiTM)",
    period: "2019 – 2020",
  },
  {
    degree: "Bachelor of Syariah (Fiqh wa Usul)",
    school: "Yarmouk University",
    location: "Jordan",
    period: "2011 – 2018",
  },
];

export type Certification = {
  name: string;
  /** Issue date as shown, e.g. "Oct 2026" or "2022". */
  issued?: string;
  expires?: string;
  /** Credential ID from the provider. */
  credentialId?: string;
  /** Provider's verification page. */
  url?: string;
};

/**
 * Certifications grouped by issuer. IDs and URLs come from the LinkedIn
 * "Licenses & certifications" section (checked 2026-11-16).
 */
export const certifications: { issuer: string; items: Certification[] }[] = [
  {
    issuer: "Microsoft",
    items: [
      {
        name: "Generative AI Engineering Professional Certificate",
        issued: "Oct 2026",
        credentialId: "KH7HHTVX9JAB",
        url: "https://www.coursera.org/account/accomplishments/specialization/KH7HHTVX9JAB",
      },
      {
        name: "MLOps and Responsible AI Practices",
        issued: "Oct 2026",
        credentialId: "FI4J5FKV6Y70",
        url: "https://www.coursera.org/account/accomplishments/records/FI4J5FKV6Y70",
      },
    ],
  },
  {
    issuer: "HubSpot Academy",
    items: [
      {
        name: "Sales Hub Software Certified",
        issued: "Nov 2026",
        expires: "Dec 2027",
        credentialId: "8yvyz31y",
        url: "https://app-na2.hubspot.com/academy/achievements/8yvyz31y/en/1/nabil-takiyuddin/hubspot-sales-hub-software-certified",
      },
      {
        name: "Marketing Hub Software Certified",
        issued: "Oct 2026",
        expires: "Nov 2027",
        credentialId: "kx2gm2y0",
        url: "https://app-na2.hubspot.com/academy/achievements/kx2gm2y0/en/1/nabil-takiyuddin/hubspot-marketing-hub-software-certified",
      },
    ],
  },
  {
    issuer: "Salesforce",
    items: [{ name: "Certified Marketing Cloud Account Engagement Specialist" }],
  },
  {
    issuer: "Demandbase",
    items: [
      {
        name: "Digital Marketing Manager",
        issued: "Jun 2026",
        expires: "Jun 2028",
        url: "https://www.credly.com/badges/277eb138-33a3-440d-90c9-474918d615fb",
      },
      {
        name: "Marketing Operations / IT Administrator",
        issued: "Jun 2026",
        url: "https://www.credly.com/badges/d89e5654-5351-45c9-baf5-6a4a56a131ba",
      },
      {
        name: "Digital Advertising Manager",
        issued: "May 2026",
        url: "https://www.credly.com/badges/05858d85-4ce5-41ab-a3b3-a066ecd5ffff",
      },
    ],
  },
  {
    issuer: "Google",
    items: [
      {
        name: "Gen AI APAC Builder 2026 (featured builder, with Hack2Skill)",
        issued: "Nov 2026",
        url: "https://hack2skill.com/event/apac-genaiacademy?tab=meetBuilders",
      },
      {
        name: "Google AI Professional Certificate",
        credentialId: "IRBHCXSUIER5",
        url: "https://www.coursera.org/account/accomplishments/professional-cert/certificate/IRBHCXSUIER5",
      },
      {
        name: "AI for App Deployment",
        issued: "Oct 2026",
        credentialId: "ZENA8KO93USE",
        url: "https://www.coursera.org/account/accomplishments/records/ZENA8KO93USE",
      },
      {
        name: "AI for App Building",
        issued: "Oct 2026",
        credentialId: "LEZHB0DGIJXK",
        url: "https://www.coursera.org/account/accomplishments/records/LEZHB0DGIJXK",
      },
      {
        name: "AI for Data Analysis",
        issued: "Oct 2026",
        credentialId: "W7M3K8AUV6UB",
        url: "https://www.coursera.org/account/accomplishments/records/W7M3K8AUV6UB",
      },
      {
        name: "AI for Content Creation",
        issued: "Oct 2026",
        credentialId: "ARISOSS1IXUG",
        url: "https://www.coursera.org/account/accomplishments/records/ARISOSS1IXUG",
      },
      {
        name: "AI for Writing and Communicating",
        issued: "Oct 2026",
        credentialId: "6UWRALI624L0",
        url: "https://www.coursera.org/account/accomplishments/records/6UWRALI624L0",
      },
      {
        name: "Data Analytics Professional Certificate",
        issued: "2022",
        url: "https://www.credly.com/badges/06730556-d9d1-4558-b185-ad3a9cb7dc88",
      },
      { name: "Business Intelligence Professional Certificate", issued: "2022" },
      {
        name: "Digital Marketing & E-commerce Professional Certificate",
        issued: "2022",
        url: "https://www.credly.com/badges/4d080b64-d4fe-4d3e-89da-8b26856bf380",
      },
      { name: "Building Resilient Streaming Analytics Systems on Google Cloud" },
    ],
  },
  {
    issuer: "IBM",
    items: [{ name: "Data Engineering Professional Certificate", issued: "2022" }],
  },
  {
    issuer: "Other",
    items: [
      { name: "Account-Based Go-to-Market (GTM) Certification" },
      { name: "Pipedrive Setup for Admins" },
      { name: "Crash Course on Python" },
      { name: "Claude 101" },
    ],
  },
];
