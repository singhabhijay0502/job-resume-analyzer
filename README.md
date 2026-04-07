# Job Resume Analyzer

A full-stack tool to scrape job descriptions and score multiple resumes against them — built to solve a real problem during my own job search.

## What it does

- Paste any job posting URL → automatically extracts the job description
- Upload multiple resume PDFs
- Scores each resume against the JD based on keyword and skills match
- Highlights gaps and matching skills per resume

## Tech Stack

- **Backend:** Python, FastAPI, PDF parsing
- **Frontend:** React, Tailwind CSS, Vite

## Why I built this

I was applying to 20+ roles and manually comparing my resume to each JD. Built this to automate that process and identify skill gaps faster.

## Run locally

```bash
# Backend
cd backend
pip install -r requirements.txt
python main.py

# Frontend
cd frontend
npm install
npm run dev
```
