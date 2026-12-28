/**
 * Projects from the Master of Data Science (UiTM), plus competition work.
 *
 * To add a case study: append an object to `caseStudies`. A page is generated at
 * /projects/<slug> and it is added to the home page, sitemap, llms.txt and command palette.
 * To add a small project card: append an object to `moreProjects`.
 */

import type { StaticImageData } from "next/image";
import gazaDashboardSummary from "@/public/images/projects/gaza-dashboard-summary.webp";
import genaiApacBuilder2026 from "@/public/images/badges/google-genai-apac-builder-2026.webp";

export type ProjectTag = "ML" | "Data Engineering" | "BI" | "Statistics" | "Optimisation";

export const projectTags: ProjectTag[] = ["ML", "Data Engineering", "BI", "Statistics", "Optimisation"];

export type CaseMetric = { value: string; label: string; note?: string };

export type CaseStudy = {
  slug: string;
  /** Short HUD identifier, e.g. "CS-01". */
  code: string;
  title: string;
  shortTitle: string;
  /** schema.org type used in JSON-LD. */
  schemaType: "ScholarlyArticle" | "CreativeWork" | "Article";
  course: { code: string; name: string };
  format: "Individual" | "Group";
  /** Human-readable label, e.g. "Dissertation" or "Group project". */
  formatLabel: string;
  date?: string;
  /** Day this page first went live on the site (YYYY-MM-DD), not when the project was done. */
  published: string;
  /**
   * Last time this page's content changed (YYYY-MM-DD). Used as the sitemap
   * lastmod and dateModified, so bump it only when you edit this case study.
   */
  updated: string;
  /** 50–60 characters. */
  metaTitle: string;
  /** 150–160 characters. */
  metaDescription: string;
  /** One or two sentences for cards and the page intro. */
  summary: string;
  /** Headline number on the home page card. */
  highlight: { value: string; label: string };
  problem: string[];
  approach: { title: string; text: string }[];
  results: { metrics: CaseMetric[]; notes: string[] };
  tools: string[];
  role: string;
  team?: string[];
  supervisor?: string;
  /** Where the work was done. Defaults to the Master of Data Science at UiTM. */
  context?: { label: string; value: string };
  /** External links shown under the page intro, e.g. the source code. */
  links?: { label: string; href: string }[];
  /** A public code repository; adds SoftwareSourceCode to the JSON-LD. */
  sourceCode?: { url: string; languages: string[] };
  /** An architecture diagram shown with the approach (see components/diagrams). */
  diagram?: "golden-record";
  /** Questions and answers shown at the end; adds FAQPage to the JSON-LD. */
  faq?: { q: string; a: string }[];
  /**
   * A YouTube video shown in a "Watch" section before the problem; adds VideoObject to the
   * JSON-LD. Embedded from youtube-nocookie.com, which must stay in `frame-src` in next.config.ts.
   */
  video?: { youtubeId: string; title: string; uploadDate: string; duration: string; note?: string };
  /**
   * A live app embedded in a "Live demo" section of the page. The app's origin
   * must also be allowed in `frame-src` in next.config.ts, or the browser blocks it.
   */
  demo?: { url: string; title: string; note?: string };
  /** An award or recognition for this project, shown as a badge under the page intro. */
  recognition?: { title: string; detail: string; image: StaticImageData; href?: string };
  /** A picture of the finished work, shown full width under the page intro. */
  screenshot?: { image: StaticImageData; alt: string; caption: string };
  tags: ProjectTag[];
  keywords: string[];
};

const DEFAULT_CONTEXT = { label: "Programme", value: "Master of Data Science, UiTM" };

export function caseContext(cs: CaseStudy): { label: string; value: string } {
  return cs.context ?? DEFAULT_CONTEXT;
}

export const caseStudies: CaseStudy[] = [
  {
    slug: "kopi-sentiment-idss",
    code: "CS-01",
    published: "2026-11-14",
    updated: "2026-12-28",
    title:
      "Machine Learning-Based Sentiment Analysis for an Intelligent Decision Support System in Malaysian Kopi F&B SMEs",
    shortTitle: "Kopi sentiment analysis and decision support",
    schemaType: "ScholarlyArticle",
    course: { code: "DSC790", name: "Data Science Project" },
    format: "Individual",
    formatLabel: "Master's dissertation",
    metaTitle: "Kopi Sentiment Analysis IDSS Case Study | Nabil Takiyuddin",
    metaDescription:
      "Master's dissertation: sentiment analysis of 1,000+ Kopi Kenangan reviews, comparing six classifiers. Logistic Regression with SMOTE reached 92.5% accuracy.",
    summary:
      "A Master of Data Science dissertation that classifies sentiment in 1,000+ code-switched Malay-English customer reviews (Kopi Kenangan case study) and turns the results into a Streamlit decision-support app with an LLM business-analyst agent.",
    highlight: { value: "92.5%", label: "accuracy, Logistic Regression + SMOTE" },
    problem: [
      "Independent kopi F&B SMEs account for roughly 92% of Malaysia's 136,453 F&B establishments. Their customers leave reviews constantly, but the reviews are written in informal, code-switched Malay-English that is hard to read at scale.",
      "The dissertation asks whether machine-learning sentiment analysis can turn those reviews into an intelligent decision support system (IDSS) for kopi F&B SMEs, using Kopi Kenangan as the case study.",
    ],
    approach: [
      {
        title: "Review data",
        text: "Analysed 1,000+ customer reviews from the Kopi Kenangan case study, written in informal, code-switched Malay-English.",
      },
      {
        title: "Six classifiers",
        text: "Compared Naive Bayes, SVM, Logistic Regression, Decision Tree, Random Forest and XGBoost on the same sentiment-classification task.",
      },
      {
        title: "Five experimental conditions",
        text: "Ran the models under baseline, hyperparameter-tuned, SMOTE-resampled and two ensemble-combination conditions, producing 20 model-condition results.",
      },
      {
        title: "Decision-support app",
        text: "Built a Streamlit decision-support app in which the open-source Qwen 2.5 7B LLM (Hugging Face) acts as an AI business-analyst agent.",
      },
    ],
    results: {
      metrics: [
        { value: "92.5%", label: "Selected model accuracy", note: "Logistic Regression with SMOTE, tuned" },
        { value: "20", label: "Model-condition results", note: "Across 5 experiments" },
        { value: "6", label: "Classifiers compared" },
        { value: "1,000+", label: "Customer reviews analysed" },
      ],
      notes: [
        "Logistic Regression with SMOTE and hyperparameter tuning was selected as the best model, reaching 92.5% accuracy (weighted F1 0.917) in sentiment classification.",
        "The work is delivered as a Streamlit decision-support app with Qwen 2.5 7B acting as an AI business-analyst agent.",
        "The live apps linked here differ from the dissertation: they run the untuned version of the model (92.9% accuracy) and Qwen 2.5 72B.",
        "An extended abstract was prepared for PEERS 2026.",
      ],
    },
    tools: [
      "Python",
      "Streamlit",
      "Hugging Face",
      "Qwen 2.5 7B",
      "SMOTE",
      "Logistic Regression",
      "Naive Bayes",
      "SVM",
      "Decision Tree",
      "Random Forest",
      "XGBoost",
    ],
    role: "Individual dissertation for the Master of Data Science at Universiti Teknologi MARA (UiTM).",
    supervisor: "Ts Dr Ahmad Faiz Mohd Ghazali",
    links: [
      { label: "Open the live app", href: "https://idss.nabil-takiyuddin.dev/" },
      { label: "Streamlit version (retrain on your data)", href: "https://kopi-sentiment-idss.streamlit.app/" },
      { label: "Source code on GitHub", href: "https://github.com/nabiledler92/IDSS-sentiment-showcase" },
    ],
    demo: {
      url: "https://idss.nabil-takiyuddin.dev/",
      title: "Kopi sentiment decision-support app",
      note: "Runs on Vercel and loads instantly. Try the Analyze a Review tab, or \"Try the sample file\" in Batch Analyze, then generate an AI brief written by Qwen 2.5 72B through Hugging Face.",
    },
    tags: ["ML"],
    keywords: [
      "sentiment analysis",
      "intelligent decision support system",
      "Malaysian F&B SMEs",
      "code-switched Malay-English",
      "SMOTE",
      "Logistic Regression",
      "Streamlit",
      "Qwen 2.5 7B",
    ],
  },
  {
    slug: "smart-crop-recommendation",
    code: "CS-02",
    published: "2026-11-14",
    updated: "2026-11-14",
    title:
      "Smart Crop Recommendation System: Complementing Sistem GeoTanaman by Jabatan Pertanian Malaysia",
    shortTitle: "Smart crop recommendation system",
    schemaType: "CreativeWork",
    course: { code: "SYS751", name: "Advanced Decision Support Systems" },
    format: "Group",
    formatLabel: "Group project",
    date: "July 2025",
    metaTitle: "Smart Crop Recommendation System Case | Nabil Takiyuddin",
    metaDescription:
      "Group project: a machine-learning crop recommendation system complementing Malaysia's Sistem GeoTanaman. Random Forest reached 95.6% accuracy, with a live demo.",
    summary:
      "A decision-support system that recommends crops with machine learning, designed to complement Sistem GeoTanaman by Jabatan Pertanian Malaysia (Department of Agriculture).",
    highlight: { value: "95.6%", label: "accuracy, Random Forest" },
    problem: [
      "Sistem GeoTanaman is a system by Jabatan Pertanian Malaysia, the Department of Agriculture. The project identified two gaps in the existing system: its advice is generic, and it relies on outdated soil data.",
      "The team set out to build a smart crop recommendation system that complements GeoTanaman instead of replacing it.",
    ],
    approach: [
      {
        title: "Gap analysis",
        text: "Reviewed the existing Sistem GeoTanaman and framed the project around generic advice and outdated soil data.",
      },
      {
        title: "Model building",
        text: "Trained and compared crop-recommendation classifiers in Python with scikit-learn and XGBoost.",
      },
      {
        title: "Decision-support app",
        text: "Wrapped the model in a Streamlit app and presented it as a live demo in July 2025.",
      },
    ],
    results: {
      metrics: [
        { value: "95.6%", label: "Accuracy", note: "Random Forest" },
        { value: "3", label: "Team members" },
        { value: "Live", label: "Streamlit demo", note: "July 2025" },
      ],
      notes: [
        "Random Forest reached 95.6% accuracy.",
        "The system was demonstrated live as a Streamlit application.",
      ],
    },
    tools: ["Python", "scikit-learn", "XGBoost", "Random Forest", "Streamlit"],
    role: "Group project for SYS751 Advanced Decision Support Systems, Master of Data Science, UiTM.",
    team: [
      "Adni Muhammad Fahmi bin Mashudi",
      "Muhammad Aiman Akmal bin Pardan",
      "Nabil Takiyuddin",
    ],
    tags: ["ML"],
    keywords: [
      "crop recommendation",
      "decision support system",
      "Sistem GeoTanaman",
      "Random Forest",
      "Streamlit",
      "agriculture Malaysia",
    ],
  },
  {
    slug: "food-insecurity-forecasting",
    code: "CS-03",
    published: "2026-11-14",
    updated: "2026-11-14",
    title:
      "The Rising of Food Insecurity: A Predictive Modeling for Production, Area Harvested and Yield Outcome",
    shortTitle: "Food insecurity predictive modelling",
    schemaType: "CreativeWork",
    course: { code: "DSC761", name: "Advanced Data Science Technology" },
    format: "Group",
    formatLabel: "Group project",
    metaTitle: "Food Insecurity Predictive Modelling | Nabil Takiyuddin",
    metaDescription:
      "Group project: 12 models predicting crop production, area harvested and yield from 1.9 million rows of data. Random Forest reached R² 0.9998 for production.",
    summary:
      "Twelve models that predict crop production, area harvested and yield from the 1.9-million-row Food Bank of the World dataset, delivered with explainability and a Streamlit app.",
    highlight: { value: "R² 0.9998", label: "Random Forest, production target" },
    problem: [
      "Food insecurity is rising, and planning against it depends on reliable estimates of how much food is produced, on how much land, and at what yield.",
      "The project builds predictive models for three outcomes (Production, Area Harvested and Yield) using the Food Bank of the World dataset: 1,895,975 rows covering 150+ crops and 247+ localities.",
    ],
    approach: [
      {
        title: "Large-scale dataset",
        text: "Worked with the Food Bank of the World dataset: 1,895,975 rows, 150+ crops and 247+ localities.",
      },
      {
        title: "Twelve models",
        text: "Trained four algorithms (Random Forest, XGBoost, Linear Regression and an artificial neural network) against each of three targets: Production, Area Harvested and Yield.",
      },
      {
        title: "Explainability",
        text: "Used feature importance as an explainable-AI (XAI) layer, alongside 3D visualisation of the results.",
      },
      {
        title: "Delivery",
        text: "Shipped the models in a Streamlit app, developed in GitHub Codespaces.",
      },
    ],
    results: {
      metrics: [
        { value: "0.9998", label: "R², Production", note: "Random Forest" },
        { value: "0.9987", label: "R², Area Harvested", note: "Random Forest" },
        { value: "0.9895", label: "R², Yield", note: "Random Forest" },
        { value: "12", label: "Models trained", note: "4 algorithms × 3 targets" },
      ],
      notes: [
        "Random Forest gave the reported R² for all three targets: 0.9998 for Production, 0.9987 for Area Harvested and 0.9895 for Yield.",
        "The project includes feature-importance XAI, 3D visualisation and a Streamlit app.",
      ],
    },
    tools: [
      "Python",
      "scikit-learn",
      "XGBoost",
      "TensorFlow/Keras",
      "Streamlit",
      "GitHub Codespaces",
    ],
    role: "Group project for DSC761 Advanced Data Science Technology, Master of Data Science, UiTM.",
    team: [
      "Muhammad Aiman Akmal bin Pardan",
      "Syaza Amani binti Yacob",
      "Nur Amynah binti Abdul 'Adzim Shukri",
      "Nur Fathihah binti Salmizi",
      "Nabil Takiyuddin",
    ],
    tags: ["ML"],
    keywords: [
      "food insecurity",
      "predictive modelling",
      "Random Forest",
      "XGBoost",
      "explainable AI",
      "Streamlit",
    ],
  },
  {
    slug: "hive-vs-spark-sql",
    code: "CS-04",
    published: "2026-11-14",
    updated: "2026-11-14",
    title: "Hive vs Spark SQL: Benchmarking Table Configurations and File Formats on Hadoop",
    shortTitle: "Hive vs Spark SQL benchmark",
    schemaType: "CreativeWork",
    course: { code: "DSC761", name: "Advanced Data Science Technology" },
    format: "Individual",
    formatLabel: "Individual project",
    metaTitle: "Hive vs Spark SQL Benchmark on Hadoop | Nabil Takiyuddin",
    metaDescription:
      "Individual project benchmarking Hive and Spark SQL on Hadoop across TextFile and Parquet formats and internal, external, partitioned and bucketed tables.",
    summary:
      "A benchmark of Hive against Spark SQL on a Hadoop cluster, comparing file formats and table configurations on Stack Exchange comments and GDELT event data.",
    highlight: { value: "35,826", label: "Stack Exchange comment records" },
    problem: [
      "On a Hadoop cluster, the same query can behave very differently depending on the engine, the file format and how the table is laid out.",
      "This project benchmarks Hive against Spark SQL across those choices: TextFile vs Parquet, internal vs external tables, and partitioned and bucketed tables.",
    ],
    approach: [
      {
        title: "Cluster and data",
        text: "Ran on a Hadoop cluster (HDFS, YARN) using Stack Exchange comments (35,826 records) and GDELT event data.",
      },
      {
        title: "Table configurations",
        text: "Created internal and external tables, plus partitioned and bucketed variants, in both TextFile and Parquet formats.",
      },
      {
        title: "Two engines",
        text: "Ran the workloads in Hive and in Spark SQL, with PySpark scripts for the Spark side, and compared the results across configurations.",
      },
    ],
    results: {
      metrics: [
        { value: "2", label: "Query engines", note: "Hive and Spark SQL" },
        { value: "2", label: "File formats", note: "TextFile and Parquet" },
        { value: "35,826", label: "Comment records", note: "Stack Exchange" },
      ],
      notes: [
        "Parquet reduced storage substantially compared with TextFile.",
        "Columnar formats sped up analytical queries.",
        "Bucketing helped joins.",
      ],
    },
    tools: ["Hadoop", "HDFS", "YARN", "Hive", "Spark SQL", "PySpark", "Parquet"],
    role: "Individual project for DSC761 Advanced Data Science Technology, Master of Data Science, UiTM.",
    tags: ["Data Engineering"],
    keywords: ["Hive", "Spark SQL", "Hadoop", "Parquet", "PySpark", "big data benchmarking"],
  },
  {
    slug: "aco-auditor-scheduling",
    code: "CS-05",
    published: "2026-11-14",
    updated: "2026-11-14",
    title: "Ant Colony Optimization for HRDC Auditor Scheduling and Routing",
    shortTitle: "ACO auditor scheduling and routing",
    schemaType: "CreativeWork",
    course: { code: "ISC747", name: "Optimization with Nature-Inspired Computing" },
    format: "Group",
    formatLabel: "Group project",
    metaTitle: "ACO Auditor Scheduling and Routing Case | Nabil Takiyuddin",
    metaDescription:
      "Group project applying Ant Colony Optimization to an auditor scheduling and routing problem for HRDC (HRD Corp), for a nature-inspired computing course at UiTM.",
    summary:
      "A nature-inspired optimisation project that applies Ant Colony Optimization (ACO) to an auditor scheduling and routing problem for HRDC (HRD Corp).",
    highlight: { value: "ACO", label: "Ant Colony Optimization" },
    problem: [
      "Scheduling auditors and routing them between audits is a combinatorial problem: the number of possible assignments and visit orders grows quickly as auditors and audits are added.",
      "The project models an auditor scheduling and routing problem for HRDC (HRD Corp) and solves it with a nature-inspired metaheuristic.",
    ],
    approach: [
      {
        title: "Problem framing",
        text: "Framed the HRDC case as a combined scheduling and routing problem: which auditor takes which audits, and in what order.",
      },
      {
        title: "Ant Colony Optimization",
        text: "Applied ACO, in which artificial ants build candidate solutions step by step and pheromone trails reinforce the better ones over successive iterations.",
      },
    ],
    results: {
      metrics: [],
      notes: [
        "This page covers the problem and the approach only. Results are not published here.",
      ],
    },
    tools: ["Ant Colony Optimization (ACO)"],
    role: "Group project for ISC747 Optimization with Nature-Inspired Computing, Master of Data Science, UiTM.",
    team: [
      "Muhammad Aiman Akmal bin Pardan",
      "Naelah Farafisyah binti Yahaya",
      "Nur Fathihah binti Salmizi",
      "Nabil Takiyuddin",
    ],
    tags: ["Optimisation"],
    keywords: [
      "Ant Colony Optimization",
      "scheduling",
      "routing",
      "metaheuristics",
      "nature-inspired computing",
    ],
  },
  {
    slug: "myflood",
    code: "CS-06",
    published: "2026-11-21",
    updated: "2026-12-01",
    title: "MyFlood: Flood Depth and Loss Estimates for Malaysian Small Businesses, with a Gemini Assistant",
    shortTitle: "MyFlood flood risk platform",
    schemaType: "CreativeWork",
    course: { code: "AI Builder Cup 2026", name: "Competition entry" },
    format: "Group",
    formatLabel: "Competition entry, team lead",
    date: "October 2026",
    context: { label: "Event", value: "AI Builder Cup 2026" },
    links: [{ label: "Source code on GitHub", href: "https://github.com/nabiledler92/myflood" }],
    recognition: {
      title: "Google Gen AI APAC Builder 2026",
      detail:
        "Published to Google Cloud and Hack2Skill's Meet the Builders showcase, making me one of 1,000 featured builders across APAC.",
      image: genaiApacBuilder2026,
      href: "https://hack2skill.com/event/apac-genaiacademy?tab=meetBuilders",
    },
    metaTitle: "MyFlood Flood Risk Platform Case Study | Nabil Takiyuddin",
    metaDescription:
      "AI Builder Cup 2026 entry mapping modelled river flood depth and rough ringgit loss for 3,421 Malaysian businesses, with a Malay and English Gemini assistant.",
    summary:
      "A web platform that shows a small business how deep river flood water could get at its premises in the model, and what that could roughly cost, with a Gemini assistant that answers in Bahasa Melayu or English.",
    highlight: { value: "3,421", label: "businesses mapped across 5 areas" },
    problem: [
      "Small businesses in Malaysian river towns rarely have an easy way to see how exposed their premises are to flooding, or what a flood could cost them in stock, equipment and lost trading days.",
      "MyFlood turns open global flood models and open map data into a per-business answer: the modelled water depth for a 1 in 10, 20 and 50 years flood, and a rough loss in ringgit. Every figure is labelled \"in the model\": it is not an official flood map, and it never says a place is safe or will flood.",
    ],
    approach: [
      {
        title: "Flood and map data",
        text: "Combined JRC global river flood depth maps (90 m squares) with OpenStreetMap businesses, roads and relief centres, Copernicus elevation data and a record of past floods. Shah Alam is split into 56 sections with a flash flood potential score.",
      },
      {
        title: "Any point in Malaysia",
        text: "Besides the five built areas, anyone can drop a pin or use GPS to check the modelled depth at any point in Malaysia.",
      },
      {
        title: "Cost engine",
        text: "A form turns the modelled depth into a rough ringgit loss for stock, fittings and closed days. The numbers come from the cost engine, never from the AI.",
      },
      {
        title: "Gemini assistant",
        text: "Gemini answers questions through function calling over the flood data, the cost engine, Google Weather and Google Maps. It also takes voice questions, reads shop-front and stock photos, writes a one-page flood plan and finds grounded flood news.",
      },
    ],
    results: {
      metrics: [
        { value: "3,421", label: "Businesses mapped", note: "Across 5 built areas" },
        { value: "5", label: "Areas built", note: "Selangor, Pahang, Kelantan, Terengganu, Johor" },
        { value: "56", label: "Shah Alam sections scored", note: "Flash flood potential" },
        { value: "2", label: "Languages", note: "Bahasa Melayu and English" },
      ],
      notes: [
        "Built areas: Shah Alam (2,445 businesses, the default), Kuantan, Kota Bharu, Kuala Terengganu and Kota Tinggi town centres.",
        "Shah Alam's record covers 69 past floods from 1992 to 2026, by section.",
        "Deployed on Google Cloud Run during the competition; the code is open source under the MIT licence.",
      ],
    },
    tools: [
      "Python",
      "FastAPI",
      "Gemini",
      "Google Cloud Run",
      "Google Maps Platform",
      "MapLibre",
      "OpenStreetMap",
      "JRC flood maps",
      "Copernicus DEM",
    ],
    role: "Team lead for the MyFlood entry in the AI Builder Cup 2026. The code was written by Putera Mohd Nilam; the original repository is github.com/puteramohammadnilam-cmd/banjir-platform.",
    team: ["Shaqib Shahril", "Fadhli Firdaus", "Putera Mohd Nilam", "Nabil Takiyuddin"],
    tags: ["ML", "Data Engineering"],
    keywords: [
      "flood risk",
      "Malaysia",
      "small business",
      "Gemini",
      "function calling",
      "geospatial",
      "AI Builder Cup 2026",
      "Cloud Run",
    ],
  },
  {
    slug: "sirr-male-fertility",
    code: "CS-07",
    published: "2026-11-21",
    updated: "2026-11-21",
    title: "Sirr: A Private, Bilingual First Step into Male Fertility Care",
    shortTitle: "Sirr male fertility care prototype",
    schemaType: "CreativeWork",
    course: { code: "Future Health Challenge 2026", name: "Challenge 01, Male Reproductive Health" },
    format: "Group",
    formatLabel: "Hackathon entry, team lead",
    date: "November 2026",
    context: { label: "Event", value: "Future Health Digital Innovation Challenge 2026" },
    links: [{ label: "Live demo", href: "https://sirr-demo.jollytree-ef416752.eastus2.azurecontainerapps.io/" }],
    metaTitle: "Sirr Male Fertility Care Prototype | Nabil Takiyuddin",
    metaDescription:
      "Hackathon entry: an English/Arabic web prototype giving men a private first step into fertility care, from check-in to a clinician-approved report.",
    summary:
      "An English/Arabic web prototype that gives men a private way to understand fertility concerns, complete an assessment when suitable and receive a clinician-reviewed report, built for the Future Health Digital Innovation Challenge.",
    highlight: { value: "4", label: "roles in one care workflow" },
    problem: [
      "Male fertility concerns often go unspoken. Men need a private, culturally trusted way to understand what is going on and reach the right assessment, without the first step feeling like a clinic visit.",
      "The challenge (Challenge 01, Male Reproductive Health) asked how to identify male reproductive health risks earlier, reduce barriers to assessment and connect men to appropriate care before infertility is diagnosed.",
    ],
    approach: [
      {
        title: "Private check-in",
        text: "A five-question check-in routes each man to an explained next step. Defined urgent answers bypass booking. It gives no diagnosis and no risk score.",
      },
      {
        title: "Learn and Ask Sirr",
        text: "Visual and short video guides, plus Ask Sirr: scripted educational replies with source links (MedlinePlus, NICHD, NHS, WHO). No LLM, and the chat is not stored.",
      },
      {
        title: "Care workflow",
        text: "Patient, courier, laboratory and clinician views share one assessment journey with sample tracking. A report is held until a clinician approves it.",
      },
      {
        title: "Bilingual and deployed",
        text: "English and Arabic with right-to-left layout on mobile and desktop, served from Azure Container Apps that scale to zero when idle, with versioned revisions for instant rollback.",
      },
    ],
    results: {
      metrics: [
        { value: "4", label: "Workflow roles", note: "Patient, courier, lab, clinician" },
        { value: "2", label: "Languages", note: "English and Arabic (RTL)" },
        { value: "5", label: "Check-in questions", note: "With explained routing" },
        { value: "3", label: "Test suites passing", note: "Automated scenario tests" },
      ],
      notes: [
        "All three scenario suites pass, covering urgent bypass, invalid handoffs, pending-report protection, bilingual replies and chat non-persistence.",
        "The prototype uses synthetic data only: no database, no real sign-in and no AI model. Reviewers choose \"Continue with demo patient\" with no account needed.",
        "The proposed next step is a feasibility pilot with about 30 consenting adults at one site, once clinic, laboratory and courier partners, Arabic review and a secure backend are in place.",
      ],
    },
    tools: [
      "JavaScript",
      "HTML/CSS",
      "Azure Container Apps",
      "Azure Container Registry",
      "nginx",
      "Docker",
    ],
    role: "Team lead for Team Excelsoir, Malaysia. Built the prototype and deployed it on Microsoft Azure.",
    team: ["Nabil Takiyuddin", "Syarmine", "Khairulanwar", "Muntaha", "Syamil"],
    tags: ["Data Engineering"],
    keywords: [
      "male fertility",
      "male reproductive health",
      "digital health",
      "Arabic RTL",
      "care workflow",
      "Azure Container Apps",
      "Future Health Digital Innovation Challenge",
      "hackathon",
    ],
  },
  {
    slug: "auto-ontology-marketing-crm",
    code: "CS-08",
    published: "2026-11-25",
    updated: "2026-11-27",
    title: "Governed Marketing Funnel Metrics on CRM Data with NVIDIA Auto Ontology, Tested for Answer Accuracy",
    shortTitle: "Auto Ontology for marketing and CRM",
    schemaType: "CreativeWork",
    course: { code: "Independent project", name: "Marketing and CRM analytics" },
    format: "Individual",
    formatLabel: "Independent pilot",
    date: "November 2026",
    context: { label: "Setting", value: "Pilot on an anonymized CRM export, repeated on synthetic data" },
    links: [
      { label: "Source code on GitHub", href: "https://github.com/nabiledler92/auto-ontology-marketing-showcase" },
      { label: "Kumo Engine mockup", href: "https://kumo.nabil-takiyuddin.dev" },
    ],
    metaTitle: "Auto Ontology for Marketing and CRM | Nabil Takiyuddin",
    metaDescription:
      "Tested an AI ontology layer on CRM funnel data: the same question asked 8 times per setup went from 3 to 8 correct once the rules moved into database views.",
    summary:
      "A pilot that tests whether shared, governed funnel definitions let marketers ask CRM questions in plain English and get auditable answers. Longer descriptions and a bigger model helped partly; building the rules into database views took the same question from 3 to 8 correct out of 8.",
    highlight: { value: "3 to 8 of 8", label: "correct funnel answers across five test batches" },
    problem: [
      "Marketing funnel numbers often live in pivot sheets, where the word \"leads\" means different things in different tabs, raw lead sources are messy, and nobody can say which version is right.",
      "The question was whether an ontology layer, a shared set of business definitions on top of the CRM data, could give consistent answers to plain-English questions and show the SQL behind each one. The pilot used a CRM export from an anonymous B2B services company that had no data warehouse yet.",
    ],
    approach: [
      {
        title: "Load the CRM data",
        text: "Copied the CRM export (persons, deals, leads, stages) into Postgres as 8 tables. Dropped email and phone columns first, because the tool sends sampled values to hosted models.",
      },
      {
        title: "Let the tool draft the ontology",
        text: "Used NVIDIA Auto Ontology to build business terms, column descriptions and table links automatically, then checked what it had actually built instead of trusting the success message.",
      },
      {
        title: "Write the funnel as SQL metrics",
        text: "Added 10 metrics for leads, qualified leads, SQLs, won deals, won revenue and channel results. Run directly, the SQL reproduced the client's own reference figures exactly.",
      },
      {
        title: "Measure accuracy, not impressions",
        text: "Asked the same funnel question 8 times per setup and scored every run by value against the known-correct answer. A first scoring script matched column names and wrongly failed two correct runs, so I rescored by value.",
      },
      {
        title: "Debug the tool",
        text: "The first compile reported success while 9 model calls had failed. Seven hosted models were tested; the five that responded all rejected the same request field. A small local patch fixed it, and the recompile had no failed calls.",
      },
      {
        title: "Remove choices from the AI",
        text: "Moved the agreed rules into database views (won deals with their won month, deals with the agreed channel group, the monthly funnel) and hid two tables that confused the agent, so the right column was the only one on offer.",
      },
      {
        title: "Rebuild the demo on synthetic data",
        text: "Wrote a seeded generator for a fake Pipedrive-style CRM with the same quirks (messy sources, deals won months after creation, two meanings of \"lead\") and recompiled it, so the work can be shown with no client data.",
      },
    ],
    results: {
      metrics: [
        { value: "8 of 8", label: "Best batch", note: "Rules built into views, 2 confusing tables hidden" },
        { value: "3, 2, 4, 6, 8", label: "Correct per batch of 8", note: "Five setups, same question" },
        { value: "17 of 17", label: "Plain-language set", note: "Real data, one run per question" },
        { value: "59.5 s to 21 s", label: "Median answer time", note: "B4 to B5, 8 runs each" },
      ],
      notes: [
        "Removing choices worked better than adding words. Descriptions and a bigger model gave 4 to 6 of 8; views that build the rules in, plus hiding two confusing tables, gave 8 of 8.",
        "Narrow, single-purpose metrics steered the agent better than long descriptions or one large query, which it ignored. A larger model removed the worst failures (no answer, and SQL made only of typed-in numbers) but still guessed the rules.",
        "The fix carried over: a set of 17 plain-language questions on the real data went from 15 to 17 correct once a person-level channel view was added.",
        "The first build reported success while 9 model calls had failed. A patch of about six lines fixed it; after the rebuild every column was described.",
        "Asked for ad spend, which the data does not contain, the agent said so instead of inventing a number.",
        "A side test of Kumo Engine for lead scoring, on synthetic data, did not beat a simple per-channel rate. The data's only signal was the channel, so this says more about baselines than about Kumo Engine.",
        "Not production-ready: 8 runs per batch and one run per question in the larger sets are small samples, and nothing is certified by a human reviewer yet. Funnel answers still need their SQL read.",
        "Building the layer exposed CRM data-quality issues worth fixing: untagged traffic landing in \"direct\", a qualification flag that barely separates leads, and won dates that look recorded late.",
      ],
    },
    tools: ["Python", "SQL", "PostgreSQL", "Docker", "NVIDIA Auto Ontology", "NVIDIA Nemotron", "Pipedrive data"],
    role: "Independent pilot: data loading, metric definitions, evaluation design and scoring, debugging the tool against a hosted API, and building the synthetic demo.",
    tags: ["BI", "Data Engineering"],
    keywords: [
      "ontology",
      "semantic layer",
      "marketing analytics",
      "CRM",
      "funnel metrics",
      "text-to-SQL",
      "LLM evaluation",
      "NVIDIA Auto Ontology",
    ],
  },
  {
    slug: "mmm-benchmark-meridian-pymc",
    code: "CS-09",
    published: "2026-11-28",
    updated: "2026-12-01",
    title: "Can You Trust a Marketing Mix Model? Benchmarking Meridian and PyMC-Marketing",
    shortTitle: "MMM benchmark: Meridian vs PyMC-Marketing",
    schemaType: "CreativeWork",
    course: { code: "Independent project", name: "Marketing measurement" },
    format: "Individual",
    formatLabel: "Independent study",
    date: "November 2026",
    context: { label: "Setting", value: "Simulated data with known ROIs, plus a real campaign's spend schedule" },
    metaTitle: "MMM Benchmark: Meridian vs PyMC-Marketing | Nabil Takiyuddin",
    metaDescription:
      "Simulation benchmark of Google Meridian and PyMC-Marketing with known ROIs: a tie out of the box, prior bias at low ROI, and 7–9% error with lift tests.",
    summary:
      "A simulation benchmark with known ROIs to compare Google Meridian and PyMC-Marketing fairly, then a feasibility study on a real music-video campaign's spend schedule. The tools tied once given the same lift tests and curve shape; campaign design decided what could be measured.",
    highlight: { value: "6.6% vs 7.0%", label: "ROI error with the same lift tests and curves" },
    problem: [
      "A marketing mix model estimates each channel's ROI, and budgets move on those numbers. But on real data the answer can never be checked, because nobody sees what sales would have been without a channel.",
      "Choosing between two MMM tools, and trusting their ROIs, needs a test where the truth is known. A real music-video campaign across five Southeast Asian markets then raised a second question: could it have been measured at all?",
    ],
    approach: [
      {
        title: "Build a simulator with known ROIs",
        text: "156 weeks of national data for YouTube, TikTok and Meta, with bursty, correlated spend, carryover, diminishing returns and noise. The true ROI of every channel is set on purpose.",
      },
      {
        title: "Fit both tools on the same table",
        text: "Google Meridian and PyMC-Marketing got the same spend, controls and 143-week training split, each with its out-of-the-box priors. Every scenario ran on 5 seeds.",
      },
      {
        title: "Four scenarios, one change at a time",
        text: "ROIs near Meridian's default prior; ROIs far from it (a channel at 0.4); the same noisy lift tests for both tools; then PyMC-Marketing on the same Hill curves as the data.",
      },
      {
        title: "Score against the truth, not the fit",
        text: "ROI error, whether the 90% interval held the truth, whether a money-losing channel was called below break-even, held-out revenue error, R-hat and fit time.",
      },
      {
        title: "Rebuild it in Google Sheets",
        text: "Wrote the same model as plain spreadsheet formulas (adstock, saturation, one LINEST) and scored it on the same datasets, with decay and K guessed, tuned by grid search as Solver would, or set to the truth.",
      },
      {
        title: "Test a real campaign's measurability",
        text: "The real campaign had no streams data and YouTube launched on release day. I simulated streams on top of the real spend schedule to see which channels any MMM could have read, by market and nationally.",
      },
      {
        title: "Write the measurement playbook",
        text: "Collect streams by market, stagger channel starts, hold one market out per flight, vary spend on purpose, and check the planned flighting with the simulation before launch.",
      },
    ],
    results: {
      metrics: [
        { value: "10.2% vs 10.4%", label: "Out-of-the-box ROI error", note: "Meridian vs PyMC-Marketing, a tie" },
        { value: "0.58", label: "Estimate for a true ROI of 0.4", note: "Meridian's default prior; 0.40 with lift tests" },
        { value: "6.6% / 7.0%", label: "Error with lift tests and Hill curves", note: "Lift tests alone: 12.2%" },
        { value: "~5x", label: "Meridian's speed advantage", note: "About 14–17 s vs 60–90 s per fit on CPU" },
      ],
      notes: [
        "Fit doesn't prove ROI: both tools predicted held-out revenue within about 2.5%, yet their ROIs for the same channel differed by up to 25%.",
        "Priors bite when the truth is unusual. With a true ROI of 0.4, Meridian's default prior pulled the estimate up to 0.58, and its range crossed break-even in 4 of 5 runs.",
        "The same noisy lift tests (about 20% error) took Meridian from 19.6% to 6.6% error and PyMC-Marketing from 14.3% to 8.7%. Both beat the lift tests alone (12.2%).",
        "Model choices matter more than the tool: switching PyMC-Marketing from logistic to Hill curves took it from 8.7% to 7.0%, a tie with Meridian.",
        "On the real campaign's flighting, market-level data made TikTok readable within 12% even at a small effect. YouTube, which started on release day, was overstated by 390% to 3,120% by national models.",
        "Every campaign was bought for views and no streams were collected, so impact could not be measured after the fact. The lesson: buy what you want to measure.",
        "A spreadsheet gets the formulas right but not the judgement: tuned, it came within about 3 points of the Bayesian tools on easy data (13.4% error), but on the low-ROI channel it called a money-losing channel profitable in 2 of 5 runs (61.3% error), and its ranges held the truth in 9 of 15 cases at best, against 13 of 15.",
        "For budget decisions, the range mattered more than the point estimate: with default priors a money-losing channel's range crossed break-even, which usually means the budget stays. With lift tests, every run supported cutting it.",
        "Limits: national data only in the benchmark, 5 seeds per scenario, and the simulator uses Meridian's default curve. The feasibility effects are assumptions; the ranking of channels should hold, the exact numbers would not.",
      ],
    },
    tools: ["Python 3.11", "Google Meridian 2.2", "JAX", "PyMC-Marketing 0.19", "NumPyro", "pandas", "uv", "Google Sheets (LINEST)"],
    role: "Independent study: designed the benchmark and the simulator, ran and diagnosed the models, built the spreadsheet version, and wrote the measurement playbook.",
    tags: ["Statistics", "ML"],
    keywords: [
      "marketing mix modeling",
      "MMM",
      "Google Meridian",
      "PyMC-Marketing",
      "Bayesian inference",
      "ROI",
      "lift test",
      "media measurement",
      "Google Sheets",
    ],
  },
  {
    slug: "gtm-lead-tracking",
    code: "CS-10",
    published: "2026-12-08",
    updated: "2026-12-08",
    title: "Lead Tracking with Google Tag Manager: A/B Form Analytics, CRM Attribution and Offline Conversions",
    shortTitle: "GTM lead tracking and offline conversions",
    schemaType: "CreativeWork",
    course: { code: "Client work", name: "Marketing tracking and measurement" },
    format: "Individual",
    formatLabel: "Agency client work, anonymised",
    date: "November–December 2026",
    context: { label: "Setting", value: "B2B manufacturer's website, anonymised for this showcase" },
    links: [{ label: "Source code on GitHub", href: "https://github.com/nabiledler92/gtm-lead-tracking-showcase" }],
    metaTitle: "GTM Lead Tracking and Offline Conversions | Nabil Takiyuddin",
    metaDescription:
      "Anonymised GTM work: A/B form analytics in GA4, UTM and click ID capture into the CRM, and qualified CRM leads sent back to Google Ads as offline conversions.",
    summary:
      "Google Tag Manager work for a B2B website: form-level A/B test analytics in GA4, source capture into the CRM, and qualified CRM leads sent back to Google Ads so bidding can learn from real leads instead of raw form fills.",
    highlight: { value: "5", label: "form events per A/B variant, from view to abandon" },
    problem: [
      "Leads reached the CRM with no source, so paid and organic leads could not be told apart, and the ad platforms optimised on raw form fills, spam included.",
      "A landing-page form A/B test also needed more than \"submitted or not\": where people stopped, how long the form took, and which fields caused errors.",
    ],
    approach: [
      {
        title: "Source capture into the CRM",
        text: "A Custom HTML tag captures UTMs and click IDs (gclid, gbraid, wbraid) on landing, keeps them through the session and writes them into the form's hidden fields, so every CRM lead carries its source, medium, campaign and term.",
      },
      {
        title: "A/B form analytics",
        text: "A listener pushes form view, start, submit (with duration and fields completed), abandon (with the last field touched) and error events, tagged with the test and variant, into GA4 as custom dimensions and metrics. It never blocks a submit or reads field values.",
      },
      {
        title: "Offline conversions from the CRM",
        text: "Enhanced conversions for leads: the submitted email is sent as user-provided data, and qualified CRM leads (spam, test and out-of-scope removed) go back to Google Ads daily through a Sheets and Data Manager import with hashed emails, click IDs and an Order ID for dedupe.",
      },
      {
        title: "Releases as import files",
        text: "Every change ships as a small GTM merge-import built by a script from the live container export, with asserts that check the live state first. A Node test runs the form listener against a fake DOM.",
      },
      {
        title: "Guardrails",
        text: "One blocking trigger stops staging and site copies from sending live conversions. Changes that could add conversions to one variant are held until the A/B test ends.",
      },
    ],
    results: {
      metrics: [
        { value: "5", label: "Form events tracked", note: "View, start, submit, abandon, error" },
        { value: "3", label: "Click IDs kept", note: "gclid, gbraid, wbraid" },
        { value: "1", label: "Staging block", note: "An exception on every tag" },
        { value: "Daily", label: "CRM to Google Ads import", note: "Leads older than 48 hours" },
      ],
      notes: [
        "One Primary conversion per lead: when the CRM import becomes the bidding signal, the website form action moves to Secondary in the same change, or each lead counts twice.",
        "Primary or Secondary does not change matching. Match rate comes from the hashed email and click IDs; Primary only decides whether bidding learns from the conversion.",
        "Data Manager reported \"Tag stopped sending data\" while conversions were still recording. The Ads ID was set up as a Google tag destination on the GA4 tag, so it never loaded on its own; it is now a full Google tag.",
        "Offline imports lag: the last 2–3 days always look light, which is expected.",
        "The showcase repository is anonymised: client, people, domains and every account, container and tag ID are placeholders, and it holds no client data or metrics.",
      ],
    },
    tools: ["Google Tag Manager", "GA4", "Google Ads", "Data Manager", "Google Sheets", "Apps Script", "Pipedrive", "JavaScript", "Python"],
    role: "Designed and built the tracking, the import files and the CRM to Google Ads pipeline, and ran the tests, as MarTech and Analytics Manager at the agency.",
    tags: ["BI", "Data Engineering"],
    keywords: [
      "Google Tag Manager",
      "GA4",
      "A/B testing",
      "form analytics",
      "enhanced conversions for leads",
      "offline conversion import",
      "CRM attribution",
      "Google Ads",
    ],
  },
  {
    slug: "customer-golden-record-mdm-ontology",
    code: "CS-11",
    published: "2026-12-16",
    updated: "2026-12-16",
    title: "Keeping Customer Records Consistent Across CRM, ERP and Marketing with MDM and Ontology Reasoning",
    shortTitle: "Customer golden record with MDM and ontology reasoning",
    schemaType: "Article",
    course: { code: "Independent project", name: "Customer golden record" },
    format: "Individual",
    formatLabel: "Open-source build",
    date: "December 2026",
    context: { label: "Type", value: "Open-source portfolio project" },
    links: [
      {
        label: "Source code",
        href: "https://github.com/nabiledler92/nabil-takiyuddin-portfolio/tree/main/golden-record",
      },
      { label: "Earlier Auto Ontology article", href: "/articles/auto-ontology-marketing-crm" },
    ],
    sourceCode: {
      url: "https://github.com/nabiledler92/nabil-takiyuddin-portfolio/tree/main/golden-record",
      languages: ["Python", "SQL", "SPARQL", "Turtle"],
    },
    diagram: "golden-record",
    video: {
      youtubeId: "sTJVF2dtGe8",
      title: "Customer golden record: MDM + ontology reasoning, explained in 86 seconds",
      uploadDate: "2026-12-16",
      duration: "PT1M26S",
      note: "The project in 86 seconds: the problem, the four steps and the results. Animated with HyperFrames, narrated with an ElevenLabs voice.",
    },
    metaTitle: "Customer Golden Record: MDM + Ontology | Nabil Takiyuddin",
    metaDescription:
      "How I combined master data management, entity resolution and ontology reasoning to build one golden customer record across CRM, ERP and marketing tools.",
    summary:
      "A golden record merges the copies of one customer held in a CRM, an ERP and a marketing platform into one record you can trust. I built one with open-source tools: Splink for matching, an OWL ontology with SHACL rules for parent companies and households, and tested survivorship rules, then synced it to HubSpot. The duplicate rate fell from 33% to 1%.",
    highlight: { value: "1%", label: "duplicate rate, down from 33%" },
    problem: [
      "A company keeps the same customer in three tools. Sales has \"Acme Sdn. Bhd.\" in the CRM, finance bills \"ACME SDN. BHD.\" in the ERP under two registration numbers, and marketing has 11 form fills spelling Acme 7 ways. Nobody can answer how much Acme Group spends, or who in the group opened the last campaign.",
      "The project builds that situation on purpose: 1,942 synthetic rows for 1,299 real customers, with planted traps (renamed companies, stale job titles, hidden parent links, bad emails) and a truth set, so every step can be measured rather than claimed.",
    ],
    approach: [
      {
        title: "Match the records",
        text: "dbt standardises the three exports in DuckDB. Splink 5 clusters them, using names, registration numbers, phones, addresses and email domains, with must-not-link rules for two people with one name at one company.",
      },
      {
        title: "Reason over them",
        text: "A hand-built OWL ontology and SHACL rules, run with pySHACL, infer each company's ultimate parent, households from shared home addresses and key accounts, and flag bad records. HermiT checks the ontology is consistent.",
      },
      {
        title: "Compare two ontologies",
        text: "The same data goes through NVIDIA Auto Ontology on Postgres. Both tracks are scored on one answer key: concept and link coverage, rule accuracy, and 17 questions asked 3 times each.",
      },
      {
        title: "Build the golden record",
        text: "Survivorship rules pick each field's value, and every value records its source and rule. The plan's rules were tested against the truth set, and the data overruled four of them. Conflicts go to a steward queue.",
      },
      {
        title: "Sync it back",
        text: "Companies and contacts are upserted to HubSpot by a unique golden ID, with each contact's employer as primary company and each company under its group's top company. The sync reads before it writes.",
      },
      {
        title: "Measure everything",
        text: "Each phase is scored against the truth set, and the README records what didn't work as well as what did. 111 automated tests cover the pipeline.",
      },
    ],
    results: {
      metrics: [
        { value: "33% → 1%", label: "Duplicate rate", note: "1,942 rows to 1,310 records" },
        { value: "42% → 80%", label: "People linked to a company", note: "78.5% to the right one" },
        { value: "43 → 21", label: "Emailed without consent", note: "Strictest consent wins" },
        { value: "0", label: "Changes on a re-sync", note: "1,310 records in HubSpot" },
      ],
      notes: [
        "Matching: companies 100% precision and recall, people 99.5% precision and 97.3% recall, scored pair by pair.",
        "The data overruled the plan's \"ERP wins legal name\" rule: finance never updates a renamed company's name, so all 8 renamed companies came out stale. The most recent record gets 257 of 258 right, and the steward queue holds all 8.",
        "Ultimate parents are 100% right where the CRM has the parent links, but 45% of those links are missing, so only 119 of 258 can be right. Rules can't invent links the data doesn't have.",
        "Hand-built OWL against NVIDIA Auto Ontology: a tie on parents, households and rule breaks. On the 17 questions, hand-written SPARQL got 18 of 51 answers right in milliseconds; Auto Ontology's chat got 13 of 51 at a 54-second median, with no queries to write.",
        "Limits: the data is synthetic, and build hours weren't logged. Next would be real-time sync, a triple store, and LLM-assisted matching for the hard cases.",
      ],
    },
    tools: [
      "Python",
      "DuckDB",
      "dbt",
      "Splink",
      "OWL 2 RL",
      "SHACL",
      "pySHACL",
      "rdflib",
      "SPARQL",
      "HermiT",
      "PostgreSQL",
      "NVIDIA Auto Ontology",
      "Docker",
      "HubSpot API",
      "pytest",
    ],
    role: "Solo project: designed and built the data generator, matching, both ontology tracks, the golden record, the HubSpot sync and the scoring, with Claude Code as a coding assistant.",
    tags: ["Data Engineering"],
    keywords: [
      "master data management",
      "MDM",
      "golden record",
      "customer 360",
      "entity resolution",
      "ontology reasoning",
      "OWL",
      "SHACL",
      "knowledge graph",
      "survivorship rules",
      "Splink",
      "NVIDIA Auto Ontology",
      "HubSpot",
      "CRM, ERP and marketing",
    ],
    faq: [
      {
        q: "What is the difference between MDM and a knowledge graph?",
        a: "Master data management decides which records are the same customer and which value of each field to trust, and keeps one golden record. A knowledge graph describes how things relate, such as parent companies and households, and lets rules derive new facts. Graph-native MDM products such as Reltio and TopQuadrant, and semantic layers such as Stardog and Timbr, combine the two. This project builds the same pattern with open-source tools.",
      },
      {
        q: "Do you need OWL reasoning for MDM?",
        a: "Not for matching: Splink did that, and neither ontology could. Reasoning earns its place for facts that follow from links, such as a company's ultimate parent through several levels, households from shared addresses, and rule checks like a company that is its own parent. Here, SQL views got the same answers on the same links. The rules' advantage was being explicit and testable, not more accurate.",
      },
      {
        q: "How do you measure data quality improvement?",
        a: "Against a truth set. The synthetic data knows which rows are the same customer and what every field should be. So each step is scored: duplicate rate, match precision and recall, field values right, rule breaks caught, and whether a re-sync changes anything.",
      },
      {
        q: "How does a hand-built OWL ontology compare with NVIDIA Auto Ontology?",
        a: "On the same data and answer key, they tied on parents, households and rule breaks. The hand-built ontology covered every reference concept, but only because it was written for them. Auto Ontology drafted a third of them from one 92-second compile, and its chat answered questions with no query writing, but it needed hand-written views and its inferred joins needed checking.",
      },
    ],
  },
  {
    slug: "gaza-war-research-dashboard",
    code: "CS-12",
    published: "2026-12-28",
    updated: "2026-12-29",
    title: "Mapping the Gaza War: A Research Dashboard That Separates Claims from Records",
    shortTitle: "Gaza war research dashboard",
    schemaType: "CreativeWork",
    course: { code: "Independent research", name: "Gaza war dashboard" },
    format: "Individual",
    formatLabel: "Individual project",
    date: "December 2026",
    context: { label: "Purpose", value: "Research and education" },
    screenshot: {
      image: gazaDashboardSummary,
      alt: "Summary page of the dashboard in Malay: a tilted map of the Gaza Strip with a blue column at each place, the tallest labelled Khan Younis 637, Jabalia 582, Netzarim 375, Gaza City 332 and Rafah 233.",
      caption:
        "The summary page, in Malay. Each column's height is the number of attacks the armed groups reported on Telegram at that place, from 27 October 2023 to 18 February 2026. Dashed columns are posts that name only a city or area. These are unconfirmed claims, not verified events.",
    },
    links: [{ label: "Register to open the dashboard", href: "https://gaza.nabil-takiyuddin.dev/daftar" }],
    metaTitle: "Gaza War Research Dashboard Case Study | Nabil Takiyuddin",
    metaDescription:
      "How I built a research dashboard on the Gaza war from 23,080 public Telegram posts, 145 map layers and published accounts, keeping claims apart from records.",
    summary:
      "An independent research project that brings maps, daily statistics, public Telegram posts and published accounts of the Gaza war into one database and one interactive dashboard. Its main rule is that a claim by either side is shown as a claim, with its source, and is never mixed into confirmed records.",
    highlight: { value: "23,080", label: "public Telegram posts archived" },
    problem: [
      "Information about the Gaza war is scattered across Arabic Telegram channels, map projects, official statements, news reports and books. Each covers part of the picture, and most come from one side. Posts are deleted, dates disagree, and the same event is often reported with different numbers.",
      "I had already been collecting maps and statistics by hand for a study of the war. This project asks how to combine that material with public sources so a general reader can follow events over time, see where each figure comes from, and tell a claim from a record.",
    ],
    approach: [
      {
        title: "Collect public sources",
        text: "Archived posts from ten public Telegram channels, from 1 September 2023 onwards, next to my own spreadsheets, an ArcGIS map and published documents. The scripts only read; they never join groups or post.",
      },
      {
        title: "Turn Arabic text into data",
        text: "Rule-based Arabic parsers pull the date, place, group and type of claim out of each post and keep the link to the original. Claims go through a review list, and any without a decision stay off the dashboard.",
      },
      {
        title: "Keep one master database",
        text: "Everything is loaded into PostgreSQL on Supabase. A compare step shows where the database and the source files differ, and an import stops rather than overwrite edits made in the database.",
      },
      {
        title: "Map it over time",
        text: "145 map layers sit behind a timeline slider. Layers older than 30 days fade, and areas traced from published map images are marked as approximate.",
      },
      {
        title: "Link events and accounts",
        text: "An ontology of 95 entities and 148 relations connects units, places, tactics and ideas from seven documents. Every relation records its source, page and side.",
      },
      {
        title: "Protect people and access",
        text: "Names of the dead and of people accused in posts are left out. The dashboard sits behind a login, with two-step login for the administrator.",
      },
    ],
    results: {
      metrics: [
        { value: "23,080", label: "Posts archived", note: "10 public channels" },
        { value: "145", label: "Map layers", note: "2,788 map features" },
        { value: "148", label: "Sourced relations", note: "95 entities, 7 documents" },
        { value: "3 of 9", label: "Accounts fully matched", note: "The other 6 matched in part" },
      ],
      notes: [
        "The result is an interactive dashboard in Malay: a summary page and ten chapters covering the battlefield, both sides' forces, tunnels, losses, internal security, first-person accounts, the ontology, an urban warfare model and an assessment.",
        "Nine events described in fighters' books or a soldier's diary were checked against records of Israeli military deaths. All nine matched on date and place, but only three matched in full. The other six differed on details such as numbers, ranks or how the attack happened.",
        "Claims taken from Telegram are shown apart from the main totals, because a post by an armed group is evidence that a claim was made, not that it is true.",
        "Limits: most of the Telegram material comes from one side, coverage is uneven after January 2025, and many places are known only by town. Civilian harm is far larger than this study's military focus shows, and it is not measured here.",
        "The dashboard is in Malay and open to anyone who registers for a free account with Google or a verified email address.",
      ],
    },
    tools: [
      "Python",
      "PostgreSQL",
      "Supabase",
      "Telethon",
      "Arabic text parsing",
      "GeoJSON",
      "ArcGIS",
      "Leaflet",
      "Chart.js",
      "Ontology modelling",
      "Lanchester models",
      "JavaScript",
      "Vercel",
    ],
    role: "Solo project: collected the original maps and statistics, set the research questions and the rules for sources, and designed and built the data pipeline, database, dashboard and login, with Claude Code as a coding assistant.",
    tags: ["Data Engineering", "BI", "Statistics"],
    keywords: [
      "Gaza war research",
      "conflict data",
      "open-source intelligence",
      "OSINT",
      "Telegram data analysis",
      "Arabic text processing",
      "conflict mapping",
      "ontology",
      "source verification",
      "urban warfare model",
      "Supabase",
      "Leaflet",
    ],
    faq: [
      {
        q: "What is this project for?",
        a: "Research and education. It documents how public information about the war can be collected, compared and shown with its sources. It is not operational information, and including a claim or a source does not mean endorsing it.",
      },
      {
        q: "How are claims kept apart from confirmed figures?",
        a: "Each claim keeps a link to the post it came from. Claims are reviewed before they appear, labelled as claims, and never added to the study's main totals. Where a record exists, the two are shown side by side, including where they disagree.",
      },
      {
        q: "Does it identify individuals?",
        a: "The project copies leave out the names of people killed and of private people accused in posts. Publicly known leaders appear only where a group is known by their name.",
      },
    ],
  },
];

export function getCaseStudy(slug: string): CaseStudy | undefined {
  return caseStudies.find((c) => c.slug === slug);
}

export type MiniProject = {
  id: string;
  title: string;
  course: string;
  format: "Individual" | "Group" | "Group (team lead)";
  summary: string;
  /** Optional headline result. */
  result?: string;
  tools: string[];
  tags: ProjectTag[];
};

export const moreProjects: MiniProject[] = [
  {
    id: "churn-propensity",
    title: "Customer churn propensity analysis",
    course: "DSC721 Enterprise Data Analytics",
    format: "Individual",
    summary:
      "Churn propensity modelling for an e-commerce case, following the CRISP-DM process in KNIME with a Random Forest model.",
    tools: ["KNIME", "CRISP-DM", "Random Forest"],
    tags: ["ML"],
  },
  {
    id: "mr-diy-campaign-response",
    title: "Mr DIY campaign-response model",
    course: "DSC721 Enterprise Data Analytics",
    format: "Individual",
    summary:
      "A campaign-response model for a customer-acquisition sales package, comparing Random Forest, XGBoost and one other model in KNIME.",
    tools: ["KNIME", "Random Forest", "XGBoost"],
    tags: ["ML"],
  },
  {
    id: "air-quality-classification",
    title: "Air quality classification",
    course: "STA761 Statistical Data Mining",
    format: "Individual",
    summary:
      "Classified air quality in KNIME using SMOTE with Decision Tree, Random Forest, SVM and XGBoost. XGBoost was judged the most realistic model.",
    result: "XGBoost 74.7%",
    tools: ["KNIME", "SMOTE", "XGBoost", "SVM"],
    tags: ["ML", "Statistics"],
  },
  {
    id: "tb-incidence-regression",
    title: "TB incidence regression for Malaysia",
    course: "STA768 Advanced Time Series",
    format: "Group",
    summary:
      "A lagged regression on the determinants of tuberculosis incidence in Malaysia, 2000–2019, using WHO and World Bank data in R.",
    result: "Adjusted R² 0.934",
    tools: ["R", "tidyverse", "psych"],
    tags: ["Statistics"],
  },
  {
    id: "hr-attrition",
    title: "HR employee attrition analysis",
    course: "STA705 Statistical Computing",
    format: "Group",
    summary:
      "Cleaned an HR dataset (missing values, outliers) and ran regression on the drivers of employee attrition in R.",
    tools: ["R"],
    tags: ["Statistics"],
  },
  {
    id: "supermarket-inventory-model",
    title: "Supermarket inventory data model",
    course: "CSC787 Advanced Data Organization",
    format: "Group (team lead)",
    summary:
      "A stock-inventory data model and visualisation for a supermarket manager, with an inventory restock schedule. Led the team.",
    tools: ["Power BI", "Tableau", "MySQL", "Lucidchart"],
    tags: ["BI", "Data Engineering"],
  },
  {
    id: "ecommerce-review-sentiment",
    title: "Women's e-commerce review sentiment",
    course: "DSC766 Text Analytics",
    format: "Individual",
    summary:
      "Multi-class sentiment analysis of women's e-commerce reviews in Python and Orange. Logistic Regression performed best.",
    result: "Logistic Regression 77.7–79.0%",
    tools: ["Python", "Orange"],
    tags: ["ML"],
  },
  {
    id: "sigma-grocer-dashboard",
    title: "Sigma Grocer BI dashboard",
    course: "CSC788 Data Visualization",
    format: "Individual",
    summary:
      "A business-intelligence dashboard for Sigma Grocer Sdn Bhd, built with Looker Studio and Vercel.",
    tools: ["Looker Studio", "Vercel"],
    tags: ["BI"],
  },
  {
    id: "fmcg-esg-analysis",
    title: "FMCG plastic-packaging ESG analysis",
    course: "CSC788 Data Visualization",
    format: "Group",
    summary:
      "An analysis of FMCG plastic-packaging ESG commitments. Wrote the technique justification and coordinated the group submission.",
    tools: ["Orange"],
    tags: ["BI"],
  },
  {
    id: "hybrid-woa",
    title: "Hybrid Whale Optimization Algorithm",
    course: "ISC747 Optimization with Nature-Inspired Computing",
    format: "Individual",
    summary:
      "A term paper on a hybrid metaheuristic that combines the Whale Optimization Algorithm (WOA) with Ant Colony Optimization (ACO).",
    tools: ["WOA", "ACO"],
    tags: ["Optimisation"],
  },
];
