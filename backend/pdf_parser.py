# backend/pdf_parser.py
from pypdf import PdfReader
import re
import os


class PDFParser:
    @staticmethod
    def extract_text(file_path: str) -> str:
        """Extract text from a PDF file."""
        try:
            reader = PdfReader(file_path)
            text_parts = []

            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

            full_text = "\n".join(text_parts)
            return PDFParser._clean_text(full_text)
        except Exception as e:
            raise Exception(f"Failed to parse PDF: {str(e)}")

    @staticmethod
    def extract_text_from_bytes(file_bytes: bytes) -> str:
        """Extract text from PDF bytes."""
        import io
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            text_parts = []

            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

            full_text = "\n".join(text_parts)
            return PDFParser._clean_text(full_text)
        except Exception as e:
            raise Exception(f"Failed to parse PDF: {str(e)}")

    @staticmethod
    def _clean_text(text: str) -> str:
        """Clean extracted PDF text."""
        # FIX — Remove single-character spacing: "a g i l e" → "agile"
        text = re.sub(r'(?<=[A-Za-z]) (?=[A-Za-z])', '', text)
        # Fix hyphenated words broken across lines
        text = re.sub(r'(\w)-\n(\w)', r'\1\2', text)
        # Reduce excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        # Reduce excessive spaces
        text = re.sub(r' {2,}', ' ', text)
        # Normalize whitespace
        text = re.sub(r'[^\S\n]+', ' ', text)
        return text.strip()
    

    @staticmethod
    def detect_resume_type(text: str, filename: str) -> str:
        """Attempt to detect the type of resume based on content and filename."""
        filename_lower = filename.lower()
        text_lower = text.lower()

        # Check filename first
        type_keywords = {
            "business analyst": ["business analyst", "ba_", "ba-", "business_analyst"],
            "pmo": ["pmo", "project management office"],
            "project manager": ["project manager", "pm_", "pm-", "project_manager"],
            "it infrastructure": ["infrastructure", "it_infra", "it-infra", "sysadmin",
                                  "system admin", "network"],
            "software engineer": ["software", "developer", "engineer", "swe"],
            "data analyst": ["data analyst", "data_analyst", "analytics"],
            "devops": ["devops", "dev_ops", "sre", "platform"],
        }

        for label, keywords in type_keywords.items():
            for kw in keywords:
                if kw in filename_lower:
                    return label.title()

        # Check content
        content_signals = {
            "Business Analyst": [
                "business analysis", "requirements gathering", "stakeholder",
                "business requirements", "use cases", "process improvement",
                "gap analysis", "brd", "frd", "user stories", "acceptance criteria"
            ],
            "PMO": [
                "pmo", "project management office", "portfolio management",
                "governance", "project controls", "program management",
                "resource allocation", "project lifecycle"
            ],
            "Project Manager": [
                "project manager", "project management", "pmp", "scrum master",
                "agile", "waterfall", "gantt", "milestone", "deliverables"
            ],
            "IT Infrastructure Manager": [
                "infrastructure", "network", "server", "cloud infrastructure",
                "vmware", "active directory", "firewall", "cisco",
                "data center", "system administration", "itil"
            ],
            "Software Engineer": [
                "software development", "programming", "coding",
                "full stack", "frontend", "backend", "api development"
            ],
            "Data Analyst": [
                "data analysis", "sql", "tableau", "power bi",
                "data visualization", "statistical analysis"
            ],
        }

        scores = {}
        for label, signals in content_signals.items():
            score = sum(1 for signal in signals if signal in text_lower)
            scores[label] = score

        if scores:
            best = max(scores, key=scores.get)
            if scores[best] > 0:
                return best

        return "General Resume"