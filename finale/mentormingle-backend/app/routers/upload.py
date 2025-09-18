from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..auth import get_current_user
from ..models import User
import os
import uuid
from PIL import Image
import io

router = APIRouter(prefix="/upload", tags=["upload"])

UPLOAD_DIR = "uploads/profile_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Allowed image types
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

@router.post("/profile-image")
async def upload_profile_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Validate file type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400, 
            detail="File must be a valid image (JPEG, PNG, WebP)"
        )
    
    # Check file size
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must be less than 5MB"
        )
    
    try:
        # Generate unique filename
        file_extension = file.filename.split(".")[-1].lower()
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Process image
        image = Image.open(io.BytesIO(contents))
        
        # Convert to RGB if necessary (for JPEG)
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
        
        # Resize to 300x300 for profile pictures
        image = image.resize((300, 300), Image.Resampling.LANCZOS)
        image.save(file_path, optimize=True, quality=85)
        
        # Delete old profile image if exists
        if current_user.profile_image_url:
            old_file_path = current_user.profile_image_url.replace("/uploads/", "uploads/")
            if os.path.exists(old_file_path):
                os.remove(old_file_path)
        
        # Update user profile
        current_user.profile_image_url = f"/uploads/profile_images/{unique_filename}"
        db.commit()
        
        return {
            "message": "Profile image uploaded successfully",
            "profile_image_url": current_user.profile_image_url
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing image: {str(e)}"
        )

@router.delete("/profile-image")
async def delete_profile_image(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not current_user.profile_image_url:
        raise HTTPException(
            status_code=404,
            detail="No profile image to delete"
        )
    
    # Delete file from filesystem
    file_path = current_user.profile_image_url.replace("/uploads/", "uploads/")
    if os.path.exists(file_path):
        os.remove(file_path)
    
    # Remove from database
    current_user.profile_image_url = None
    db.commit()
    
    return {"message": "Profile image deleted successfully"}
