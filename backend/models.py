from sqlalchemy import Column, Integer, String, Text, Float
from database import Base

class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True)
    name = Column(String)
    file_path = Column(String)
    skills = Column(Text)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True)
    title = Column(String)
    description = Column(Text)
    url = Column(String)


class Result(Base):
    __tablename__ = "results"

    id = Column(Integer, primary_key=True)
    job_id = Column(Integer)
    resume_id = Column(Integer)
    score = Column(Float)
    missing_skills = Column(Text)