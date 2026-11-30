"""
Discover verified student & campus opportunities:
- 100% Genuine Official Government Pathways (Australia Skills in Demand, New Zealand Health, Germany Chancenkarte, Japan SSW & MEXT, Korea GKS, Turkiye Burslari)
- Free Professional Certificates (Google, Harvard, MIT, Microsoft, IBM)
- High-Impact AI Study & Research Tools (NotebookLM, Connected Papers, Scite, Gamma, Phind)
- Dedicated Academic Research Guides (Literature Reviews, Reference Managers, Statistical AI, Paper Discovery)
- Verified Global Scholarships & Internships (Fully Funded)
"""

import logging
import feedparser
import requests
from dataclasses import dataclass
from typing import List, Optional

logger = logging.getLogger("campus_fb_page")

# Curated, 100% genuine feeds & resources for students
FEEDS = [
    {
        "name": "Opportunity Desk Scholarships",
        "url": "https://opportunitydesk.org/category/scholarships/feed/",
        "category": "scholarship"
    },
    {
        "name": "Opportunity Desk Fellowships",
        "url": "https://opportunitydesk.org/category/fellowships/feed/",
        "category": "fellowship"
    },
    {
        "name": "Class Central News",
        "url": "https://www.classcentral.com/report/feed/",
        "category": "free_courses"
    },
    {
        "name": "FreeCodeCamp News",
        "url": "https://www.freecodecamp.org/news/rss/",
        "category": "coding_study"
    },
    {
        "name": "Open Culture Education",
        "url": "https://www.openculture.com/feed",
        "category": "languages_study"
    }
]

# Evergreen, 100% Verified Practical Student Guides curated for Sri Lankan undergraduates, A/L students & Job Seekers
CURATED_STUDENT_GUIDES = [
    # --- 100% GENUINE OFFICIAL GOVERNMENT WORK & STUDY PATHWAYS ---
    {
        "title": "Agency වලට සල්ලි දෙන්නේ නැතුව New Zealand රජයේ සෞඛ්‍ය රැකියා වලට Direct Apply කරන හැටි",
        "url": "https://www.healthnz.govt.nz/careers/international",
        "summary": "Health New Zealand (Te Whatu Ora) කියන්නේ නවසීලන්ත රජයේ නිල සෞඛ්‍ය ආයතනයයි. "
                 "ලංකාවේ Nursing, Medical, Physiotherapy, Lab Technology ඇතුළු සෞඛ්‍ය වෘත්තිකයන්ට නවසීලන්ත රජය මඟින් සෘජුවම Visa Sponsorship ලබාදී බඳවාගනු ලබයි. "
                 "මෙහි ඇති වැදගත්ම දේ: නවසීලන්ත රජය කිසිදු බඳවාගැනීමේ ගාස්තුවක් හෝ මුදලක් කිසිවෙකුගෙන් අය නොකරයි! "
                 "සුදුසුකම්: අදාළ සෞඛ්‍ය උපාධිය/ඩිප්ලෝමාව, ලියාපදිංචිය, සේවා පළපුරුද්ද සහ English (IELTS/OET) අවශ්‍ය වේ. "
                 "Apply කරන ආකාරය: healthnz.govt.nz/careers/international වෙත ගොස් නිල vacancy එක තෝරා CV එක upload කරන්න.",
        "source_name": "Health New Zealand (Govt)",
        "category": "foreign_pathways",
        "image_url": "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=1080"
    },
    {
        "title": "ඕස්ට්‍රේලියාවේ Employer Sponsored Jobs (Subclass 482) රජයේ නිල වෙබ් අඩවියෙන් සොයන හැටි",
        "url": "https://www.workforceaustralia.gov.au/",
        "summary": "ඕස්ට්‍රේලියානු රජයේ නිල Workforce Australia සහ Home Affairs (immi.homeaffairs.gov.au) ද්වාරය හරහා Skills in Demand Visa (Subclass 482) සඳහා විදේශීය අයදුම්කරුවන්ට Sponsorship ලබාදෙන රැකියා සෙවීමේ සත්‍ය ක්‍රමවේදය. "
                 "ඉල්ලුම ඇති ක්ෂේත්‍ර: IT / Software, Construction, Engineering, Skilled Trades සහ Healthcare. "
                 "සෙවිය යුතු නිල Keywords: 'Visa Sponsorship', 'Subclass 482', 'Employer Sponsored'. "
                 "අවවාදයයි: කිසිදු තැරැව්කරුවෙකුට මුදල් නොගෙවා Workforce Australia හෝ SEEK Australia හරහා සෘජුවම Employers ලා සමඟ සම්බන්ධ වන්න.",
        "source_name": "Australian Government",
        "category": "foreign_pathways",
        "image_url": "https://images.unsplash.com/photo-1506973035872-a4ec16b8e8d9?w=1080"
    },
    {
        "title": "ජර්මනියට ගිහින් Job එකක් හොයාගන්න රජයෙන් දෙන Germany Chancenkarte (Opportunity Card) නිල ක්‍රමය",
        "url": "https://www.make-it-in-germany.com/en/visa-residence/types/job-search-opportunity-card",
        "summary": "ජර්මානු රජයේ 'Make it in Germany' නිල portal එක මඟින් හඳුන්වා දුන් Chancenkarte හරහා ලංකාවේ උපාධිධාරීන්ට සහ NVQ/වෘත්තීය සුදුසුකම් ලාභීන්ට වසරක කාලයක් රැකියා සෙවීම සඳහා ජර්මනියට යාමට අවස්ථාව ලැබේ. "
                 "සුදුසුකම් ලකුණු ක්‍රමය (Points System): Degree/Diploma, වයස, පළපුරුද්ද සහ English (B2) හෝ German (A1) අනුව ලකුණු 6ක් සම්පූර්ණ කරගත යුතුය. "
                 "එහි සිටින අතරතුර සතියකට පැය 20ක් Part-time වැඩ කිරීමටද නීත්‍යානුකූලව අවසර ලැබේ. "
                 "Self-Check එක කරගන්න make-it-in-germany.com වෙත පිවිසෙන්න.",
        "source_name": "German Federal Government",
        "category": "foreign_pathways",
        "image_url": "https://images.unsplash.com/photo-1467269204594-9661b134dd2b?w=1080"
    },
    {
        "title": "ජපානයේ ඉහළ වැටුප් සහිත රැකියා සඳහා ජපන් රජයේ නිල SSW (Specified Skilled Worker) මාර්ගය",
        "url": "https://www.ssw.go.jp/en/",
        "summary": "ජපන් රජයේ විදේශ කටයුතු අමාත්‍යාංශය (MOFA) සහ ආගමන සේවා ඒජන්සිය (ISA) මඟින් Nursing Care, Agriculture, Food Service, Construction සහ IT ක්ෂේත්‍ර 12ක් සඳහා ශ්‍රමිකයන් බඳවාගන්නා නිල SSW ක්‍රමය. "
                 "සුදුසුකම්: ජපන් භාෂාව (JLPT N4 හෝ JFT-Basic) සහ අදාළ ක්ෂේත්‍රයේ Skills Test එක සමත් වීම පමණක් ප්‍රමාණවත්ය. "
                 "ශ්‍රී ලංකා විදේශ සේවා නියුක්ති කාර්යාංශය (SLBFE) සහ ssw.go.jp හරහා නිල විභාග සහ පුරප්පාඩු සඳහා සෘජුවම අයදුම් කළ හැකිය.",
        "source_name": "Japan Immigration Agency (MOFA)",
        "category": "foreign_pathways",
        "image_url": "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?w=1080"
    },
    {
        "title": "ජපන් රජයෙන් සම්පූර්ණ වියදම් දරන MEXT Japanese Government Scholarship 2026/2027",
        "url": "https://www.studyinjapan.go.jp/en/planning/scholarship/mextscholarships/",
        "summary": "A/L සමත් අයට Undergraduate සඳහාත්, Degree අවසන් කළ අයට Masters & PhD සඳහාත් ජපානයේ විශ්වවිද්‍යාලයක සම්පූර්ණයෙන්ම නොමිලේ (100% Tuition Free + Monthly Allowance + Return Air Ticket) ඉගෙනුම ලැබීමට දෙන ලොව අංක 1 ශිෂ්‍යත්වයයි. "
                 "අයදුම් කිරීම ශ්‍රී ලංකාවේ ජපන් තානාපති කාර්යාලය (Embassy Recommendation) හෝ උසස් අධ්‍යාපන අමාත්‍යාංශය (mohe.gov.lk) හරහා සිදුකෙරේ. "
                 "කිසිදු agency එකකට මුදල් ගෙවීම අවශ්‍ය නොවේ.",
        "source_name": "Ministry of Education Japan (MEXT)",
        "category": "scholarship",
        "image_url": "https://images.unsplash.com/photo-1528164344705-475426879c0d?w=1080"
    },
    {
        "title": "දකුණු කොරියානු රජයෙන් දෙන 100% Fully Funded GKS (Global Korea Scholarship) අවස්ථාව",
        "url": "https://www.studyinkorea.go.kr/",
        "summary": "දකුණු කොරියානු අධ්‍යාපන අමාත්‍යාංශයේ NIIED ආයතනය මඟින් ලාංකික සිසුන්ට Bachelor's, Master's සහ PhD සඳහා පූර්ණ ශිෂ්‍යත්ව ලබාදෙන නිල වැඩසටහන. "
                 "ලැබෙන පහසුකම්: සම්පූර්ණ විශ්වවිද්‍යාල ගාස්තු, මාසික ජීවන වියදම් දීමනාව, ගුවන් ටිකට්පත් සහ වසරක කොරියානු භාෂා පුහුණුව නොමිලේ. "
                 "කොරියානු තානාපති කාර්යාලය (Embassy Track) හෝ University Track හරහා studyinkorea.go.kr වෙතින් අයදුම් කළ හැකිය.",
        "source_name": "Korean Ministry of Education (NIIED)",
        "category": "scholarship",
        "image_url": "https://images.unsplash.com/photo-1538485399081-7191377e8241?w=1080"
    },
    {
        "title": "තුර්කි රජයේ නිල Türkiye Bursları සම්පූර්ණ අරමුදල් සහිත ශිෂ්‍යත්ව වැඩසටහන",
        "url": "https://www.turkiyeburslari.gov.tr/",
        "summary": "තුර්කි රජය මඟින් පිරිනමන ලොව විශාලතම පූර්ණ ශිෂ්‍යත්ව වැඩසටහනකි. Undergraduate, Masters සහ PhD මට්ටම් සඳහා විදේශීය සිසුන් දහස් ගණනක් බඳවාගනු ලබයි. "
                 "ලැබෙන වරප්‍රසාද: නොමිලේ විශ්වවිද්‍යාල අධ්‍යාපනය, නවාතැන් පහසුකම් (Free Accommodation), මාසික දීමනාව, සෞඛ්‍ය රක්ෂණය සහ ගුවන් ගමන් වියදම්. "
                 "කිසිදු අයදුම් ගාස්තුවක් නොමැත (100% Free Application).",
        "source_name": "Government of Türkiye",
        "category": "scholarship",
        "image_url": "https://images.unsplash.com/photo-1524231757912-21f4fe3a7200?w=1080"
    },

    # --- SPECIALIZED ACADEMIC RESEARCH GUIDES (FOR FYP, MASTERS & PHD STUDENTS) ---
    {
        "title": "Research Literature Review එක පැය ගාණකින් ඉවර කරන Elicit AI සුපිරි මැජික් එක",
        "url": "https://elicit.com/",
        "summary": "University Degree, Masters හෝ PhD Research කරන අයට Literature Review එකක් කිරීමේදී පැය ගණන් Papers සිය ගණනක් කියවීමේ වෙහෙස නැති කරන ප්‍රබලම Academic Research AI Assistant එකකි. "
                 "මෙහි ඇති විශේෂතා: 1) ඕනෑම Research Question එකක් ඇසූ විට අදාළ Top 10 Research Papers සාරාංශ කර එකම Table එකක (Paper Title, Authors, Methodology, Results) සංසන්දනාත්මකව ලබාදීම. "
                 "2) සෑම තොරතුරකටම Paper එකේ නියම page number සහ sentence-level citation ලබාදීම නිසා Literature Review එක 10x වේගවත් වීම. "
                 "භාවිතා කරන ආකාරය: elicit.com වෙත ගොස් නොමිලේ sign up වී 'Analyze Research Papers' හෝ 'Find Papers' තෝරා ඔබේ පර්යේෂණ මාතෘකාව ලබාදෙන්න.",
        "source_name": "Elicit Research AI",
        "category": "academic_research",
        "image_url": "https://images.unsplash.com/photo-1456513080510-7bf3a84b82f8?w=1080"
    },
    {
        "title": "Research Paper එකක් කියවන්නේ නැතුව Summarize කරන ChatPDF & SciSpace රහස",
        "url": "https://typeset.io/",
        "summary": "පිටු 30-40 ක සංකීර්ණ Academic Research Paper එකක් කියවා තේරුම් ගැනීමට අපහසු වූ විට Paper එක upload කර එය සමඟ කෙලින්ම Chat කර කරුණු වටහාගත හැකි ලොව අංක 1 පර්යේෂණ මෙවලමකි. "
                 "මෙහි ඇති විශේෂතා: 1) Paper එකේ ඇති සංකීර්ණ Tables, Mathematical Equations සහ Graphs highlight කර 'Explain this' ක්ලික් කළ විට සරල සිංහලෙන් හෝ ඉංග්‍රීසියෙන් පැහැදිලි කරදීම. "
                 "2) 'What are the main limitations?' හෝ 'What methodology did they use?' ලෙස ඇසූ සැනින් ක්ෂණික සාරාංශ ලබාදීම. "
                 "භාවිතා කරන ආකාරය: typeset.io (SciSpace) වෙත ගොස් PDF එක upload කර ඔබට අවශ්‍ය ඕනෑම ප්‍රශ්නයක් අසන්න.",
        "source_name": "SciSpace (Typeset)",
        "category": "academic_research",
        "image_url": "https://images.unsplash.com/photo-1532094349884-543bc11b234d?w=1080"
    },
    {
        "title": "Reference ලියන කරදරය සදහටම ඉවර කරන Zotero & Mendeley Reference Manager Guide එක",
        "url": "https://www.zotero.org/",
        "summary": "Campus Assignments, Final Year Projects (FYP) හෝ Journal Publications සඳහා References සහ Citations අතින් ලියමින් කාලය නාස්ති නොකර ස්වයංක්‍රීයව Word Document එකට එකතු කරන 100% නොමිලේ දෙන software එකකි. "
                 "මෙහි ඇති විශේෂතා: 1) Chrome Browser එකෙන් එක ක්ලික් එකකින් ඕනෑම Research Paper එකක PDF සහ citation විස්තර Zotero එකට save කරගත හැකිවීම. "
                 "2) Microsoft Word හෝ Google Docs වල ලියන ගමන් IEEE, APA, Harvard ආදී ලොව ඕනෑම reference style එකකට එක තත්පරයෙන් Reference List එක ස්වයංක්‍රීයව ජනනය කිරීම. "
                 "භාවිතා කරන ආකාරය: zotero.org වෙතින් Software එක සහ Chrome Extension එක නොමිලේ download කර install කරගන්න.",
        "source_name": "Zotero Research Hub",
        "category": "academic_research",
        "image_url": "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=1080"
    },
    {
        "title": "Research Paper එකක් Publish කරන්න නියම Scopus & SCI Journals හොයාගන්නා හැටි",
        "url": "https://journalfinder.elsevier.com/",
        "summary": "තමන් ලියූ Research Paper එක පළකිරීමට (Publish කිරීමට) සුදුසුම ජාත්‍යන්තර මට්ටමේ Scopus සහ Web of Science indexed නිල academic journals නොමිලේම සොයාගත හැකි ක්‍රමය. "
                 "මෙහි ඇති විශේෂතා: 1) Elsevier JournalFinder සහ Springer Journal Suggester වෙත ඔබගේ Paper එකේ Title සහ Abstract එක දුන් විට, ඒ හා 100% ගැළපෙන Journal ලැයිස්තුව, Acceptance Rate සහ Review Speed සමඟ පෙන්වීම. "
                 "2) ව්‍යාජ (Predatory) සඟරා වලට හසු නොවී පිළිගත් Scopus Q1/Q2 සඟරා වල නොමිලේ (No APC) පත්‍රිකා පළකිරීමට මගපෙන්වීම.",
        "source_name": "Elsevier JournalFinder",
        "category": "academic_research",
        "image_url": "https://images.unsplash.com/photo-1507842229451-7f01be8610ce?w=1080"
    },
    {
        "title": "Scientific Research Data විශ්ලේෂණයට නොමිලේ පාවිච්චි කරන Julius AI & R Studio Guide එක",
        "url": "https://julius.ai/",
        "summary": "Research Data Analysis, Survey Results සහ Statistical Modeling සඳහා Python හෝ R code නොලියා සාමාන්‍ය වචන වලින් උපදෙස් දී Graphs, Histograms සහ Regression Analysis කරගත හැකි AI Data Analyst මෙවලමකි. "
                 "මෙහි ඇති විශේෂතා: 1) Excel (.csv හෝ .xlsx) ගොනුවක් upload කර 'Find correlations and create a scatter plot' කී විට විනාඩියෙන් publication-ready visual charts සාදා දීම. "
                 "2) SPSS වල පැය ගණන් ගන්නා Statistical Tests (T-test, ANOVA, Chi-Square) පහසුවෙන්ම කරගත හැකිවීම.",
        "source_name": "Julius AI Data Science",
        "category": "academic_research",
        "image_url": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=1080"
    },

    # --- HIGH VALUE AI STUDY TOOLS (DEEP GUIDES) ---
    {
        "title": "A/L & Campus Notes විනාඩියෙන් Audio Podcast එකක් කරන Google NotebookLM AI රහස",
        "url": "https://notebooklm.google.com/",
        "summary": "Google NotebookLM කියන්නේ සිසුන්ට තමන්ගේම PDF, Lecture Slides හෝ Past Papers upload කරලා සම්පූර්ණ විෂය නිර්දේශය AI මඟින් analyze කරගත හැකි නොමිලේ දෙන tool එකකි. "
                 "මෙහි ඇති ප්‍රධාන වාසි: 1) Audio Overview මඟින් ඕනෑම ලොකු note එකක් මිනිත්තු කිහිපයකින් සිංහලෙන් හෝ ඉංග්‍රීසියෙන් ආකර්ෂණීය දෙදෙනෙකු කතා කරන podcast එකක් බවට පත්කිරීම. "
                 "2) තමන් upload කළ සටහන් වලින් පමණක් (No hallucinations) නිවැරදි citations සහිතව කෙටි සටහන්, Study Guides සහ Mock Exam Questions සාදා දීම. "
                 "භාවිතා කරන ආකාරය: notebooklm.google.com වෙත ගොස් Google ගිණුමෙන් log වී '+ New Notebook' සාදා ඔබේ PDF හෝ සටහන් upload කර 'Generate Audio' හෝ chat එකෙන් ප්‍රශ්න අසන්න.",
        "source_name": "Google Labs",
        "category": "student_hacks",
        "image_url": "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=1080"
    },
    {
        "title": "Assignment & FYP වලට Research Papers 100ක් එක තැනින් හොයන Connected Papers සුපිරි Tool එක",
        "url": "https://www.connectedpapers.com/",
        "summary": "විශ්වවිද්‍යාල සිසුන්ට assignments සහ final year research projects (FYP) කරද්දී අදාළ ක්ෂේත්‍රයේ හොඳම academic papers පහසුවෙන් සොයාගැනීමට ඇති ප්‍රබලම visual research tool එකකි. "
                 "මෙහි ඇති වාසි: 1) ඔබ කැමති එක research paper එකක නම හෝ DOI එක දුන් විට, ඒ හා සම්බන්ධ ලෝකයේ අනෙකුත් සියලුම papers අතර ඇති සම්බන්ධතාවය visual interactive graph එකක් ලෙස පෙන්වීම. "
                 "2) Prior works සහ Derivative works වෙන වෙනම හඳුනාගෙන literature review එක පැය කිහිපයකින් සම්පූර්ණ කරගැනීමට හැකිවීම. "
                 "භාවිතා කරන ආකාරය: connectedpapers.com වෙත පිවිස paper එකක title එක search කර 'Build Graph' ක්ලික් කරන්න.",
        "source_name": "Connected Papers",
        "category": "academic_research",
        "image_url": "https://images.unsplash.com/photo-1456513080510-7bf3a84b82f8?w=1080"
    },
    {
        "title": "විනාඩි 2න් Professional Slides Deck එකක් AI එකෙන් Design කරන Gamma App මැජික් එක",
        "url": "https://gamma.app/",
        "summary": "Campus සහ පාසල් presentations සෑදීමට පැය ගණන් PowerPoint වල කාලය නාස්ති නොකර topic එක පමණක් ලබාදී professional slides deck එකක් ක්ෂණිකව සාදාගත හැකි AI presentation tool එකකි. "
                 "මෙහි ඇති වාසි: 1) Topic එක ලබාදුන් විට text, layout, high-quality images සහ charts සහිතව අලංකාර presentation එකක් ස්වයංක්‍රීයව සැකසීම. "
                 "2) ඕනෑම වෙලාවක PowerPoint (.pptx) හෝ PDF ලෙස export කර offline ඉදිරිපත් කිරීමට හැකිවීම. "
                 "භාවිතා කරන ආකාරය: gamma.app වෙත ගොස් 'Generate' තෝරා Presentation මාතෘකාව ඇතුළත් කරන්න.",
        "source_name": "Gamma App",
        "category": "student_hacks",
        "image_url": "https://images.unsplash.com/photo-1531403009284-440f080d1e12?w=1080"
    },
    {
        "title": "Academic Research සහ Assignment වලට 100% සත්‍ය References හොයන Scite.ai & Consensus රහස",
        "url": "https://consensus.app/",
        "summary": "ChatGPT මෙන් බොරු references නොසාදා ලොව පිළිගත් peer-reviewed scientific papers මිලියන 200+ පදනම් කරගෙන සැබෑ citations ලබාදෙන academic AI engines දෙකකි. "
                 "මෙහි ඇති වාසි: 1) ඕනෑම විද්‍යාත්මක හෝ සමාජීය ප්‍රශ්නයකට ලෝකයේ පර්යේෂණ පත්‍රිකා එකඟද නැද්ද යන්න Consensus Meter එකක් මඟින් ක්ෂණිකව පෙන්වීම. "
                 "2) සෘජුවම APA, Harvard ක්‍රමයට citation එක copy කර assignment එකට ඇතුළත් කිරීමේ පහසුකම. "
                 "භාවිතා කරන ආකාරය: consensus.app වෙත ගොස් ඔබේ assignment ප්‍රශ්නය search කරන්න.",
        "source_name": "Consensus AI",
        "category": "academic_research",
        "image_url": "https://images.unsplash.com/photo-1501504905252-473c47e087f8?w=1080"
    },
    {
        "title": "Coding & Tech ප්‍රශ්න වලට Google Search එකට වඩා 10x වේගයෙන් පිළිතුරු දෙන Phind AI",
        "url": "https://www.phind.com/",
        "summary": "Software Engineering, Computer Science සහ IT හදාරන සිසුන්ට errors debug කිරීමට සහ complex code තේරුම් ගැනීමට විශේෂයෙන්ම නිපදවා ඇති developer-first search engine එකකි. "
                 "මෙහි ඇති වාසි: 1) Code snippets සමඟින් පැහැදිලි explanations සහ official documentation links ලබාදීම. "
                 "2) StackOverflow වල පැය ගණන් නොසොයා සෘජු solution එක ලබාගැනීමේ හැකියාව.",
        "source_name": "Phind AI",
        "category": "coding_study",
        "image_url": "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=1080"
    },

    # --- POPULAR EVERGREEN GUIDES ---
    {
        "title": "ප්‍රංශ සහ ඉතාලි භාෂාව A1 සිට C2 දක්වා නොමිලේ ඉගෙන ගන්න පුළුවන් නිල වෙබ් අඩවි 3ක්",
        "url": "https://apprendre.tv5monde.com/",
        "summary": "TV5MONDE (French National Broadcaster), Rai Scuola (Italian Educational TV) සහ Busuu Free Track හරහා යුරෝපීය ශිෂ්‍යත්ව සහ රැකියා ඉලක්ක කරන සිසුන්ට A1 සිට C2 දක්වා නිල පාඨමාලා නොමිලේ හදාරන හැටි.",
        "source_name": "European Language Portals",
        "category": "languages_study",
        "image_url": "https://images.unsplash.com/photo-1527866959252-deab85ef7d1b?w=1080"
    },
    {
        "title": "ජර්මන් භාෂාව (A1-B1) නොමිලේම ඉගෙන ගන්න Deutsche Welle නිල පාඨමාලාව",
        "url": "https://learngerman.dw.com/",
        "summary": "ජර්මනියේ විශ්වවිද්‍යාල අධ්‍යාපනය (Free Tuition) බලාපොරොත්තු වන අයට Deutsche Welle (DW Learn German) නිල වෙබ් අඩවියෙන් A1, A2 සහ B1 මට්ටම් දක්වා වීඩියෝ සහිතව නොමිලේ ඉගෙන ගන්නා ආකාරය.",
        "source_name": "Deutsche Welle (DW)",
        "category": "languages_study",
        "image_url": "https://images.unsplash.com/photo-1467269204594-9661b134dd2b?w=1080"
    },
    {
        "title": "IELTS Band 8+ ඉලක්ක කරන අයට British Council නොමිලේ දෙන නිල Practice Materials",
        "url": "https://takeielts.britishcouncil.org/take-ielts/prepare/free-ielts-practice-tests",
        "summary": "British Council official platform එකෙන් Listening, Reading, Writing, Speaking සැබෑ විභාග ප්‍රශ්න පත්‍ර සහ sample model answers නොමිලේ ලබාගන්නා ආකාරය.",
        "source_name": "British Council IELTS",
        "category": "languages_study",
        "image_url": "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=1080"
    },
    {
        "title": "විශ්වවිද්‍යාල සිසුන්ට $1000+ වටිනා Developer Tools නොමිලේ දෙන GitHub Student Pack",
        "url": "https://education.github.com/pack",
        "summary": "Campus student email (.ac.lk හෝ student ID) එක පාවිච්චි කරලා GitHub Pro, JetBrains, Canva Pro, Microsoft Azure credits, Free domains නොමිලේම ලබාගන්නා ආකාරය.",
        "source_name": "GitHub Education",
        "category": "student_hacks",
        "image_url": "https://images.unsplash.com/photo-1531482615713-2afd69097998?w=1080"
    },
    {
        "title": "Harvard University නොමිලේ දෙන වටිනා Online Courses 10ක්",
        "url": "https://pll.harvard.edu/catalog/free",
        "summary": "Harvard University නිල portal එකෙන් Computer Science (CS50), Data Science, Business, Humanities සහ AI පාඨමාලා ගෙදර ඉඳන්ම නොමිලේ හදාරන්න අවස්ථාව.",
        "source_name": "Harvard Online Learning",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1541339907198-e08756dedf3f?w=1080"
    },
    {
        "title": "Google එකෙන් නොමිලේ දෙන Professional Career Certificates 5ක්",
        "url": "https://grow.google/certificates/",
        "summary": "Data Analytics, IT Support, Project Management, UX Design සහ Cybersecurity ක්ෂේත්‍රවල Google නිල පිළිගත් Professional Certificate පාඨමාලා නොමිලේ හදාරන හැටි.",
        "source_name": "Grow with Google",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1571260899304-425eee4c7efc?w=1080"
    },
    {
        "title": "LinkedIn & CV එක Boost කරගන්න නොමිලේ Certificates දෙන Top Websites 5ක්",
        "url": "https://www.classcentral.com/collection/free-certificates",
        "summary": "Coursera Financial Aid, OpenLearn (The Open University), Cisco Networking Academy, HubSpot Academy සහ Cognitive Class (IBM) හරහා CV එකට නොමිලේ Verified Certificates ලබාගන්නා ආකාරය.",
        "source_name": "Class Central Education",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=1080"
    },
    {
        "title": "IBM SkillBuild හරහා නොමිලේ AI, Cloud සහ Cybersecurity Badges ගන්න හැටි",
        "url": "https://skillsbuild.org/students",
        "summary": "විශ්වවිද්‍යාල සිසුන්ට IBM වෙතින් ලෝක සම්මත ඩිජිටල් Credentials සහ Badges ලබාගැනීමට ඇති නිල නොමිලේ ඉගෙනුම් අවස්ථාව.",
        "source_name": "IBM SkillsBuild",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=1080"
    },
    {
        "title": "Microsoft Learn හරහා Azure සහ Cloud Skills නොමිලේ හදාරා Student Certifications ගන්නා ආකාරය",
        "url": "https://learn.microsoft.com/en-us/training/student-hub/",
        "summary": "Microsoft Student Hub එකෙන් Cloud Computing, AI Fundamentals සහ Power Platform නොමිලේ ඉගෙන ගෙන නිල විභාග වවුචර් සහ සහතික ලබාගන්නා ආකාරය.",
        "source_name": "Microsoft Learn",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?w=1080"
    }
]

@dataclass
class StudentArticle:
    title: str
    url: str
    summary: str
    source_name: str
    category: str
    image_url: Optional[str] = None

def fetch_student_candidates() -> List[StudentArticle]:
    candidates = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

    # 1. Add curated student guides (Govt Pathways, AI tools, Research tools, Languages, IELTS, Student Packs)
    for g in CURATED_STUDENT_GUIDES:
        candidates.append(StudentArticle(
            title=g["title"],
            url=g["url"],
            summary=g["summary"],
            source_name=g["source_name"],
            category=g["category"],
            image_url=g.get("image_url")
        ))

    # 2. Add real-time live feeds
    for feed_info in FEEDS:
        try:
            resp = requests.get(feed_info["url"], headers=headers, timeout=12)
            if resp.status_code != 200:
                continue
            feed = feedparser.parse(resp.content)
            for entry in feed.entries[:8]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = entry.get("summary", entry.get("description", "")).strip()

                img = None
                if "media_content" in entry and entry.media_content:
                    img = entry.media_content[0].get("url")
                elif "links" in entry:
                    for l in entry.links:
                        if l.get("type", "").startswith("image/"):
                            img = l.get("href")
                            break

                if title and link:
                    candidates.append(StudentArticle(
                        title=title,
                        url=link,
                        summary=summary[:600],
                        source_name=feed_info["name"],
                        category=feed_info["category"],
                        image_url=img
                    ))
        except Exception as e:
            logger.warning(f"Failed to fetch {feed_info['name']}: {e}")

    logger.info(f"Discovered {len(candidates)} student candidate opportunities.")
    return candidates
