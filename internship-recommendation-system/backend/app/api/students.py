from fastapi import APIRouter, HTTPException
from bson import ObjectId
from app.database import Database
from app.models.student import Student, StudentBase
from datetime import datetime

# Create router instance
router = APIRouter(prefix="/students", tags=["students"])

@router.get("/")
async def get_students():
    db = Database.get_db()
    students = []
    async for student in db.students.find():
        student["_id"] = str(student["_id"])
        students.append(student)
    return students

@router.get("/{student_id}")
async def get_student(student_id: str):
    db = Database.get_db()
    if not ObjectId.is_valid(student_id):
        raise HTTPException(400, "Invalid student ID")
    
    student = await db.students.find_one({"_id": ObjectId(student_id)})
    if not student:
        raise HTTPException(404, "Student not found")
    
    student["_id"] = str(student["_id"])
    return student

@router.post("/")
async def create_student(student: StudentBase):
    db = Database.get_db()
    student_dict = student.model_dump()
    student_dict["created_at"] = datetime.utcnow()
    student_dict["updated_at"] = datetime.utcnow()
    
    result = await db.students.insert_one(student_dict)
    student_dict["_id"] = str(result.inserted_id)
    
    return student_dict

@router.put("/{student_id}")
async def update_student(student_id: str, student: StudentBase):
    db = Database.get_db()
    if not ObjectId.is_valid(student_id):
        raise HTTPException(400, "Invalid student ID")
    
    update_data = student.model_dump()
    update_data["updated_at"] = datetime.utcnow()
    
    result = await db.students.update_one(
        {"_id": ObjectId(student_id)},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(404, "Student not found")
    
    return {"message": "Student updated successfully"}