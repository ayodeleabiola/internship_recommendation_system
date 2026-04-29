from typing import List, Dict
import numpy as np
from app.config import Config
from app.services.bert_matcher import BERTMatcher
from app.services.user_profiler import UserProfiler
import logging

logger = logging.getLogger(__name__)

class RecommendationEngine:
    def __init__(self, db):
        self.db = db
        self.bert_matcher = BERTMatcher()
        self.user_profiler = UserProfiler(db)
        
    async def get_recommendations(self, student_id: str, top_k: int = None) -> List[Dict]:
        """Main recommendation method - PREDICTION happens here"""
        
        if top_k is None:
            top_k = Config.TOP_K_RECOMMENDATIONS
            
        # 1. Get student data
        student = await self.db.students.find_one({"_id": student_id})
        if not student:
            return []
        
        # 2. Generate student embedding using BERT
        student_text = self.bert_matcher.create_student_profile_text(student)
        student_embedding = self.bert_matcher.generate_embedding(student_text)
        
        # 3. Get all active internships
        internships = await self.db.internships.find({"is_active": True}).to_list(None)
        
        # 4. PREDICTION: Calculate scores for each internship
        recommendations = []
        for internship in internships:
            # Generate internship embedding
            internship_text = self.bert_matcher.create_internship_text(internship)
            internship_embedding = self.bert_matcher.generate_embedding(internship_text)
            
            # Calculate different matching scores
            semantic_score = self.bert_matcher.compute_similarity(
                student_embedding, 
                internship_embedding
            )
            
            skill_score = self.user_profiler.calculate_skill_match_score(
                student.get("skills", []),
                internship.get("skills_required", [])
            )
            
            cgpa_score = self.user_profiler.calculate_cgpa_score(
                student.get("cgpa", 0),
                internship.get("min_cgpa", 0)
            )
            
            # Combine scores using weights (HYBRID RECOMMENDATION)
            weights = Config.WEIGHTS
            total_score = (
                weights["semantic_similarity"] * semantic_score +
                weights["skill_match"] * skill_score +
                weights["cgpa_match"] * cgpa_score
            )
            
            # Store prediction
            recommendations.append({
                "internship_id": str(internship["_id"]),
                "internship": internship,
                "total_score": total_score,  # FINAL PREDICTION SCORE
                "scores": {
                    "semantic": semantic_score,
                    "skill_match": skill_score,
                    "cgpa_match": cgpa_score
                }
            })
        
        # 5. SORT: Rank recommendations by score (highest first)
        recommendations.sort(key=lambda x: x["total_score"], reverse=True)
        
        # 6. Return top K recommendations
        return recommendations[:top_k]