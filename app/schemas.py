from pydantic import BaseModel, EmailStr, Field, field_validator
from decimal import Decimal


class UserCreate(BaseModel):
    full_name: str = Field(min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value):
        value = value.strip()
        
        if len(value) < 3:
            raise ValueError("Full name must contain at least 3 characters")

        return value


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class IncomeCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    source: str = Field(min_length=2, max_length=50)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("source")
    @classmethod
    def validate_source(cls, value):
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Source must contain at least 2 characters")

        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value):
        if value is not None:
            value = value.strip()
            return value or None

        return value


class ExpenseCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category: str = Field(min_length=2, max_length=50)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("category")
    @classmethod
    def validate_category(cls, value):
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Category must contain at least 2 characters")

        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value):
        if value is not None:
            value = value.strip()
            return value or None

        return value


class BudgetCreate(BaseModel):
    category: str = Field(min_length=2, max_length=50)
    monthly_limit: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2
    )

    @field_validator("category")
    @classmethod
    def validate_category(cls, value):
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Category must contain at least 2 characters")

        return value