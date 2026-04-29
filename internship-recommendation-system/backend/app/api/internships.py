from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from pydantic import BaseModel
from app.database import Database
from app.auth import require_role, get_current_user_full   # add this line
from app.models.internship import Internship, InternshipBase
from app.auth import require_role
from datetime import datetime

router = APIRouter(prefix="/internships", tags=["internships"])

# ------------------------------------------------------------------
# Public endpoints
# ------------------------------------------------------------------
@router.get("/")
async def get_internships():
    db = Database.get_db()
    internships = []
    async for internship in db.internships.find({"is_active": True}):
        internship["_id"] = str(internship["_id"])
        internships.append(internship)
    return internships

@router.get("/{internship_id}")
async def get_internship(internship_id: str):
    db = Database.get_db()
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(400, "Invalid internship ID")
    internship = await db.internships.find_one({"_id": ObjectId(internship_id)})
    if not internship:
        raise HTTPException(404, "Internship not found")
    internship["_id"] = str(internship["_id"])
    return internship

# ------------------------------------------------------------------
# Protected endpoints (admin / manager)
# ------------------------------------------------------------------
@router.post("/", dependencies=[Depends(require_role(["admin", "manager"]))])
async def create_internship(internship: InternshipBase):
    db = Database.get_db()
    internship_dict = internship.dict()
    internship_dict["created_at"] = datetime.utcnow()
    result = await db.internships.insert_one(internship_dict)
    internship_dict["_id"] = str(result.inserted_id)
    return internship_dict

@router.put("/{internship_id}", dependencies=[Depends(require_role(["admin", "manager"]))])
async def update_internship(internship_id: str, internship: InternshipBase):
    db = Database.get_db()
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(400, "Invalid internship ID")
    result = await db.internships.update_one(
        {"_id": ObjectId(internship_id)},
        {"$set": internship.dict()}
    )
    if result.matched_count == 0:
        raise HTTPException(404, "Internship not found")
    return {"message": "Internship updated"}

@router.delete("/{internship_id}", dependencies=[Depends(require_role(["admin"]))])
async def delete_internship(internship_id: str):
    db = Database.get_db()
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(400, "Invalid internship ID")
    result = await db.internships.delete_one({"_id": ObjectId(internship_id)})
    if result.deleted_count == 0:
        raise HTTPException(404, "Internship not found")
    return {"message": "Internship deleted"}

# ------------------------------------------------------------------
# Admin‑only endpoints
# ------------------------------------------------------------------
@router.get("/admin/users", dependencies=[Depends(require_role(["admin"]))])
async def get_all_users():
    db = Database.get_db()
    users = []
    async for user in db.students.find():
        user["_id"] = str(user["_id"])
        user.pop("hashed_password", None)
        users.append(user)
    return users

# ---- NEW: update user role ----
class RoleUpdate(BaseModel):
    role: str

@router.put("/{internship_id}", dependencies=[Depends(require_role(["admin", "manager"]))])
async def update_internship(internship_id: str, internship: InternshipBase, current_user=Depends(get_current_user_full)):
    db = Database.get_db()
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(400, "Invalid internship ID")
    existing = await db.internships.find_one({"_id": ObjectId(internship_id)})
    if not existing:
        raise HTTPException(404, "Internship not found")
    if current_user.get("role") != "admin" and existing.get("created_by") != current_user["_id"]:
        raise HTTPException(403, "You can only edit your own internships")
    update_data = internship.dict(exclude_unset=True)   # only fields that were sent
    await db.internships.update_one({"_id": ObjectId(internship_id)}, {"$set": update_data})
    return {"message": "Internship updated"}