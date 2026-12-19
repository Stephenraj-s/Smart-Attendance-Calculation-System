
import json

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from webauthn import (
    generate_registration_options,
    verify_registration_response,
    generate_authentication_options,
    verify_authentication_response,
    options_to_json,
    base64url_to_bytes
)

from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    AuthenticatorAttachment,
    ResidentKeyRequirement,
    UserVerificationRequirement,
    PublicKeyCredentialDescriptor
)

from backend.app.database.connection import SessionLocal

from backend.app.core.dependencies import get_current_user

from backend.app.core.security import create_access_token

from backend.app.models.user import User

from backend.app.models.employee import Employee

from backend.app.models.passkey import (
    PasskeyCredential,
    WebAuthnChallenge
)


router = APIRouter(
    prefix="/webauthn",
    tags=["Passkey Authentication"]
)


# ==========================================
# CONFIGURATION
# ==========================================

RP_ID = "localhost"
RP_NAME = "Smart Attendance System"
ORIGIN = "http://localhost:5173"

CHALLENGE_EXPIRY_MINUTES = 5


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
# CHALLENGE MANAGEMENT
# ==========================================

def save_challenge(
    db,
    user_id,
    challenge,
    purpose
):

    # Remove previous challenges for this user and purpose

    db.query(WebAuthnChallenge).filter(
        WebAuthnChallenge.user_id == user_id,
        WebAuthnChallenge.purpose == purpose
    ).delete(synchronize_session=False)

    new_challenge = WebAuthnChallenge(
        user_id=user_id,
        challenge=challenge,
        purpose=purpose,
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(minutes=CHALLENGE_EXPIRY_MINUTES)
        )
    )

    db.add(new_challenge)

    db.commit()


def get_challenge(
    db,
    user_id,
    purpose
):

    challenge_record = db.query(
        WebAuthnChallenge
    ).filter(
        WebAuthnChallenge.user_id == user_id,
        WebAuthnChallenge.purpose == purpose
    ).order_by(
        WebAuthnChallenge.id.desc()
    ).first()

    if not challenge_record:

        raise HTTPException(
            status_code=400,
            detail="Challenge not found. Please try again."
        )

    expiry = challenge_record.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if expiry < datetime.now(timezone.utc):

        db.delete(challenge_record)
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Challenge expired. Please try again."
        )

    return challenge_record


# ==========================================
# PASSKEY REGISTRATION OPTIONS
# ==========================================

@router.post("/register/options")
def register_options(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    existing_credentials = db.query(
        PasskeyCredential
    ).filter(
        PasskeyCredential.user_id == current_user.id
    ).all()

    exclude_credentials = [
        PublicKeyCredentialDescriptor(
            id=credential.credential_id
        )
        for credential in existing_credentials
    ]

    options = generate_registration_options(

        rp_id=RP_ID,

        rp_name=RP_NAME,

        user_id=str(current_user.id).encode("utf-8"),

        user_name=current_user.username,

        user_display_name=current_user.username,

        authenticator_selection=AuthenticatorSelectionCriteria(

            authenticator_attachment=AuthenticatorAttachment.PLATFORM,

            resident_key=ResidentKeyRequirement.REQUIRED,

            user_verification=UserVerificationRequirement.REQUIRED
        ),

        exclude_credentials=exclude_credentials
    )

    save_challenge(
        db=db,
        user_id=current_user.id,
        challenge=options.challenge,
        purpose="registration"
    )

    return json.loads(
        options_to_json(options)
    )


# ==========================================
# VERIFY PASSKEY REGISTRATION
# ==========================================

@router.post("/register/verify")
def register_verify(
    credential: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    challenge_record = get_challenge(
        db,
        current_user.id,
        "registration"
    )

    try:

        verification = verify_registration_response(

            credential=credential,

            expected_challenge=challenge_record.challenge,

            expected_rp_id=RP_ID,

            expected_origin=ORIGIN,

            require_user_verification=True
        )

    except Exception as error:

        db.delete(challenge_record)
        db.commit()

        raise HTTPException(
            status_code=400,
            detail=f"Passkey registration failed: {str(error)}"
        )

    # Prevent duplicate credential registration

    existing = db.query(
        PasskeyCredential
    ).filter(
        PasskeyCredential.credential_id ==
        verification.credential_id
    ).first()

    if existing:

        db.delete(challenge_record)
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="This passkey is already registered"
        )

    new_credential = PasskeyCredential(

        user_id=current_user.id,

        credential_id=verification.credential_id,

        public_key=verification.credential_public_key,

        sign_count=verification.sign_count
    )

    db.add(new_credential)

    db.delete(challenge_record)

    db.commit()

    return {
        "message": "Passkey registered successfully",
        "passkey_registered": True,
        "user_id": current_user.id
    }


# ==========================================
# PASSKEY LOGIN OPTIONS
# ==========================================

@router.post("/login/options")
def login_options(
    username: str,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.username == username
    ).first()

    if not user or not user.is_active:

        raise HTTPException(
            status_code=404,
            detail="User not found or inactive"
        )

    employee = db.query(Employee).filter(
        Employee.id == user.employee_id
    ).first()

    if not employee or not employee.is_active:

        raise HTTPException(
            status_code=403,
            detail="Employee account is inactive"
        )

    credentials = db.query(
        PasskeyCredential
    ).filter(
        PasskeyCredential.user_id == user.id
    ).all()

    if not credentials:

        raise HTTPException(
            status_code=404,
            detail="No passkey registered for this account"
        )

    allow_credentials = [
        PublicKeyCredentialDescriptor(
            id=credential.credential_id
        )
        for credential in credentials
    ]

    options = generate_authentication_options(

        rp_id=RP_ID,

        allow_credentials=allow_credentials,

        user_verification=UserVerificationRequirement.REQUIRED
    )

    save_challenge(
        db=db,
        user_id=user.id,
        challenge=options.challenge,
        purpose="authentication"
    )

    return json.loads(
        options_to_json(options)
    )


# ==========================================
# VERIFY PASSKEY LOGIN
# ==========================================

@router.post("/login/verify")
def login_verify(
    username: str,
    credential: dict,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.username == username
    ).first()

    if not user or not user.is_active:

        raise HTTPException(
            status_code=401,
            detail="Invalid account"
        )

    employee = db.query(Employee).filter(
        Employee.id == user.employee_id
    ).first()

    if not employee or not employee.is_active:

        raise HTTPException(
            status_code=403,
            detail="Employee account is inactive"
        )

    challenge_record = get_challenge(
        db,
        user.id,
        "authentication"
    )

    try:

        credential_id = base64url_to_bytes(
            credential.get("id", "")
        )

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Invalid passkey credential ID"
        )

    saved_credential = db.query(
        PasskeyCredential
    ).filter(
        PasskeyCredential.user_id == user.id,
        PasskeyCredential.credential_id == credential_id
    ).first()

    if not saved_credential:

        raise HTTPException(
            status_code=401,
            detail="Passkey not recognized"
        )

    try:

        verification = verify_authentication_response(

            credential=credential,

            expected_challenge=challenge_record.challenge,

            expected_rp_id=RP_ID,

            expected_origin=ORIGIN,

            credential_public_key=saved_credential.public_key,

            credential_current_sign_count=saved_credential.sign_count,

            require_user_verification=True
        )

    except Exception as error:

        db.delete(challenge_record)
        db.commit()

        raise HTTPException(
            status_code=401,
            detail=f"Passkey authentication failed: {str(error)}"
        )

    # Update authenticator signature counter

    saved_credential.sign_count = verification.new_sign_count

    db.delete(challenge_record)

    db.commit()

    # Generate existing JWT token

    access_token = create_access_token({
        "sub": user.username,
        "role": user.role
    })

    return {

        "message": "Passkey authentication successful",

        "access_token": access_token,

        "token_type": "bearer",

        "user_id": user.id,

        "employee_id": employee.id,

        "employee_name": employee.full_name,

        "username": user.username,

        "role": user.role
    }


# ==========================================
# VIEW REGISTERED PASSKEYS
# ==========================================

@router.get("/credentials")
def get_passkeys(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    credentials = db.query(
        PasskeyCredential
    ).filter(
        PasskeyCredential.user_id == current_user.id
    ).all()

    return {

        "total_passkeys": len(credentials),

        "passkeys": [
            {
                "id": item.id,
                "created_at": item.created_at
            }
            for item in credentials
        ]
    }


# ==========================================
# DELETE A PASSKEY
# ==========================================

@router.delete("/credentials/{credential_id}")
def delete_passkey(
    credential_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    credential = db.query(
        PasskeyCredential
    ).filter(
        PasskeyCredential.id == credential_id,
        PasskeyCredential.user_id == current_user.id
    ).first()

    if not credential:

        raise HTTPException(
            status_code=404,
            detail="Passkey not found"
        )

    db.delete(credential)

    db.commit()

    return {
        "message": "Passkey deleted successfully"
    }
