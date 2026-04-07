# backend/main.py

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
import json

from scraper import JobScraper
from pdf_parser import PDFParser
from analyzer import ResumeAnalyzer, extract_skills_from_text, flatten_skills

from database import engine, Base, SessionLocal
from models import Resume

app = FastAPI(title="Job Resume Analyzer", version="1.0.0")

Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

RESUMES_DIR = os.path.join(os.path.dirname(__file__), "resumes")
os.makedirs(RESUMES_DIR, exist_ok=True)

scraper = JobScraper()
pdf_parser = PDFParser()
analyzer = ResumeAnalyzer()

uploaded_resumes: dict[str, dict] = {}


def load_resumes_from_db():
    db = SessionLocal()
    resumes = db.query(Resume).all()

    uploaded_resumes.clear()

    for r in resumes:
        try:
            with open(r.file_path, "rb") as f:
                contents = f.read()

            text = pdf_parser.extract_text_from_bytes(contents)

            uploaded_resumes[str(r.id)] = {
                "id": str(r.id),
                "filename": r.name,
                "label": r.name,
                "text": text,
                "size": len(contents),
            }

        except Exception as e:
            print(f"Error loading resume {r.name}: {e}")

    db.close()
    print(f"Loaded {len(uploaded_resumes)} resumes")


@app.on_event("startup")
def startup_event():
    print("Loading resumes from database...")
    load_resumes_from_db()


@app.get("/")
async def root():
    return {"message": "Job Resume Analyzer API", "version": "1.0.0"}


@app.post("/api/scrape-job")
async def scrape_job(url: str = Form(...)):
    try:
        result = scraper.scrape(url)

        if not result["description"] or len(result["description"]) < 30:
            raise HTTPException(
                status_code=422,
                detail="Could not extract meaningful content from the URL."
            )

        return {
            "success": True,
            "data": {
                "title": result["title"],
                "company": result["company"],
                "description": result["description"][:8000],
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/parse-job-text")
async def parse_job_text(
    text: str = Form(...),
    title: str = Form(""),
    company: str = Form("")
):

    if len(text.strip()) < 30:
        raise HTTPException(status_code=422, detail="Job description too short.")

    skills = extract_skills_from_text(text)

    return {
        "success": True,
        "data": {
            "title": title or "Manual Job",
            "company": company or "Unknown Company",
            "description": text.strip()[:8000],
            "detected_skills": flatten_skills(skills),
        }
    }


@app.post("/api/upload-resume")
async def upload_resume(file: UploadFile = File(...), label: str = Form("")):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files supported.")

    contents = await file.read()

    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large")

    file_path = os.path.join(RESUMES_DIR, file.filename)

    with open(file_path, "wb") as f:
        f.write(contents)

    text = pdf_parser.extract_text_from_bytes(contents)

    if len(text.strip()) < 50:
        raise HTTPException(status_code=422, detail="Could not extract text")

    if not label:
        label = pdf_parser.detect_resume_type(text, file.filename)

    skills = extract_skills_from_text(text)

    db = SessionLocal()

    new_resume = Resume(
        name=file.filename,
        file_path=file_path,
        skills=json.dumps(flatten_skills(skills))
    )

    db.add(new_resume)
    db.commit()
    db.refresh(new_resume)
    db.close()

    resume_id = str(new_resume.id)

    uploaded_resumes[resume_id] = {
        "id": resume_id,
        "filename": file.filename,
        "label": label,
        "text": text,
        "size": len(contents),
    }

    return {
        "success": True,
        "data": {
            "id": resume_id,
            "filename": file.filename,
            "label": label,
        }
    }


@app.get("/api/resumes")
async def list_resumes():

    db = SessionLocal()
    resumes = db.query(Resume).all()

    data = []

    for r in resumes:
        data.append({
            "id": r.id,
            "filename": r.name,
            "label": r.name
        })

    db.close()

    return {"success": True, "data": data}


@app.post("/api/analyze")
async def analyze_resumes(
    job_description: str = Form(...),
    job_title: str = Form(""),
    job_company: str = Form(""),
    resume_ids: str = Form("")
):

    if len(job_description.strip()) < 30:
        raise HTTPException(status_code=422, detail="Job description too short.")

    ids = [rid.strip() for rid in resume_ids.split(",") if rid.strip()]

    resumes_to_analyze = []

    if ids:
        for rid in ids:
            if rid in uploaded_resumes:
                resumes_to_analyze.append(uploaded_resumes[rid])
    else:
        resumes_to_analyze = list(uploaded_resumes.values())

    if not resumes_to_analyze:
        raise HTTPException(status_code=400, detail="No resumes uploaded.")

    results = analyzer.analyze(
        job_text=job_description,
        resumes=[
            {
                "filename": r["filename"],
                "label": r["label"],
                "text": r["text"],
            }
            for r in resumes_to_analyze
        ]
    )

    return {
        "success": True,
        "data": {
            "job_title": job_title,
            "job_company": job_company,
            "recommended_resume": results["recommended_resume"],
            "recommended_score": results["recommended_score"],
            "all_analyses": results["all_analyses"],
        }
    }


@app.post("/api/clear")
async def clear_all():
    load_resumes_from_db()
    return {"success": True}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)