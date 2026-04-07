# backend/scraper.py
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
import re
import time


# Garbage/error patterns that indicate scraping failed
GARBAGE_PATTERNS = re.compile(
    r'(job (has been|is) (filled|closed|expired|removed)|'
    r'no longer available|position (has been|is) filled|'
    r'this job is not available|page not found|404|'
    r'we\'re sorry|application is closed)',
    re.I
)

# Bad titles that indicate cookie banner or error page was captured
BAD_TITLE_PATTERNS = re.compile(
    r'(cookie|privacy|consent|sign in|log in|404|error|access denied|'
    r'just a moment|attention required|cloudflare|verify you are human)',
    re.I
)


class JobScraper:
    def __init__(self):
        self.ua = UserAgent()

    def _get_headers(self):
        return {
            "User-Agent": self.ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

    def scrape(self, url: str) -> dict:
        """Main scraping method - tries requests first, falls back to Playwright."""
        url_lower = url.lower()

        # Sites known to need JS rendering - go straight to Playwright
        js_heavy_sites = [
            "linkedin.com", "hpe.com", "capgemini.com", "workday.com",
            "myworkdayjobs.com", "taleo.net", "successfactors", "icims.com",
            "smartrecruiters.com", "jobvite.com", "oracle.com/careers",
            "clinisys.com",
        ]

        needs_js = any(site in url_lower for site in js_heavy_sites)

        try:
            if needs_js:
                result = self._scrape_with_playwright(url)
            else:
                # Try requests first
                result = self._scrape_with_requests(url)
                # If garbage detected, retry with Playwright
                if self._is_garbage(result.get("description", "")):
                    result = self._scrape_with_playwright(url)

            # Final garbage check
            if self._is_garbage(result.get("description", "")):
                raise Exception(
                    "Could not extract job description from this page. "
                    "The job may have been removed, or the site requires login. "
                    "Please use 'Paste Text' mode instead."
                )

            return result

        except Exception as e:
            raise Exception(str(e))

    def _is_garbage(self, text: str) -> bool:
        """Check if extracted text is garbage/error page."""
        if not text or len(text) < 100:
            return True
        if GARBAGE_PATTERNS.search(text[:500]):
            return True
        job_signals = re.compile(
            r'(responsibilit|qualif|experience|skill|requirement|role|position|'
            r'job description|what you|we are looking|about the)',
            re.I
        )
        if not job_signals.search(text):
            return True
        return False

    def _scrape_with_playwright(self, url: str) -> dict:
        """Scrape using Playwright async API wrapped for sync use."""
        import asyncio
        import nest_asyncio
        nest_asyncio.apply()
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(self._scrape_with_playwright_async(url))

    async def _scrape_with_playwright_async(self, url: str) -> dict:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise Exception("Playwright not installed.")

        url_lower = url.lower()
        is_linkedin = "linkedin.com" in url_lower

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=self.ua.random,
                viewport={"width": 1280, "height": 800},
                locale="en-US",
            )
            page = await context.new_page()

            try:
                await page.goto(url, wait_until="networkidle", timeout=45000)
                await page.wait_for_timeout(3000)

                # --- Dismiss LinkedIn login modal ---
                if is_linkedin:
                    linkedin_dismiss_selectors = [
                        "button[aria-label='Dismiss']",
                        "button.modal__dismiss",
                        "button[data-tracking-control-name='public_jobs_contextual-sign-in-modal_modal_dismiss']",
                        "button.sign-in-modal__outlet-btn",
                        "icon[class*='dismiss']",
                        "button:has-text('×')",
                    ]
                    for selector in linkedin_dismiss_selectors:
                        try:
                            btn = page.locator(selector).first
                            if await btn.is_visible(timeout=2000):
                                await btn.click()
                                await page.wait_for_timeout(1500)
                                break
                        except Exception:
                            continue

                    # Wait for JD to be visible after modal close
                    try:
                        await page.wait_for_selector(
                            "[class*='description']", timeout=5000
                        )
                    except Exception:
                        pass

                # --- Dismiss cookie banners (non-LinkedIn) ---
                else:
                    cookie_buttons = [
                        "button:has-text('Accept All')",
                        "button:has-text('Accept all')",
                        "button:has-text('Accept Cookies')",
                        "button:has-text('Accept')",
                        "button:has-text('I agree')",
                        "button:has-text('Agree')",
                        "button:has-text('Reject All')",
                        "button:has-text('Got it')",
                        "[id*='cookie'] button",
                        "[class*='cookie'] button",
                        "[id*='consent'] button",
                    ]
                    for selector in cookie_buttons:
                        try:
                            btn = page.locator(selector).first
                            if await btn.is_visible(timeout=1000):
                                await btn.click()
                                await page.wait_for_timeout(1500)
                                break
                        except Exception:
                            continue

                # Wait for job content to load
                await page.wait_for_timeout(2000)

                for selector in [
                    "[class*='job-description']",
                    "[class*='jobDescription']",
                    "[class*='job-detail']",
                    "main", "article",
                ]:
                    try:
                        await page.wait_for_selector(selector, timeout=3000)
                        break
                    except Exception:
                        continue

                html = await page.content()
                page_title = await page.title()
            finally:
                await browser.close()

        soup = BeautifulSoup(html, "lxml")

        for tag in soup.find_all(["script", "style", "nav", "footer",
                                   "header", "aside", "iframe", "noscript", "button"]):
            tag.decompose()

        # Extract job title
        job_title = ""

        # Try og:title first
        og_title = soup.find("meta", {"property": "og:title"})
        if og_title:
            candidate = og_title.get("content", "").strip()
            # LinkedIn og:title format: "Company hiring Role in Location | LinkedIn"
            if candidate and not BAD_TITLE_PATTERNS.search(candidate):
                # Clean up LinkedIn style titles
                candidate = re.sub(r'\s*\|\s*LinkedIn$', '', candidate)
                candidate = re.sub(r'^.+ hiring ', '', candidate)
                candidate = re.sub(r' in .+$', '', candidate)
                job_title = candidate.strip()

        # Fallback to h1/h2
        if not job_title:
            for selector in ["h1", "h2"]:
                el = soup.find(selector)
                if el:
                    candidate = el.get_text(strip=True)
                    if candidate and len(candidate) > 3 and not BAD_TITLE_PATTERNS.search(candidate):
                        job_title = candidate
                        break

        # Last resort: page title
        if not job_title and page_title and not BAD_TITLE_PATTERNS.search(page_title):
            job_title = page_title.split(" - ")[0].split(" | ")[0].strip()

        # Extract company
        company = ""
        og_site = soup.find("meta", {"property": "og:site_name"})
        if og_site:
            company = og_site.get("content", "").strip()
            if company.lower() == "linkedin":
                company = ""  # Don't use LinkedIn as company name

        if not company:
            # For LinkedIn, try to get company from page
            if is_linkedin:
                company_el = soup.find("a", {"class": re.compile(r"company|employer", re.I)})
                if not company_el:
                    company_el = soup.find("span", {"class": re.compile(r"company|employer", re.I)})
                if company_el:
                    company = company_el.get_text(strip=True)

        if not company and " - " in page_title:
            company = page_title.split(" - ")[-1].strip()
        if not company and " | " in page_title:
            company = page_title.split(" | ")[-1].strip()
        if company.lower() == "linkedin":
            company = ""

        # Extract description
        description = ""

        if is_linkedin:
            # LinkedIn-specific description selectors
            linkedin_desc_selectors = [
                "div.show-more-less-html__markup",
                "[class*='description__text']",
                "[class*='job-description']",
                "section.description",
                "[class*='show-more-less-html']",
            ]
            for sel in linkedin_desc_selectors:
                try:
                    el = soup.select_one(sel)
                    if el and len(el.get_text(strip=True)) > 100:
                        description = el.get_text(separator="\n", strip=True)
                        break
                except Exception:
                    continue

        if len(description) < 200:
            # Generic selectors
            desc_selectors = [
                {"class_": re.compile(r"job.?desc|jobDesc|job-detail|posting-desc|job-content", re.I)},
                {"id": re.compile(r"job.?desc|jobDesc|job-detail|job-content", re.I)},
                {"itemprop": "description"},
            ]
            for sel in desc_selectors:
                el = soup.find("div", **sel) or soup.find("section", **sel)
                if el and len(el.get_text(strip=True)) > 200:
                    description = el.get_text(separator="\n", strip=True)
                    break

        # Fallback to main content
        if len(description) < 200:
            main = soup.find("main") or soup.find("article") or soup.find("body")
            if main:
                description = main.get_text(separator="\n", strip=True)

        description = self._clean_text(description)
        return self._build_result(job_title, company, description, soup)

    def _scrape_with_requests(self, url: str) -> dict:
        """Scrape using requests+BeautifulSoup for static sites."""
        url_lower = url.lower()

        response = requests.get(url, headers=self._get_headers(), timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "lxml")

        if "greenhouse.io" in url_lower or "boards.greenhouse" in url_lower:
            return self._scrape_greenhouse(url, soup)
        elif "lever.co" in url_lower:
            return self._scrape_lever(url, soup)
        elif "indeed.com" in url_lower:
            return self._scrape_indeed(url, soup)
        else:
            return self._scrape_generic(url, soup)

    def _scrape_greenhouse(self, url: str, soup: BeautifulSoup) -> dict:
        title_el = soup.find("h1", class_="app-title") or soup.find("h1")
        title = title_el.get_text(strip=True) if title_el else ""

        company_el = soup.find("span", class_="company-name") or \
                     soup.find("meta", {"property": "og:site_name"})
        company = ""
        if company_el:
            company = company_el.get("content", "") if company_el.name == "meta" \
                else company_el.get_text(strip=True)

        desc_el = soup.find("div", id="content") or \
                  soup.find("div", class_=re.compile("content|description"))
        description = desc_el.get_text(separator="\n", strip=True) if desc_el \
            else self._extract_main_content(soup)

        return self._build_result(title, company, description, soup)

    def _scrape_lever(self, url: str, soup: BeautifulSoup) -> dict:
        title_el = soup.find("h2") or soup.find("h1")
        title = title_el.get_text(strip=True) if title_el else ""

        company = ""
        title_tag = soup.find("title")
        if title_tag and " - " in title_tag.get_text():
            company = title_tag.get_text().split(" - ")[-1].strip()

        sections = soup.find_all("div", class_=re.compile("section|content"))
        description = "\n\n".join(s.get_text(separator="\n", strip=True)
                                   for s in sections) \
            if sections else self._extract_main_content(soup)

        return self._build_result(title, company, description, soup)

    def _scrape_indeed(self, url: str, soup: BeautifulSoup) -> dict:
        title_el = soup.find("h1", class_=re.compile("jobTitle|title"))
        title = title_el.get_text(strip=True) if title_el else ""

        company_el = soup.find("div", attrs={"data-company-name": True}) or \
                     soup.find("span", class_=re.compile("company"))
        company = company_el.get_text(strip=True) if company_el else ""

        desc_el = soup.find("div", id="jobDescriptionText") or \
                  soup.find("div", class_=re.compile("jobDescription"))
        description = desc_el.get_text(separator="\n", strip=True) if desc_el \
            else self._extract_main_content(soup)

        return self._build_result(title, company, description, soup)

    def _scrape_generic(self, url: str, soup: BeautifulSoup) -> dict:
        title = ""
        for selector in ["h1", "h2", "title"]:
            el = soup.find(selector)
            if el:
                title = el.get_text(strip=True)
                break

        company = ""
        og_site = soup.find("meta", {"property": "og:site_name"})
        if og_site:
            company = og_site.get("content", "")

        description = ""
        desc_patterns = [
            {"id": re.compile(r"job.?desc|description|content|posting", re.I)},
            {"class_": re.compile(r"job.?desc|description|content|posting|details", re.I)},
            {"itemprop": "description"},
        ]
        for pattern in desc_patterns:
            el = soup.find("div", **pattern) or soup.find("section", **pattern)
            if el:
                description = el.get_text(separator="\n", strip=True)
                if len(description) > 200:
                    break

        if not description:
            description = self._extract_main_content(soup)

        return self._build_result(title, company, description, soup)

    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        for tag in soup.find_all(["script", "style", "nav", "footer",
                                   "header", "aside", "iframe", "noscript"]):
            tag.decompose()

        main = soup.find("main") or soup.find("article") or soup.find("body")
        if main:
            text = main.get_text(separator="\n", strip=True)
        else:
            text = soup.get_text(separator="\n", strip=True)

        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)

    def _build_result(self, title: str, company: str, description: str,
                      soup: BeautifulSoup) -> dict:
        raw_text = soup.get_text(separator="\n", strip=True) if soup else description
        description = self._clean_text(description)

        if not description or len(description) < 50:
            description = self._clean_text(raw_text)

        return {
            "title": title[:200] if title else "Unknown Position",
            "company": company[:100] if company else "Unknown Company",
            "description": description,
            "raw_text": raw_text[:10000],
        }

    def _clean_text(self, text: str) -> str:
        if not text:
            return ""
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        lines = text.split('\n')
        filtered = []
        skip_patterns = re.compile(
            r'^(cookie|privacy policy|accept all|accept cookies|terms of use|sign in|'
            r'log in|create account|subscribe|newsletter|follow us|'
            r'share this|apply now|easy apply|save job|loading\.\.\.|'
            r'join now|join to apply|first name|last name|email|password)$',
            re.I
        )
        for line in lines:
            if not skip_patterns.search(line.strip()):
                filtered.append(line)
        return '\n'.join(filtered).strip()
