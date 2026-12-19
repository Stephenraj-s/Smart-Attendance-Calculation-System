
import cv2
import numpy as np

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File
)

from sqlalchemy.orm import Session

from backend.app.database.connection import SessionLocal
from backend.app.core.dependencies import get_current_user
from backend.app.core.security import create_access_token

from backend.app.models.user import User
from backend.app.models.employee import Employee
from backend.app.models.biometric import BiometricCredential


router = APIRouter(
    prefix="/biometric",
    tags=["Biometric Authentication"]
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ==========================================
# FACE DETECTION AND EXTRACTION
# ==========================================

def extract_face(image_bytes):

    image_array = np.frombuffer(
        image_bytes,
        np.uint8
    )

    image = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    if image is None:

        raise HTTPException(
            status_code=400,
            detail="Invalid image file"
        )

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades +
        "haarcascade_frontalface_default.xml"
    )

    if cascade.empty():

        raise HTTPException(
            status_code=500,
            detail="Face detection model could not be loaded"
        )

    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80)
    )

    if len(faces) == 0:

        raise HTTPException(
            status_code=400,
            detail="No face detected. Please try again."
        )

    # Select largest detected face

    x, y, w, h = max(
        faces,
        key=lambda face: face[2] * face[3]
    )

    face = gray[
        y:y + h,
        x:x + w
    ]

    face = cv2.resize(
        face,
        (200, 200)
    )

    face = cv2.equalizeHist(face)

    return face


# ==========================================
# FACE ENROLLMENT
# ==========================================

@router.post("/face/enroll")
def enroll_face(

    image: UploadFile = File(...),

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    image_bytes = image.file.read()

    if not image_bytes:

        raise HTTPException(
            status_code=400,
            detail="Please upload a face image"
        )

    face = extract_face(image_bytes)

    success, encoded_face = cv2.imencode(
        ".png",
        face
    )

    if not success:

        raise HTTPException(
            status_code=500,
            detail="Face encoding failed"
        )

    biometric = db.query(
        BiometricCredential
    ).filter(
        BiometricCredential.employee_id ==
        current_user.employee_id
    ).first()

    if not biometric:

        biometric = BiometricCredential(
            employee_id=current_user.employee_id
        )

        db.add(biometric)

    biometric.face_encoding = encoded_face.tobytes()

    biometric.face_enrolled = True

    biometric.is_active = True

    db.commit()

    return {

        "message": "Face enrollment successful",

        "employee_id": current_user.employee_id,

        "face_enrolled": True

    }


# ==========================================
# FACE VERIFICATION
# ==========================================

@router.post("/face/verify")
def verify_face(

    employee_code: str,

    image: UploadFile = File(...),

    db: Session = Depends(get_db)

):

    # Find employee

    employee = db.query(
        Employee
    ).filter(
        Employee.employee_code == employee_code
    ).first()

    if not employee or not employee.is_active:

        raise HTTPException(
            status_code=404,
            detail="Employee not found or inactive"
        )

    # Find biometric record

    biometric = db.query(
        BiometricCredential
    ).filter(
        BiometricCredential.employee_id == employee.id,

        BiometricCredential.face_enrolled == True,

        BiometricCredential.is_active == True

    ).first()

    if not biometric or not biometric.face_encoding:

        raise HTTPException(
            status_code=404,
            detail="Face enrollment not found"
        )

    # Read uploaded image

    image_bytes = image.file.read()

    if not image_bytes:

        raise HTTPException(
            status_code=400,
            detail="Please upload a face image"
        )

    uploaded_face = extract_face(image_bytes)

    # Decode saved face

    saved_face_array = np.frombuffer(
        biometric.face_encoding,
        np.uint8
    )

    saved_face = cv2.imdecode(
        saved_face_array,
        cv2.IMREAD_GRAYSCALE
    )

    if saved_face is None:

        raise HTTPException(
            status_code=500,
            detail="Saved face data is invalid"
        )

    # LBPH face recognition

    recognizer = cv2.face.LBPHFaceRecognizer_create()

    recognizer.train(
        [saved_face],
        np.array([0], dtype=np.int32)
    )

    label, confidence = recognizer.predict(
        uploaded_face
    )

    # Prototype matching threshold

    if label != 0 or confidence > 65:

        raise HTTPException(
            status_code=401,
            detail="Face verification failed"
        )

    # Find associated user

    user = db.query(
        User
    ).filter(
        User.employee_id == employee.id
    ).first()

    if not user or not user.is_active:

        raise HTTPException(
            status_code=403,
            detail="User account is inactive or unavailable"
        )

    # ======================================
    # TEMPORARY FACE VERIFICATION TOKEN
    # ======================================

    face_token = create_access_token({

        "sub": user.username,

        "role": user.role,

        "purpose": "face_verified"

    })

    return {

        "message": "Face verification successful",

        "face_verified": True,

        "face_token": face_token,

        "employee_id": employee.id,

        "employee_name": employee.full_name,

        "next_step": "Windows Hello verification required"

    }
