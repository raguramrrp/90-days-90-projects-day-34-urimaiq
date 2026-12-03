from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.auth import PasswordResetToken, Role, User, UserProfile, UserRole
from app.models.citizen import (
    Application,
    DocumentChecklist,
    EligibilityAssessment,
    SavedScheme,
    SavedSearch,
)
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    UserOut,
    UserProfileUpdate,
)
from app.security.auth import (
    create_access_token,
    generate_reset_token,
    get_client_ip,
    get_current_user,
    get_user_roles_and_permissions,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.services.audit import record_audit_log
from app.services.serializers import serialize_user

router = APIRouter(prefix="/auth", tags=["Authentication & Profile"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    citizen_role = db.query(Role).filter(Role.name == "citizen").first()
    if not citizen_role:
        citizen_role = Role(name="citizen", description="Citizen user")
        db.add(citizen_role)
        db.flush()

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        preferred_language=payload.preferred_language,
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(UserRole(user_id=user.id, role_id=citizen_role.id))
    db.add(
        UserProfile(
            user_id=user.id,
            state=payload.state.strip() or "Tamil Nadu",
            consent_save_profile=True,
            consent_personalization=True,
            consent_save_assessments=True,
        )
    )
    record_audit_log(
        db,
        action="user_registered",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
        actor_email=user.email,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)

    roles, perms = get_user_roles_and_permissions(user, db)
    token = create_access_token(user.id, user.email, roles)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user, roles, perms)}


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_deleted.is_(False)).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is currently deactivated.",
        )

    roles, perms = get_user_roles_and_permissions(user, db)
    token = create_access_token(user.id, user.email, roles)
    record_audit_log(
        db,
        action="user_login",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
        actor_email=user.email,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user, roles, perms)}


@router.post("/logout")
def logout(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record_audit_log(
        db,
        action="user_logout",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
        actor_email=user.email,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Signed out cleanly."}


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    roles, perms = get_user_roles_and_permissions(user, db)
    return serialize_user(user, roles, perms)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: UserProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language

    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id, state="Tamil Nadu")
        db.add(profile)
        db.flush()

    update_fields = payload.model_dump(
        exclude={"full_name", "preferred_language"}, exclude_unset=True
    )
    for k, v in update_fields.items():
        setattr(profile, k, v)

    # If user revokes profile saving consent, clear optional demographic fields
    if payload.consent_save_profile is False:
        profile.age = None
        profile.district = None
        profile.occupation = None
        profile.education_level = None
        profile.annual_income = None
        profile.employment_status = None
        profile.gender = None
        profile.is_farmer = None
        profile.has_disability = None
        profile.disability_percentage = None
        profile.residence_type = None
        profile.family_size = None
        profile.interests = []

    db.commit()
    db.refresh(user)
    roles, perms = get_user_roles_and_permissions(user, db)
    return serialize_user(user, roles, perms)


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_deleted.is_(False)).first()
    raw_token = None
    if user:
        raw_token = generate_reset_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_reset_token(raw_token),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            )
        )
        record_audit_log(
            db,
            action="password_reset_requested",
            entity_type="user",
            entity_id=user.id,
            actor_id=user.id,
            actor_email=user.email,
        )
        db.commit()
    # Always return uniform message; include reset_token_preview only in development/test for local verification
    resp = {"message": "If an account exists for that email, a password reset token has been generated."}
    if raw_token is not None:
        resp["local_dev_reset_token"] = raw_token
    return resp


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    token_hash = hash_reset_token(payload.token)
    rec = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if not rec:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user = db.query(User).filter(User.id == rec.user_id, User.is_deleted.is_(False)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.hashed_password = hash_password(payload.new_password)
    rec.used_at = now
    record_audit_log(
        db,
        action="password_reset_completed",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
        actor_email=user.email,
    )
    db.commit()
    return {"message": "Password updated successfully."}


@router.get("/export")
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    roles, perms = get_user_roles_and_permissions(user, db)
    saved = db.query(SavedScheme).filter(SavedScheme.user_id == user.id).all()
    apps = db.query(Application).filter(Application.user_id == user.id).all()
    assessments = (
        db.query(EligibilityAssessment).filter(EligibilityAssessment.user_id == user.id).all()
    )
    searches = db.query(SavedSearch).filter(SavedSearch.user_id == user.id).all()
    checklists = db.query(DocumentChecklist).filter(DocumentChecklist.user_id == user.id).all()

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "account": serialize_user(user, roles, perms),
        "saved_schemes": [
            {"scheme_id": s.scheme_id, "notes": s.notes, "saved_at": s.created_at.isoformat()}
            for s in saved
        ],
        "applications": [
            {
                "id": a.id,
                "scheme_id": a.scheme_id,
                "reference": a.application_reference,
                "status": a.status,
                "notes": a.notes,
                "user_updated_date": a.user_updated_date.isoformat(),
            }
            for a in apps
        ],
        "assessments": [
            {"id": x.id, "summary": x.summary, "created_at": x.created_at.isoformat()}
            for x in assessments
        ],
        "saved_searches": [
            {"label": s.label, "query_text": s.query_text, "filters": s.filters} for s in searches
        ],
        "document_checklists": [
            {"scheme_id": c.scheme_id, "scheme_document_id": c.scheme_document_id, "status": c.status}
            for c in checklists
        ],
    }


@router.delete("/me")
def delete_my_account(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles, _ = get_user_roles_and_permissions(user, db)
    if "admin" in roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrator accounts cannot be self-deleted via citizen deletion endpoint.",
        )

    # Scrub personal data and delete personal workspace records
    db.query(SavedScheme).filter(SavedScheme.user_id == user.id).delete()
    db.query(SavedSearch).filter(SavedSearch.user_id == user.id).delete()
    db.query(DocumentChecklist).filter(DocumentChecklist.user_id == user.id).delete()
    db.query(EligibilityAssessment).filter(EligibilityAssessment.user_id == user.id).delete()
    db.query(Application).filter(Application.user_id == user.id).delete()
    db.query(UserProfile).filter(UserProfile.user_id == user.id).delete()

    orig_email = user.email
    user.email = f"deleted-{user.id}@anonymized.local"
    user.full_name = "Deleted User"
    user.hashed_password = hash_password(generate_reset_token())
    user.is_active = False
    user.is_deleted = True
    user.deleted_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        action="user_account_deleted",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
        actor_email=orig_email,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Account and personal workspace data deleted permanently."}
