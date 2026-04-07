# backend/analyzer.py
import re
from collections import Counter
from typing import Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import math

# ─────────────────────────────────────────────────────────────────────────────
# FIX 7 — Conditional SentenceTransformer import.
#   The original code imported SentenceTransformer unconditionally at the top
#   of the module.  If the package isn't installed (or has a version conflict)
#   the ENTIRE backend crashes at startup — silently killing scraping, CORS
#   handling, and everything else.  By guarding the import we degrade
#   gracefully to TF-IDF similarity instead of taking down the server.
# ─────────────────────────────────────────────────────────────────────────────
try:
    from sentence_transformers import SentenceTransformer
    _SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    _SENTENCE_TRANSFORMERS_AVAILABLE = False


# Comprehensive skills database organized by category
SKILL_CATEGORIES = {
    "Programming Languages": [
        "python", "java", "javascript", "typescript", "c#", "c++", "ruby",
        "go", "golang", "rust", "swift", "kotlin", "scala", "r", "php",
        "perl", "matlab", "vba", "sql", "html", "css", "sass", "less",
        "bash", "shell", "powershell"
    ],
    "Frameworks & Libraries": [
        "react", "angular", "vue", "vue.js", "node.js", "express",
        "django", "flask", "fastapi", "spring", "spring boot",
        ".net", "asp.net", "rails", "ruby on rails", "laravel",
        "next.js", "nuxt.js", "svelte", "jquery", "bootstrap",
        "tailwind", "material ui", "redux", "graphql", "rest api"
    ],
    "Cloud & Infrastructure": [
        "aws", "amazon web services", "azure", "google cloud", "gcp",
        "docker", "kubernetes", "k8s", "terraform", "ansible",
        "jenkins", "ci/cd", "github actions", "gitlab ci",
        "cloudformation", "cloud computing", "microservices",
        "serverless", "lambda", "ec2", "s3", "rds", "vpc",
        "load balancing", "auto scaling", "iaas", "paas", "saas"
    ],
    "Data & Analytics": [
        "sql", "mysql", "postgresql", "mongodb", "redis",
        "elasticsearch", "kafka", "spark", "hadoop", "hive",
        "tableau", "power bi", "looker", "data visualization",
        "etl", "data warehouse", "data lake", "data pipeline",
        "machine learning", "deep learning", "nlp", "ai",
        "artificial intelligence", "data science", "statistics",
        "data modeling", "data governance", "big data"
    ],
    "Project Management": [
        "agile", "scrum", "kanban", "waterfall", "lean",
        "pmp", "prince2", "safe", "jira", "confluence",
        "project planning", "risk management", "stakeholder management",
        "change management", "resource management", "budget management",
        "program management", "portfolio management", "pmo",
        "project lifecycle", "milestone", "deliverables",
        "gantt chart", "work breakdown structure", "wbs",
        "critical path", "sprint planning", "retrospective",
        "project governance", "project controls"
    ],
    "Business Analysis": [
        "business analysis", "requirements gathering",
        "business requirements", "functional requirements",
        "use cases", "user stories", "acceptance criteria",
        "process improvement", "gap analysis", "swot analysis",
        "business process", "brd", "frd", "uml",
        "data flow diagram", "entity relationship",
        "business intelligence", "kpi", "metrics",
        "roi analysis", "cost benefit analysis",
        "as-is", "to-be", "process mapping", "workflow"
    ],
    "IT Infrastructure": [
        "active directory", "dns", "dhcp", "tcp/ip",
        "vpn", "firewall", "cisco", "vmware", "hyper-v",
        "windows server", "linux", "unix", "networking",
        "lan", "wan", "load balancer", "proxy",
        "backup", "disaster recovery", "high availability",
        "monitoring", "nagios", "zabbix", "splunk",
        "itil", "itsm", "servicenow", "data center",
        "storage", "san", "nas", "virtualization",
        "endpoint management", "patch management",
        "system administration", "network security"
    ],
    "Security": [
        "cybersecurity", "information security", "security",
        "penetration testing", "vulnerability assessment",
        "soc", "siem", "encryption", "ssl", "tls",
        "oauth", "saml", "identity management", "iam",
        "compliance", "gdpr", "hipaa", "sox", "pci",
        "risk assessment", "security audit", "iso 27001"
    ],
    "Soft Skills": [
        "leadership", "communication", "teamwork",
        "problem solving", "critical thinking", "analytical",
        "presentation", "negotiation", "conflict resolution",
        "time management", "organizational", "mentoring",
        "cross-functional", "collaboration", "strategic thinking",
        "decision making", "adaptability", "innovation"
    ],
    "Certifications": [
        "pmp", "capm", "csm", "psm", "safe agilist",
        "aws certified", "azure certified", "gcp certified",
        "cissp", "cism", "cisa", "comptia",
        "itil", "togaf", "six sigma", "lean six sigma",
        "cbap", "ccba", "ecba", "iiba",
        "ccna", "ccnp", "ccie",
        "mcse", "mcsa",
    ],
    "Tools & Software": [
        "microsoft office", "excel", "powerpoint", "word",
        "visio", "sharepoint", "teams", "outlook",
        "google workspace", "slack", "zoom",
        "figma", "sketch", "adobe", "photoshop",
        "git", "github", "gitlab", "bitbucket",
        "vs code", "intellij", "eclipse",
        "postman", "swagger", "soapui",
        "trello", "asana", "monday.com",
        "salesforce", "hubspot", "zendesk"
    ],
}

# Flatten all skills for quick lookup
ALL_SKILLS = {}
for category, skills in SKILL_CATEGORIES.items():
    for skill in skills:
        ALL_SKILLS[skill.lower()] = category


def extract_skills_from_text(text: str) -> dict[str, list[str]]:
    """Extract skills from text, organized by category."""
    text_lower = text.lower()
    found_skills = {}

    for category, skills in SKILL_CATEGORIES.items():
        category_matches = []
        for skill in skills:
            # Use word boundary matching for short skills
            if len(skill) <= 3:
                pattern = r'\b' + re.escape(skill) + r'\b'
                if re.search(pattern, text_lower, re.IGNORECASE):
                    category_matches.append(skill)
            else:
                if skill in text_lower:
                    category_matches.append(skill)
        if category_matches:
            found_skills[category] = list(set(category_matches))

    return found_skills


def flatten_skills(categorized: dict[str, list[str]]) -> list[str]:
    """Flatten categorized skills into a single list."""
    all_skills = []
    for skills in categorized.values():
        all_skills.extend(skills)
    return list(set(all_skills))


class ResumeAnalyzer:
    def __init__(self):

        # TF-IDF model — always available
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            max_features=5000,
            ngram_range=(1, 2),
            min_df=1,
        )

        # ─────────────────────────────────────────────────────────────────────
        # FIX 8 — Semantic model is loaded only when the library is present.
        #   The original code called SentenceTransformer() unconditionally; if
        #   the model download failed mid-way (e.g. first run, no internet,
        #   or a corrupted cache) the constructor threw, the analyzer object
        #   was never created, and every API call that touched `analyzer`
        #   crashed with AttributeError — including /api/parse-job-text which
        #   doesn't even use the model.  Now the failure is isolated.
        # ─────────────────────────────────────────────────────────────────────
        self.semantic_model = None
        if _SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                print("Loading semantic model...")
                self.semantic_model = SentenceTransformer("all-MiniLM-L6-v2")
                print("Semantic model loaded.")
            except Exception as e:
                print(f"Warning: Could not load semantic model ({e}). "
                      "Falling back to TF-IDF similarity.")
        else:
            print("sentence-transformers not installed. Using TF-IDF similarity.")

    def analyze(self, job_text: str, resumes: list[dict]) -> dict:
        print(f"DEBUG job_text length: {len(job_text)}")
        print(f"DEBUG job_skills: {flatten_skills(extract_skills_from_text(job_text))}")
        """
        Analyze job posting against multiple resumes.

        Args:
            job_text: The full job description text
            resumes: List of dicts with 'filename', 'label', 'text' keys

        Returns:
            Complete analysis results
        """
        # Extract skills from job posting
        job_skills_categorized = extract_skills_from_text(job_text)
        job_skills = flatten_skills(job_skills_categorized)

        # Extract key requirements and responsibilities
        job_requirements = self._extract_requirements(job_text)
        job_experience_years = self._extract_experience_years(job_text)
        job_education = self._extract_education(job_text)

        # ─────────────────────────────────────────────────────────────────────
        # FIX 9 — Pre-compute semantic embeddings ONCE for all resumes.
        #   The original code called self.semantic_model.encode() inside
        #   _calculate_text_similarity() which was called per-resume.
        #   Each call re-encoded the job_text, wasting O(n) encode passes.
        #   More critically, the TfidfVectorizer was also fit_transform()'d
        #   per-resume pair — this is legal but means each pair lives in its
        #   own vocabulary space, which skews cosine distances when comparing
        #   scores across resumes.  We now fit a single vectorizer on all
        #   texts at once so scores are directly comparable.
        # ─────────────────────────────────────────────────────────────────────
        all_texts = [job_text] + [r["text"] for r in resumes]
        try:
            tfidf_matrix = self.vectorizer.fit_transform(all_texts)
        except Exception:
            tfidf_matrix = None

        job_semantic_embedding = None
        resume_semantic_embeddings = []
        if self.semantic_model is not None:
            try:
                all_embeddings = self.semantic_model.encode(
                    all_texts, show_progress_bar=False, batch_size=8
                )
                job_semantic_embedding = all_embeddings[0]
                resume_semantic_embeddings = all_embeddings[1:]
            except Exception as e:
                print(f"Warning: Semantic encoding failed ({e}). Using TF-IDF only.")

        # Analyze each resume
        analyses = []
        for idx, resume in enumerate(resumes):
            resume_tfidf_vec = (
                tfidf_matrix[idx + 1] if tfidf_matrix is not None else None
            )
            job_tfidf_vec = (
                tfidf_matrix[0] if tfidf_matrix is not None else None
            )
            resume_semantic_vec = (
                resume_semantic_embeddings[idx]
                if idx < len(resume_semantic_embeddings)
                else None
            )

            analysis = self._analyze_single_resume(
                job_text=job_text,
                job_skills=job_skills,
                job_skills_categorized=job_skills_categorized,
                job_requirements=job_requirements,
                job_experience_years=job_experience_years,
                job_education=job_education,
                resume=resume,
                job_tfidf_vec=job_tfidf_vec,
                resume_tfidf_vec=resume_tfidf_vec,
                job_semantic_vec=job_semantic_embedding,
                resume_semantic_vec=resume_semantic_vec,
            )
            analyses.append(analysis)

        # Sort by score descending
        analyses.sort(key=lambda x: x["match_score"], reverse=True)

        # Determine best resume
        best = analyses[0] if analyses else None

        return {
            "job_skills_extracted": job_skills,
            "job_skills_categorized": job_skills_categorized,
            "all_analyses": analyses,
            "recommended_resume": best["resume_label"] if best else "None",
            "recommended_score": best["match_score"] if best else 0,
            "recommendation_reason": self._generate_recommendation_reason(
                analyses) if best else "No resumes analyzed."
        }

    def _analyze_single_resume(
        self,
        job_text: str,
        job_skills: list[str],
        job_skills_categorized: dict,
        job_requirements: list[str],
        job_experience_years: Optional[int],
        job_education: list[str],
        resume: dict,
        job_tfidf_vec=None,
        resume_tfidf_vec=None,
        job_semantic_vec=None,
        resume_semantic_vec=None,
    ) -> dict:
        """Analyze a single resume against the job posting."""
        resume_text = resume["text"]
        print(f"DEBUG resume text length: {len(resume_text)}")
        print(f"DEBUG resume sample: {resume_text[:500]}")
        resume_label = resume["label"]
        resume_filename = resume["filename"]

        # Extract resume skills
        resume_skills_categorized = extract_skills_from_text(resume_text)
        resume_skills = flatten_skills(resume_skills_categorized)

        # Calculate skill matches
        matched = list(set(job_skills) & set(resume_skills))
        missing = list(set(job_skills) - set(resume_skills))

        # Calculate various scores
        skill_score = self._calculate_skill_score(
            job_skills, resume_skills, job_skills_categorized)

        # ─────────────────────────────────────────────────────────────────────
        # FIX 10 — Text similarity now uses pre-computed vectors.
        #   _calculate_text_similarity now accepts pre-built vectors and only
        #   falls back to fitting a new vectorizer when they aren't available.
        # ─────────────────────────────────────────────────────────────────────
        text_similarity = self._calculate_text_similarity(
            job_text, resume_text,
            job_vec=job_tfidf_vec,
            resume_vec=resume_tfidf_vec,
        )

        # ─────────────────────────────────────────────────────────────────────
        # FIX 11 — Semantic similarity is blended into the score only when the
        #   model is actually available.  When it isn't, the weight shifts back
        #   to keyword_score so the composite always sums to 1.0.
        # ─────────────────────────────────────────────────────────────────────
        semantic_similarity = self._calculate_semantic_similarity(
            job_semantic_vec, resume_semantic_vec
        )

        keyword_score = self._calculate_keyword_overlap(job_text, resume_text)
        experience_score = self._calculate_experience_score(
            resume_text, job_experience_years)
        education_score = self._calculate_education_score(
            resume_text, job_education)

        # Weighted composite score
        if semantic_similarity is not None:
            # Semantic model available — use richer weighting
            composite = (
                skill_score       * 0.30 +
                semantic_similarity * 0.25 +
                text_similarity   * 0.20 +
                keyword_score     * 0.15 +
                experience_score  * 0.05 +
                education_score   * 0.05
            )
        else:
            # Fallback — TF-IDF only
            composite = (
                skill_score      * 0.35 +
                text_similarity  * 0.25 +
                keyword_score    * 0.20 +
                experience_score * 0.10 +
                education_score  * 0.10
            )

        # Normalize: even 30-40% composite should show 5-6/10
        normalized = (composite - 0.0) / (0.6 - 0.0)  # 60% composite = 10/10
        normalized = max(0.0, min(1.0, normalized))
        match_score = round(1.0 + normalized * 9.0, 1)

        # Find experience matches
        experience_matches = self._find_experience_matches(
            resume_text, job_requirements)

        # Generate explanation
        explanation = self._generate_explanation(
            resume_label, match_score, matched, missing,
            skill_score, text_similarity, experience_matches,
            job_skills_categorized, resume_skills_categorized
        )

        return {
            "resume_label": resume_label,
            "filename": resume_filename,
            "match_score": match_score,
            "skills_matched": sorted(matched),
            "skills_missing": sorted(missing),
            "experience_match": experience_matches,
            "explanation": explanation,
            "scores_breakdown": {
                "skill_score": round(skill_score, 3),
                "text_similarity": round(text_similarity, 3),
                "keyword_score": round(keyword_score, 3),
                "experience_score": round(experience_score, 3),
                "education_score": round(education_score, 3),
            }
        }

    def _calculate_skill_score(self, job_skills: list, resume_skills: list,
                                job_skills_cat: dict) -> float:
        """Calculate weighted skill match score."""
        if not job_skills:
            return 0.5

        high_weight_categories = {
            "Programming Languages", "Frameworks & Libraries",
            "Cloud & Infrastructure", "Data & Analytics",
            "IT Infrastructure", "Security"
        }
        medium_weight_categories = {
            "Project Management", "Business Analysis",
            "Certifications", "Tools & Software"
        }

        total_weight = 0
        matched_weight = 0
        resume_skills_set = set(s.lower() for s in resume_skills)

        for category, skills in job_skills_cat.items():
            if category in high_weight_categories:
                weight = 3.0
            elif category in medium_weight_categories:
                weight = 2.0
            else:
                weight = 1.0

            for skill in skills:
                total_weight += weight
                if skill.lower() in resume_skills_set:
                    matched_weight += weight

        return matched_weight / total_weight if total_weight > 0 else 0.0

    def _calculate_text_similarity(
        self,
        text1: str,
        text2: str,
        job_vec=None,
        resume_vec=None,
    ) -> float:
        """
        Calculate cosine similarity between texts.
        Uses pre-computed TF-IDF vectors when available (preferred),
        otherwise fits a fresh vectorizer on the two texts.
        """
        # Fast path: pre-computed vectors
        if job_vec is not None and resume_vec is not None:
            try:
                sim = cosine_similarity(job_vec, resume_vec)
                return float(sim[0][0])
            except Exception:
                pass

        # Fallback: fit on just these two documents
        try:
            local_vectorizer = TfidfVectorizer(
                stop_words='english',
                max_features=5000,
                ngram_range=(1, 2),
                min_df=1,
            )
            tfidf_matrix = local_vectorizer.fit_transform([text1, text2])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
            return float(similarity[0][0])
        except Exception:
            return 0.0

    def _calculate_semantic_similarity(
        self,
        job_vec,
        resume_vec,
    ) -> Optional[float]:
        """
        Calculate cosine similarity using sentence-transformer embeddings.
        Returns None when the model is unavailable so callers can adapt weights.
        """
        if job_vec is None or resume_vec is None:
            return None
        try:
            from sklearn.metrics.pairwise import cosine_similarity as cos_sim
            import numpy as np
            j = np.array(job_vec).reshape(1, -1)
            r = np.array(resume_vec).reshape(1, -1)
            return float(cos_sim(j, r)[0][0])
        except Exception:
            return None

    def _calculate_keyword_overlap(self, job_text: str, resume_text: str) -> float:
        """Calculate keyword overlap using important terms."""
        job_words = set(self._extract_important_words(job_text))
        resume_words = set(self._extract_important_words(resume_text))

        if not job_words:
            return 0.0

        overlap = job_words & resume_words
        return len(overlap) / len(job_words)

    def _extract_important_words(self, text: str) -> list[str]:
        """Extract important/meaningful words from text."""
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to',
            'for', 'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were',
            'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
            'will', 'would', 'could', 'should', 'may', 'might', 'can',
            'this', 'that', 'these', 'those', 'it', 'its', 'you', 'your',
            'we', 'our', 'they', 'their', 'he', 'she', 'his', 'her',
            'who', 'what', 'where', 'when', 'why', 'how', 'all', 'each',
            'every', 'both', 'few', 'more', 'most', 'other', 'some', 'such',
            'no', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very',
            'just', 'about', 'above', 'after', 'again', 'also', 'as',
            'work', 'working', 'job', 'position', 'role', 'experience',
            'ability', 'able', 'must', 'required', 'preferred', 'including',
            'etc', 'e.g', 'i.e', 'per', 'via', 'using', 'used', 'new',
            'ensure', 'within', 'across', 'well', 'need', 'needs',
        }

        words = re.findall(r'\b[a-z][a-z+#./-]{2,}\b', text.lower())
        return [w for w in words if w not in stop_words]

    def _extract_requirements(self, text: str) -> list[str]:
        """Extract key requirements from job description."""
        requirements = []
        lines = text.split('\n')

        capture = False
        for line in lines:
            line = line.strip()
            if re.search(r'(requirement|qualif|must have|what you.?ll need|'
                         r'what we.?re looking|you should have|skills)',
                         line, re.I):
                capture = True
                continue
            if capture:
                if line.startswith(('•', '-', '·', '*', '–')) or \
                   re.match(r'^\d+[.)]\s', line):
                    req = re.sub(r'^[•\-·*–\d+.)]\s*', '', line).strip()
                    if req and len(req) > 10:
                        requirements.append(req)
                elif line == '' and requirements:
                    capture = False

        return requirements[:20]

    def _extract_experience_years(self, text: str) -> Optional[int]:
        """Extract required years of experience."""
        patterns = [
            r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)',
            r'(?:minimum|at least|min)\s*(\d+)\s*(?:years?|yrs?)',
            r'(\d+)\s*-\s*\d+\s*(?:years?|yrs?)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.I)
            if match:
                return int(match.group(1))
        return None

    def _extract_education(self, text: str) -> list[str]:
        """Extract education requirements."""
        education = []
        patterns = [
            r"(bachelor'?s?|master'?s?|phd|doctorate|mba|associate'?s?)"
            r"\s*(?:degree|'s)?\s*(?:in\s+[\w\s]+)?",
            r"(b\.?s\.?|m\.?s\.?|b\.?a\.?|m\.?a\.?|m\.?b\.?a\.?)"
            r"\s*(?:in\s+[\w\s]+)?",
        ]
        for pattern in patterns:
            matches = re.findall(pattern, text, re.I)
            education.extend(matches)
        return list(set(education))

    def _calculate_experience_score(self, resume_text: str,
                                     required_years: Optional[int]) -> float:
        """Score based on experience years match."""
        if required_years is None:
            return 0.5

        resume_years = []
        patterns = [
            r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)',
            r'(?:over|more than)\s*(\d+)\s*(?:years?|yrs?)',
        ]
        for pattern in patterns:
            matches = re.findall(pattern, resume_text, re.I)
            resume_years.extend([int(m) for m in matches])

        year_mentions = re.findall(r'20\d{2}|19\d{2}', resume_text)
        if year_mentions:
            years_list = [int(y) for y in year_mentions]
            span = max(years_list) - min(years_list)
            resume_years.append(span)

        if not resume_years:
            return 0.3

        max_experience = max(resume_years)
        if max_experience >= required_years:
            return 1.0
        elif max_experience >= required_years * 0.7:
            return 0.7
        elif max_experience >= required_years * 0.5:
            return 0.4
        else:
            return 0.2

    def _calculate_education_score(self, resume_text: str,
                                    required_education: list[str]) -> float:
        """Score based on education match."""
        if not required_education:
            return 0.5

        resume_text_lower = resume_text.lower()
        matched = 0
        for edu in required_education:
            if edu.lower() in resume_text_lower:
                matched += 1

        return matched / len(required_education) if required_education else 0.5

    def _find_experience_matches(self, resume_text: str,
                                  requirements: list[str]) -> list[str]:
        """Find which requirements the resume addresses."""
        matches = []
        resume_lower = resume_text.lower()

        for req in requirements:
            keywords = self._extract_important_words(req)
            match_count = sum(1 for kw in keywords if kw in resume_lower)
            if keywords and match_count / len(keywords) > 0.3:
                matches.append(req[:100])

        return matches[:10]

    def _generate_explanation(self, resume_label: str, score: float,
                               matched: list, missing: list,
                               skill_score: float, text_sim: float,
                               experience_matches: list,
                               job_cats: dict, resume_cats: dict) -> str:
        """Generate a detailed explanation of the analysis."""
        parts = []

        if score >= 8:
            parts.append(f"The {resume_label} resume is an EXCELLENT match "
                         f"for this position (score: {score}/10).")
        elif score >= 6:
            parts.append(f"The {resume_label} resume is a GOOD match "
                         f"for this position (score: {score}/10).")
        elif score >= 4:
            parts.append(f"The {resume_label} resume is a MODERATE match "
                         f"for this position (score: {score}/10).")
        else:
            parts.append(f"The {resume_label} resume has LIMITED alignment "
                         f"with this position (score: {score}/10).")

        total_job_skills = len(matched) + len(missing)
        if total_job_skills > 0:
            pct = round(len(matched) / total_job_skills * 100)
            parts.append(f"Skills coverage: {len(matched)}/{total_job_skills} "
                         f"required skills found ({pct}%).")

        strong_categories = []
        weak_categories = []
        for cat in job_cats:
            job_cat_skills = set(job_cats[cat])
            resume_cat_skills = set(resume_cats.get(cat, []))
            overlap = job_cat_skills & resume_cat_skills
            if len(overlap) == len(job_cat_skills) and len(job_cat_skills) > 0:
                strong_categories.append(cat)
            elif len(overlap) == 0 and len(job_cat_skills) > 0:
                weak_categories.append(cat)

        if strong_categories:
            parts.append(f"Strong alignment in: {', '.join(strong_categories[:3])}.")
        if weak_categories:
            parts.append(f"Gaps identified in: {', '.join(weak_categories[:3])}.")

        if experience_matches:
            parts.append(f"Resume addresses {len(experience_matches)} "
                         f"of the listed requirements/responsibilities.")

        if missing:
            top_missing = missing[:5]
            parts.append(f"Key skills to address: {', '.join(top_missing)}.")

        return " ".join(parts)

    def _generate_recommendation_reason(self, analyses: list) -> str:
        """Generate the reason for recommending the top resume."""
        if len(analyses) < 2:
            best = analyses[0]
            return (f"The {best['resume_label']} resume scored {best['match_score']}/10 "
                    f"with {len(best['skills_matched'])} matching skills.")

        best = analyses[0]
        second = analyses[1]
        diff = round(best["match_score"] - second["match_score"], 1)

        reason = (f"The {best['resume_label']} resume is recommended with a score "
                  f"of {best['match_score']}/10.")

        if diff > 0:
            reason += (f" It outperforms the {second['resume_label']} resume "
                       f"by {diff} points.")
        else:
            reason += (f" It ties with {second['resume_label']} but has "
                       f"better skill coverage.")

        skill_diff = len(best["skills_matched"]) - len(second["skills_matched"])
        if skill_diff > 0:
            reason += f" It matches {skill_diff} more required skills."

        return reason
