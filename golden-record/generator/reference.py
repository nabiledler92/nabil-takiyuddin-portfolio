"""Small hand-kept lists with a Malaysian flavour.

Faker's en_MS locale gives realistic street names, but its person names,
phone numbers and company names are American, and its postcodes don't match
their state. So names, companies, phones and Klang Valley places live here.
"""

# --- People ------------------------------------------------------------------
MALAY_MALE = [
    "Muhammad Hafiz", "Muhammad Aiman", "Muhammad Firdaus", "Ahmad Faizal",
    "Mohamad Rizal", "Muhammad Syafiq", "Amirul Hakim", "Khairul Anuar",
    "Muhammad Danial", "Azlan", "Faris", "Hakimi", "Mohamad Zulkifli",
    "Nazrul", "Shahrul Nizam", "Muhammad Ikhwan", "Hairul", "Syazwan",
]
MALAY_FEMALE = [
    "Nur Aisyah", "Nurul Izzah", "Siti Nurhaliza", "Nur Syafiqah", "Farah Nadia",
    "Nor Azlina", "Siti Aminah", "Nurul Huda", "Aina Sofea", "Nur Amalina",
    "Siti Khadijah", "Intan Suraya", "Nur Fatihah", "Zarina", "Haslinda",
]
MALAY_FATHER = [
    "Ahmad", "Ismail", "Abdullah", "Hassan", "Ibrahim", "Osman", "Yusof",
    "Mohd Salleh", "Abdul Rahman", "Razak", "Kamarudin", "Hamzah", "Zainal",
    "Abu Bakar", "Sulaiman", "Mansor",
]
CHINESE_SURNAME = ["Tan", "Lim", "Lee", "Wong", "Ng", "Chan", "Ong", "Teh", "Chong", "Goh", "Yap", "Lau", "Khoo", "Cheah"]
CHINESE_GIVEN = [
    "Wei Ming", "Mei Ling", "Kok Wai", "Siew Lan", "Chee Keong", "Hui Min",
    "Jia Hui", "Boon Hock", "Li Ying", "Kah Seng", "Pei Shan", "Yong Sheng",
    "Xin Yi", "Choon Hong",
]
CHINESE_ENGLISH_MALE = ["Jason", "Kelvin", "Alvin", "Daniel", "Eric", "Marcus", "Ryan", "Vincent"]
CHINESE_ENGLISH_FEMALE = ["Michelle", "Grace", "Joanne", "Rachel", "Vivian", "Karen", "Elaine", "Cheryl"]
INDIAN_MALE = ["Suresh", "Rajesh", "Kumar", "Arvind", "Ganesh", "Prakash", "Vijay", "Sanjay", "Ravi", "Thinesh"]
INDIAN_FEMALE = ["Priya", "Kavitha", "Shalini", "Deepa", "Anitha", "Revathi", "Sangeetha", "Malar"]
INDIAN_FATHER = ["Ramasamy", "Krishnan", "Subramaniam", "Muniandy", "Rajendran", "Govindasamy", "Arumugam", "Nadarajah"]

# How people shorten or respell names when they type them.
NAME_VARIANTS = {
    "Muhammad": ["Mohd", "Muhd", "Mohamad", "Mohammad", "M."],
    "Mohamad": ["Mohd", "Muhammad", "Mohammad"],
    "Nur": ["Nor", "Noor", "Nurul"],
    "Nurul": ["Nur", "Nurul"],
    "Siti": ["St."],
    "Abdul": ["Abd", "Ab."],
    "Mohd": ["Muhammad", "Mohamad"],
}

# --- Companies ----------------------------------------------------------------
# Brand roots combine into group names such as "Sinar Delima" or "Hock Seng".
# Names are made up; any match with a real company is a coincidence.
BRAND_ROOTS = [
    (  # Malay-style
        ["Sinar", "Puncak", "Seri", "Bayu", "Cahaya", "Teratai", "Gemilang", "Wira",
         "Lestari", "Megah", "Nusa", "Tiara", "Harmoni", "Bintang", "Damai"],
        ["Delima", "Cempaka", "Permata", "Mutiara", "Kencana", "Saujana", "Jaya",
         "Indah", "Murni", "Utama", "Perdana", "Bestari"],
    ),
    (  # Chinese-style
        ["Hock", "Kim", "Soon", "Yew", "Lian", "Ban", "Chin", "Hup"],
        ["Seng", "Huat", "Heng", "Hin", "Leong", "Fatt", "Loong", "Kee"],
    ),
]
INDUSTRIES = [
    ("Logistics", "Transportation & Logistics"),
    ("Engineering", "Engineering"),
    ("Trading", "Wholesale"),
    ("Properties", "Real Estate"),
    ("Manufacturing", "Manufacturing"),
    ("Technologies", "Technology"),
    ("Foods", "Food & Beverage"),
    ("Plastics", "Manufacturing"),
    ("Services", "Business Services"),
    ("Retail", "Retail"),
    ("Construction", "Construction"),
    ("Healthcare", "Healthcare"),
]
# Words a renamed company moves to ("Bayu Trading" -> "Bayu Global").
RENAME_WORDS = ["Global", "Solutions", "Ventures", "Industries", "Resources", "Integrated"]

# --- Places (Klang Valley only) ----------------------------------------------
# (city, state, postcodes that really belong to that city)
CITIES = [
    ("Kuala Lumpur", "WP Kuala Lumpur", ["50450", "50490", "55100", "56000", "59200", "52100", "50250"]),
    ("Petaling Jaya", "Selangor", ["46000", "46050", "46200", "47301", "47800", "47810"]),
    ("Shah Alam", "Selangor", ["40000", "40100", "40150", "40400", "40460"]),
    ("Subang Jaya", "Selangor", ["47500", "47600", "47620"]),
    ("Puchong", "Selangor", ["47100", "47160", "47130"]),
    ("Klang", "Selangor", ["41000", "41050", "41200", "41300"]),
    ("Cyberjaya", "Selangor", ["63000"]),
    ("Kajang", "Selangor", ["43000"]),
    ("Seri Kembangan", "Selangor", ["43300"]),
    ("Ampang", "Selangor", ["68000"]),
    ("Rawang", "Selangor", ["48000"]),
    ("Bangi", "Selangor", ["43650"]),
]
# SAP-style region codes for the ERP export.
SAP_REGION = {"Selangor": "10", "WP Kuala Lumpur": "14"}

HOUSING_AREAS = ["Taman Megah", "Taman Tun Dr Ismail", "SS 2", "USJ 4", "Bandar Utama",
                 "Taman Desa", "Setia Alam", "Bandar Kinrara", "Taman Melawati", "Kota Damansara"]
BUSINESS_AREAS = ["Taman Perindustrian", "Kawasan Perindustrian", "Seksyen 13", "Bandar Sunway",
                  "Mutiara Damansara", "Glenmarie", "Bukit Jalil", "Jalan Ampang", "Bangsar South"]

# --- Work ----------------------------------------------------------------------
JOB_TITLES = [
    "Managing Director", "Chief Financial Officer", "Finance Manager", "Finance Executive",
    "Procurement Manager", "Purchasing Executive", "Head of Marketing", "Marketing Executive",
    "IT Manager", "Operations Manager", "Operations Executive", "Sales Director",
    "Account Executive", "HR Manager", "Senior Engineer", "General Manager",
]
# Promotions that make a CRM title stale: old -> current.
PROMOTIONS = {
    "Finance Executive": "Finance Manager",
    "Purchasing Executive": "Procurement Manager",
    "Marketing Executive": "Head of Marketing",
    "Operations Executive": "Operations Manager",
    "Account Executive": "Sales Director",
    "Finance Manager": "Chief Financial Officer",
    "Operations Manager": "General Manager",
}
CRM_REPS = ["Aida Rahman", "Brandon Lim", "Chandran Pillai", "Dayang Zaleha", "Edwin Tan", "Fiona Yeoh"]
PERSONAL_EMAIL_DOMAINS = ["gmail.com", "yahoo.com", "hotmail.com"]
FORMS = ["Webinar sign-up", "Brochure download", "Contact us", "Trade show scan", "Newsletter"]
