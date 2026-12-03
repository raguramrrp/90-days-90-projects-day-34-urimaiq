from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    preferred_language: str = Field(default="en", pattern="^(en|ta)$")
    state: str = Field(default="Tamil Nadu", max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|ta)$")
    age: Optional[int] = Field(default=None, ge=0, le=120)
    state: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    occupation: Optional[str] = Field(default=None, max_length=120)
    education_level: Optional[str] = Field(default=None, max_length=120)
    annual_income: Optional[float] = Field(default=None, ge=0, le=100000000)
    employment_status: Optional[str] = Field(default=None, max_length=100)
    gender: Optional[str] = Field(default=None, max_length=50)
    is_farmer: Optional[bool] = None
    has_disability: Optional[bool] = None
    disability_percentage: Optional[int] = Field(default=None, ge=0, le=100)
    residence_type: Optional[str] = Field(default=None, pattern="^(urban|rural)$")
    family_size: Optional[int] = Field(default=None, ge=1, le=30)
    interests: Optional[List[str]] = None
    consent_save_profile: Optional[bool] = None
    consent_personalization: Optional[bool] = None
    consent_save_assessments: Optional[bool] = None
    notification_preferences: Optional[Dict[str, Any]] = None

    @field_validator("occupation", "district", "education_level", mode="before")
    @classmethod
    def strip_strings(cls, v: Any) -> Any:
        if isinstance(v, str):
            v = v.strip()
            return v or None
        return v


class UserProfileOut(BaseModel):
    age: Optional[int] = None
    state: str
    district: Optional[str] = None
    occupation: Optional[str] = None
    education_level: Optional[str] = None
    annual_income: Optional[float] = None
    employment_status: Optional[str] = None
    gender: Optional[str] = None
    is_farmer: Optional[bool] = None
    has_disability: Optional[bool] = None
    disability_percentage: Optional[int] = None
    residence_type: Optional[str] = None
    family_size: Optional[int] = None
    interests: List[str] = []
    consent_save_profile: bool
    consent_personalization: bool
    consent_save_assessments: bool
    notification_preferences: Dict[str, Any] = {}


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    preferred_language: str
    roles: List[str]
    permissions: List[str]
    profile: Optional[UserProfileOut] = None
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
