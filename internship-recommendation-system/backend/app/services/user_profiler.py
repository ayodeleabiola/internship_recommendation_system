from typing import List, Dict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class UserProfiler:
    def __init__(self, db):
        self.db = db
        
    def calculate_skill_match_score(self, student_skills: List[str], 
                                   internship_skills: List[str]) -> float:
        if not student_skills or not internship_skills:
            return 0.0
        
        student_skills_set = set([s.lower() for s in student_skills])
        internship_skills_set = set([s.lower() for s in internship_skills])
        
        intersection = student_skills_set.intersection(internship_skills_set)
        match_score = len(intersection) / len(internship_skills_set)
        
        return match_score
    
    def calculate_cgpa_score(self, student_cgpa: float, min_cgpa: float) -> float:
        if student_cgpa >= min_cgpa:
            return 1.0
        else:
            return max(0, student_cgpa / min_cgpa)