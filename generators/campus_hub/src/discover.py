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

# Curated, 100% genuine feeds & resources for students (Focused on Free Courses, Coding & AI Learning)
FEEDS = [
    {
        "name": "Class Central Free Courses",
        "url": "https://www.classcentral.com/report/feed/",
        "category": "free_courses"
    },
    {
        "name": "FreeCodeCamp Tutorials & Courses",
        "url": "https://www.freecodecamp.org/news/rss/",
        "category": "coding_study"
    },
    {
        "name": "Open Culture Free Education",
        "url": "https://www.openculture.com/feed",
        "category": "free_courses"
    },
    {
        "name": "Hugging Face AI Learning",
        "url": "https://huggingface.co/blog/feed.xml",
        "category": "ai_study_tool"
    }
]

# Evergreen, 100% Verified AI Study Tools & Free Courses curated for Sri Lankan University & A/L Students
CURATED_STUDENT_GUIDES = [
    # --- TOP AI STUDY, ASSIGNMENT & RESEARCH TOOLS FOR CAMPUS STUDENTS ---
    {
        "title": "A/L & Campus Notes විනාඩියෙන් Audio Podcast එකක් කරන Google NotebookLM AI රහස",
        "url": "https://notebooklm.google.com/",
        "summary": "Google NotebookLM කියන්නේ සිසුන්ට තමන්ගේම PDF, Lecture Slides හෝ Past Papers upload කරලා සම්පූර්ණ විෂය නිර්දේශය AI මඟින් analyze කරගත හැකි නොමිලේ දෙන tool එකකි. "
                 "මෙහි ඇති ප්‍රධාන වාසි: 1) Audio Overview මඟින් ඕනෑම ලොකු note එකක් මිනිත්තු කිහිපයකින් ආකර්ෂණීය දෙදෙනෙකු කතා කරන podcast එකක් බවට පත්කිරීම. "
                 "2) තමන් upload කළ සටහන් වලින් පමණක් (No hallucinations) නිවැරදි citations සහිතව කෙටි සටහන්, Study Guides සහ Mock Exam Questions සාදා දීම. "
                 "භාවිතා කරන ආකාරය: notebooklm.google.com වෙත ගොස් Google ගිණුමෙන් log වී '+ New Notebook' සාදා ඔබේ PDF හෝ සටහන් upload කරන්න.",
        "source_name": "Google Labs",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=1080"
    },
    {
        "title": "Assignment & Research වලට Real-Time Sources එක්ක උත්තර දෙන Perplexity AI Study Hack එක",
        "url": "https://www.perplexity.ai/",
        "summary": "ChatGPT වගේ අනුමාන කරන්නේ නැතුව, ලෝකයේ සැබෑ Academic Papers, Websites සහ Latest Data වලින් කෙලින්ම citations සහිතව පිළිතුරු දෙන AI Research Search Engine එකකි. "
                 "විශේෂතා: 1) 'Academic Focus' mode එක දාලා search කළාම විශ්වවිද්‍යාල මට්ටමේ research papers වලින් පමණක් නිවැරදි කරුණු හා links ලබාදීම. "
                 "2) PDF notes හෝ Lecture slides upload කරලා පැහැදිලි කිරීම් සහ summary ලබාගත හැකිවීම. "
                 "භාවිතා කරන ආකාරය: perplexity.ai වෙත ගොස් Focus > Academic තෝරා ඔබේ assignment topic එක search කරන්න.",
        "source_name": "Perplexity AI",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1522202176988-66273c2fd55f?w=1080"
    },
    {
        "title": "Lecture Notes වලින් තත්පර 10න් Flowcharts & Diagrams හදන Napkin AI සුපිරි Tool එක",
        "url": "https://www.napkin.ai/",
        "summary": "Campus Assignments, Reports සහ Presentations වලට ලස්සන Diagrams, Mind Maps සහ Flowcharts අඳින්න පැය ගණන් නාස්ති නොකර, text එක paste කළ සැනින් visual diagrams හදා දෙන නොමිලේ AI tool එකකි. "
                 "විශේෂතා: 1) ඕනෑම note එකක් හෝ paragraph එකක් paste කරලා Spark icon එක click කළාම diagrams 10+ ක් ස්වයංක්‍රීයව නිර්මාණය වීම. "
                 "2) Colors, fonts සහ icons edit කරලා PNG, SVG හෝ PDF ලෙස download කරගෙන Word/PowerPoint වලට දාගත හැකිවීම. "
                 "භාවිතා කරන ආකාරය: napkin.ai වෙත ගොස් Google account එකෙන් නොමිලේ log වී ඔබේ note එක paste කරන්න.",
        "source_name": "Napkin AI",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1531403009284-440f080d1e12?w=1080"
    },
    {
        "title": "විනාඩි 2න් Professional Slides Deck එකක් AI එකෙන් Design කරන Gamma App මැජික් එක",
        "url": "https://gamma.app/",
        "summary": "Campus සහ පාසල් presentations සෑදීමට පැය ගණන් PowerPoint වල කාලය නාස්ති නොකර topic එක පමණක් ලබාදී professional slides deck එකක් ක්ෂණිකව සාදාගත හැකි AI presentation tool එකකි. "
                 "මෙහි ඇති වාසි: 1) Topic එක හෝ ඔබේ notes දුන් විට text, layout, high-quality images සහ charts සහිතව අලංකාර presentation එකක් ස්වයංක්‍රීයව සැකසීම. "
                 "2) ඕනෑම වෙලාවක PowerPoint (.pptx) හෝ PDF ලෙස export කර offline ඉදිරිපත් කිරීමට හැකිවීම. "
                 "භාවිතා කරන ආකාරය: gamma.app වෙත ගොස් 'Generate' තෝරා Presentation මාතෘකාව ඇතුළත් කරන්න.",
        "source_name": "Gamma App",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1524178232363-1fb2b075b655?w=1080"
    },
    {
        "title": "Research Literature Review එක පැය ගාණකින් ඉවර කරන Elicit AI සුපිරි මැජික් එක",
        "url": "https://elicit.com/",
        "summary": "University Degree, Masters හෝ PhD Research කරන අයට Literature Review එකක් කිරීමේදී පැය ගණන් Papers සිය ගණනක් කියවීමේ වෙහෙස නැති කරන ප්‍රබලම Academic Research AI Assistant එකකි. "
                 "මෙහි ඇති විශේෂතා: 1) ඕනෑම Research Question එකක් ඇසූ විට අදාළ Top 10 Research Papers සාරාංශ කර එකම Table එකක (Paper Title, Authors, Methodology, Results) සංසන්දනාත්මකව ලබාදීම. "
                 "2) සෑම තොරතුරකටම Paper එකේ නියම page number සහ sentence-level citation ලබාදීම නිසා Literature Review එක 10x වේගවත් වීම. "
                 "භාවිතා කරන ආකාරය: elicit.com වෙත ගොස් නොමිලේ sign up වී ඔබේ පර්යේෂණ මාතෘකාව ලබාදෙන්න.",
        "source_name": "Elicit Research AI",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1456513080510-7bf3a84b82f8?w=1080"
    },
    {
        "title": "Research Paper එකක් කියවන්නේ නැතුව Summarize කරන SciSpace (Typeset) AI රහස",
        "url": "https://typeset.io/",
        "summary": "පිටු 30-40 ක සංකීර්ණ Academic Research Paper එකක් කියවා තේරුම් ගැනීමට අපහසු වූ විට Paper එක upload කර එය සමඟ කෙලින්ම Chat කර කරුණු වටහාගත හැකි ලොව අංක 1 පර්යේෂණ මෙවලමකි. "
                 "මෙහි ඇති විශේෂතා: 1) Paper එකේ ඇති සංකීර්ණ Tables, Mathematical Equations සහ Graphs highlight කර 'Explain this' ක්ලික් කළ විට සරලව පැහැදිලි කරදීම. "
                 "2) 'What are the main limitations?' හෝ 'What methodology did they use?' ලෙස ඇසූ සැනින් ක්ෂණික සාරාංශ ලබාදීම. "
                 "භාවිතා කරන ආකාරය: typeset.io (SciSpace) වෙත ගොස් PDF එක upload කර ඔබට අවශ්‍ය ඕනෑම ප්‍රශ්නයක් අසන්න.",
        "source_name": "SciSpace (Typeset)",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1532094349884-543bc11b234d?w=1080"
    },
    {
        "title": "Academic Research සහ Assignment වලට 100% සත්‍ය References හොයන Consensus AI රහස",
        "url": "https://consensus.app/",
        "summary": "ChatGPT මෙන් බොරු references නොසාදා ලොව පිළිගත් peer-reviewed scientific papers මිලියන 200+ පදනම් කරගෙන සැබෑ citations ලබාදෙන academic AI engine එකකි. "
                 "මෙහි ඇති වාසි: 1) ඕනෑම විද්‍යාත්මක හෝ සමාජීය ප්‍රශ්නයකට ලෝකයේ පර්යේෂණ පත්‍රිකා එකඟද නැද්ද යන්න Consensus Meter එකක් මඟින් ක්ෂණිකව පෙන්වීම. "
                 "2) සෘජුවම APA, Harvard ක්‍රමයට citation එක copy කර assignment එකට ඇතුළත් කිරීමේ පහසුකම. "
                 "භාවිතා කරන ආකාරය: consensus.app වෙත ගොස් ඔබේ assignment ප්‍රශ්නය search කරන්න.",
        "source_name": "Consensus AI",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1501504905252-473c47e087f8?w=1080"
    },
    {
        "title": "Assignment & FYP වලට Research Papers 100ක් එක තැනින් හොයන Connected Papers සුපිරි Tool එක",
        "url": "https://www.connectedpapers.com/",
        "summary": "විශ්වවිද්‍යාල සිසුන්ට assignments සහ final year research projects (FYP) කරද්දී අදාළ ක්ෂේත්‍රයේ හොඳම academic papers පහසුවෙන් සොයාගැනීමට ඇති ප්‍රබලම visual research tool එකකි. "
                 "මෙහි ඇති වාසි: 1) ඔබ කැමති එක research paper එකක නම හෝ DOI එක දුන් විට, ඒ හා සම්බන්ධ ලෝකයේ අනෙකුත් සියලුම papers අතර ඇති සම්බන්ධතාවය visual interactive graph එකක් ලෙස පෙන්වීම. "
                 "2) Prior works සහ Derivative works වෙන වෙනම හඳුනාගෙන literature review එක පැය කිහිපයකින් සම්පූර්ණ කරගැනීමට හැකිවීම.",
        "source_name": "Connected Papers",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1507842229451-7f01be8610ce?w=1080"
    },
    {
        "title": "Scientific Research Data විශ්ලේෂණයට SPSS වෙනුවට පාවිච්චි කරන Julius AI Data Analyst එක",
        "url": "https://julius.ai/",
        "summary": "Research Data Analysis, Survey Results සහ Statistical Modeling සඳහා Python හෝ R code නොලියා සාමාන්‍ය වචන වලින් උපදෙස් දී Graphs, Histograms සහ Regression Analysis කරගත හැකි AI Data Analyst මෙවලමකි. "
                 "මෙහි ඇති විශේෂතා: 1) Excel (.csv හෝ .xlsx) ගොනුවක් upload කර 'Find correlations and create a scatter plot' කී විට විනාඩියෙන් publication-ready visual charts සාදා දීම. "
                 "2) SPSS වල පැය ගණන් ගන්නා Statistical Tests (T-test, ANOVA, Chi-Square) පහසුවෙන්ම කරගත හැකිවීම.",
        "source_name": "Julius AI",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=1080"
    },
    {
        "title": "Calculus, Engineering & Maths ගණන් Step-by-Step හදලා පෙන්නන Wolfram Alpha & Symbolab AI",
        "url": "https://www.wolframalpha.com/",
        "summary": "Engineering, Physical Science, Maths සහ Statistics හදාරන Campus සිසුන්ට අමාරු Differential Equations, Integrals, Matrices සහ Physics ගැටලු පියවරෙන් පියවර (Step-by-step) විසඳන හැටි ඉගෙනගන්න පුළුවන් ලොව ප්‍රබලම computational engine එක. "
                 "විශේෂතා: 1) සමීකරණය type කළ සැනින් graphs, roots, derivatives සහ step-by-step explanation ලබාදීම. "
                 "2) Exam revision වලදී තමන් හදපු ගණන් හරිද කියලා check කරගන්න පට්ටම වටින tool එකක්.",
        "source_name": "Wolfram Alpha",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1635070041078-e363dbe005cb?w=1080"
    },
    {
        "title": "Campus Email එකෙන් Notion Plus (AI Workspace) 100% නොමිලේ ගෙන Lecture Notes Organize කරන හැටි",
        "url": "https://www.notion.so/product/notion-for-education",
        "summary": "විශ්වවිද්‍යාල සිසුන්ට තමන්ගේ .ac.lk හෝ campus email එක පාවිච්චි කරලා Notion Plus Plan එක සම්පූර්ණයෙන්ම නොමිලේ (Free Education Plan) ලබාගන්න පුළුවන්. "
                 "විශේෂතා: 1) සෑම semester එකකම lecture notes, assignment deadlines, exam timetable සහ GPA calculator එකම dashboard එකක තියාගන්න පුළුවන්. "
                 "2) Group projects වලදී යාලුවන් එක්ක real-time collaborate කරන්න සහ notes share කරගන්න පුළුවන්.",
        "source_name": "Notion Education",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1484480974693-6ca0a78fb36b?w=1080"
    },
    {
        "title": "Reference ලියන කරදරය සදහටම ඉවර කරන Zotero Automatic Reference Manager Guide එක",
        "url": "https://www.zotero.org/",
        "summary": "Campus Assignments, Final Year Projects (FYP) හෝ Journal Publications සඳහා References සහ Citations අතින් ලියමින් කාලය නාස්ති නොකර ස්වයංක්‍රීයව Word Document එකට එකතු කරන 100% නොමිලේ දෙන software එකකි. "
                 "මෙහි ඇති විශේෂතා: 1) Chrome Browser එකෙන් එක ක්ලික් එකකින් ඕනෑම Research Paper එකක PDF සහ citation විස්තර save කරගත හැකිවීම. "
                 "2) Microsoft Word හෝ Google Docs වල ලියන ගමන් IEEE, APA, Harvard ආදී ලොව ඕනෑම reference style එකකට එක තත්පරයෙන් Reference List එක ස්වයංක්‍රීයව ජනනය කිරීම.",
        "source_name": "Zotero Research Hub",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=1080"
    },
    {
        "title": "Academic English & FYP Reports වල Grammar හා Tone එක Pro මට්ටමට හදන QuillBot & Writefull AI",
        "url": "https://www.writefull.com/",
        "summary": "Final Year Project (FYP) Thesis, Lab Reports සහ Research Papers ඉංග්‍රීසියෙන් ලියද්දී academic tone එකට හරියටම ගැළපෙන විදියට වාක්‍ය සකස් කරදෙන විශේෂිත Academic AI writing tools. "
                 "විශේෂතා: 1) Writefull එක මිලියන ගණනක් peer-reviewed research papers වලින් train කරලා තියෙන නිසා සාමාන්‍ය grammar checkers වලට වඩා academic writing වලට 100% ගැළපෙනවා. "
                 "2) Microsoft Word සහ Overleaf (LaTeX) දෙකටම plugin එකක් විදියට නොමිලේ දාගන්න පුළුවන්.",
        "source_name": "Writefull Academic AI",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1455390582262-044cdead277a?w=1080"
    },
    {
        "title": "Coding & Tech ප්‍රශ්න වලට Google Search එකට වඩා 10x වේගයෙන් පිළිතුරු දෙන Phind AI",
        "url": "https://www.phind.com/",
        "summary": "Software Engineering, Computer Science සහ IT හදාරන සිසුන්ට errors debug කිරීමට සහ complex code තේරුම් ගැනීමට විශේෂයෙන්ම නිපදවා ඇති developer-first AI search engine එකකි. "
                 "මෙහි ඇති වාසි: 1) Code snippets සමඟින් පැහැදිලි explanations සහ official documentation links ලබාදීම. "
                 "2) StackOverflow වල පැය ගණන් නොසොයා සෘජු solution එක ලබාගැනීමේ හැකියාව.",
        "source_name": "Phind AI",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=1080"
    },
    {
        "title": "විශ්වවිද්‍යාල සිසුන්ට $1000+ වටිනා AI & Developer Tools නොමිලේ දෙන GitHub Student Pack",
        "url": "https://education.github.com/pack",
        "summary": "Campus student email (.ac.lk හෝ student ID) එක පාවිච්චි කරලා GitHub Copilot Pro AI, JetBrains IDEs, Canva Pro, Microsoft Azure credits, Free domains නොමිලේම ලබාගන්නා ආකාරය. "
                 "IT, Engineering විතරක් නෙවෙයි ඕනෑම degree එකක් කරන campus ළමයෙක්ට student ID එක upload කරලා නොමිලේ approve කරගන්න පුළුවන්.",
        "source_name": "GitHub Education",
        "category": "ai_study_tool",
        "image_url": "https://images.unsplash.com/photo-1531482615713-2afd69097998?w=1080"
    },

    # --- TOP FREE COURSES & VERIFIED CERTIFICATES FOR CAMPUS STUDENTS ---
    {
        "title": "Andrew Ng ගේ DeepLearning.AI Free Short Courses වලින් AI & Prompt Engineering ඉගෙන ගමු",
        "url": "https://www.deeplearning.ai/short-courses/",
        "summary": "ලෝක ප්‍රකට AI මහාචාර්ය Andrew Ng (Stanford / Coursera සම-නිර්මාතෘ) විසින් OpenAI, Google, Anthropic සහ Microsoft සමඟ එක්ව සකස් කළ පැය 1-2ක ප්‍රායෝගික Free AI Short Courses 50+ ක්! "
                 "විශේෂතා: 1) Prompt Engineering, AI Agents, RAG, LangChain සහ Python AI Apps හදන හැටි hands-on coding labs එක්කම නොමිලේ ඉගෙනගන්න පුළුවන්. "
                 "2) Campus FYP එකට AI feature එකක් හදන අයටයි, 2026 tech jobs වලට CV එක හදාගන්න අයටයි ලොකුම වාසියක්.",
        "source_name": "DeepLearning.AI",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1677442136019-21780ecad995?w=1080"
    },
    {
        "title": "Harvard University නොමිලේ දෙන වටිනා Online Courses 10ක් (CS50, AI, Data Science & Business)",
        "url": "https://pll.harvard.edu/catalog/free",
        "summary": "Harvard University නිල portal එකෙන් Computer Science (CS50x), CS50's Introduction to AI with Python, Data Science, Web Programming සහ Business පාඨමාලා ගෙදර ඉඳන්ම 100% නොමිලේ හදාරන්න අවස්ථාව. "
                 "CS50 course එක සම්පූර්ණ කරලා Harvard වෙතින්ම 100% Free Certificate එකක් ලබාගන්නත් පුළුවන්!",
        "source_name": "Harvard Online Learning",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1541339907198-e08756dedf3f?w=1080"
    },
    {
        "title": "MIT OpenCourseWare — ලෝකේ අංක 1 MIT විශ්වවිද්‍යාලයේ සම්පූර්ණ Degree Lectures නොමිලේම!",
        "url": "https://ocw.mit.edu/",
        "summary": "Massachusetts Institute of Technology (MIT) විශ්වවිද්‍යාලයේ Engineering, Computer Science, Economics, Mathematics, Biology සහ Management උපාධි පාඨමාලා 2,500+ ක සම්පූර්ණ video lectures, lecture notes සහ exam past papers සියල්ලම 100% නොමිලේ! "
                 "Sign up වෙන්නවත් ඕනේ නෑ — ocw.mit.edu වෙත ගිහින් ඔයාගේ degree subject එක search කරලා කෙලින්ම ඉගෙනගන්න පුළුවන්.",
        "source_name": "MIT OpenCourseWare",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1523050854058-8df90110c9f1?w=1080"
    },
    {
        "title": "Google එකෙන් නොමිලේ දෙන Professional Career Certificates & AI Essentials Courses",
        "url": "https://grow.google/certificates/",
        "summary": "Data Analytics, IT Support, Project Management, UX Design, Cybersecurity සහ Google AI Essentials ක්ෂේත්‍රවල Google නිල පිළිගත් පාඨමාලා (Coursera Financial Aid හරහා) නොමිලේ හදාරා LinkedIn & CV එකට එකතු කරගන්නා හැටි.",
        "source_name": "Grow with Google",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1571260899304-425eee4c7efc?w=1080"
    },
    {
        "title": "Cisco Networking Academy හරහා Python, Cybersecurity & Networking නොමිලේ Certificates එක්කම!",
        "url": "https://www.netacad.com/",
        "summary": "Cisco Skills for All (Networking Academy) හරහා ලංකාවේ Campus හා A/L සිසුන්ට Python Essentials, Introduction to Cybersecurity, Data Science සහ Networking Basics සම්පූර්ණයෙන්ම නොමිලේ හදාරා Cisco Verified Digital Badges (Credly) ලබාගන්න පුළුවන්. "
                 "IT සහ Non-IT ඕනෑම කෙනෙක්ට Beginner මට්ටමේ ඉඳන් පටන් ගන්න සුපිරිම platform එකක්.",
        "source_name": "Cisco Networking Academy",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?w=1080"
    },
    {
        "title": "Kaggle Learn — Python, SQL, Pandas & Machine Learning නොමිලේ Certificates එක්කම ඉගෙන ගමු",
        "url": "https://www.kaggle.com/learn",
        "summary": "Google යටතේ ක්‍රියාත්මක වන Kaggle Learn හරහා Data Science, Python, SQL, Data Visualization සහ Machine Learning පැය 3–5ක ප්‍රායෝගික micro-courses වලින් 100% නොමිලේ හදාරලා Verified Certificates ගන්න පුළුවන්. "
                 "වෙනම software install කරන්න ඕනේ නෑ — browser එකේම code run කරලා practice කරන්න පුළුවන්.",
        "source_name": "Kaggle Learn (Google)",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=1080"
    },
    {
        "title": "AWS Educate — Amazon වෙතින් Cloud Computing & AI Labs සම්පූර්ණයෙන්ම නොමිලේ Badges එක්කම!",
        "url": "https://aws.amazon.com/education/awseducate/",
        "summary": "Credit card එකක්වත් නැතුව Amazon Web Services (AWS) Cloud Computing, Machine Learning සහ Cloud Databases ප්‍රායෝගිකව (Hands-on Labs) ඉගෙනගෙන official AWS Digital Badges ලබාගන්න campus සිසුන්ට දෙන නිල වැඩසටහන.",
        "source_name": "AWS Educate",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?w=1080"
    },
    {
        "title": "IBM SkillsBuild හරහා නොමිලේ AI, Cloud සහ Cybersecurity Badges ගන්න හැටි",
        "url": "https://skillsbuild.org/students",
        "summary": "විශ්වවිද්‍යාල සිසුන්ට IBM වෙතින් Generative AI, Data Analytics, Cybersecurity සහ Cloud Computing නොමිලේ හදාරා ලෝක සම්මත IBM Credly Digital Badges ලබාගැනීමට ඇති නිල නොමිලේ ඉගෙනුම් අවස්ථාව.",
        "source_name": "IBM SkillsBuild",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1519389950473-47ba0277781c?w=1080"
    },
    {
        "title": "Microsoft Learn Student Hub — Azure, AI & Power BI නොමිලේ ඉගෙන ගෙන Certifications ගන්න හැටි",
        "url": "https://learn.microsoft.com/en-us/training/student-hub/",
        "summary": "Microsoft Student Hub එකෙන් Cloud Computing, AI Fundamentals, GitHub සහ Power BI නොමිලේ ඉගෙන ගෙන නිල student certifications සහ learning paths සම්පූර්ණ කරගන්නා ආකාරය.",
        "source_name": "Microsoft Learn",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?w=1080"
    },
    {
        "title": "freeCodeCamp — 100% නොමිලේ Web Development, Python & Machine Learning Verified Certifications",
        "url": "https://www.freecodecamp.org/learn",
        "summary": "සතයක්වත් ගෙවන්නේ නැතුව Responsive Web Design, JavaScript, React, Python, Data Analysis සහ Machine Learning projects හදමින් ඉගෙනගෙන LinkedIn එකේ දාන්න පුළුවන් Verified Certifications ලබාගන්න පුළුවන් ලොව ජනප්‍රියම coding platform එක.",
        "source_name": "freeCodeCamp",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1498050108023-c5249f4df085?w=1080"
    },
    {
        "title": "LinkedIn & CV එක Boost කරගන්න නොමිලේ Verified Certificates දෙන Top Websites 5ක්",
        "url": "https://www.classcentral.com/collection/free-certificates",
        "summary": "Coursera Financial Aid, OpenLearn (The Open University UK), Cisco Networking Academy, HubSpot Academy සහ Cognitive Class (IBM) හරහා CV එකට 100% නොමිලේ Verified Certificates ලබාගන්නා ආකාරය.",
        "source_name": "Class Central Education",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=1080"
    },
    {
        "title": "IELTS Band 8+ ඉලක්ක කරන අයට British Council නොමිලේ දෙන නිල Practice Materials",
        "url": "https://takeielts.britishcouncil.org/take-ielts/prepare/free-ielts-practice-tests",
        "summary": "British Council official platform එකෙන් Listening, Reading, Writing, Speaking සැබෑ විභාග ප්‍රශ්න පත්‍ර සහ sample model answers නොමිලේ ලබාගන්නා ආකාරය.",
        "source_name": "British Council IELTS",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=1080"
    },
    {
        "title": "ජර්මන් භාෂාව (A1-B1) නොමිලේම ඉගෙන ගන්න Deutsche Welle නිල පාඨමාලාව",
        "url": "https://learngerman.dw.com/",
        "summary": "ජර්මනියේ විශ්වවිද්‍යාල අධ්‍යාපනය (Free Tuition) බලාපොරොත්තු වන අයට Deutsche Welle (DW Learn German) නිල වෙබ් අඩවියෙන් A1, A2 සහ B1 මට්ටම් දක්වා වීඩියෝ සහිතව නොමිලේ ඉගෙන ගන්නා ආකාරය.",
        "source_name": "Deutsche Welle (DW)",
        "category": "free_courses",
        "image_url": "https://images.unsplash.com/photo-1467269204594-9661b134dd2b?w=1080"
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
