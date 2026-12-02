from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import IntegrityError

import importlib
import pytest

from app import auth, models
from app.security import hash_token
from app.main import app
from app.database import Base, get_db


# Disable rate limiting for the general test suite
app.state.limiter.enabled = False


# Create a separate in-memory test database
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)

Base.metadata.create_all(bind=test_engine)


# Override the application's database dependency
def override_get_db():
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


# =========================
# BASIC API TESTS
# =========================

def test_openapi_schema():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "paths" in response.json()


def test_profile_requires_authentication():
    response = client.get("/profile")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_user_registration():
    response = client.post(
        "/register",
        json={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 201
    assert response.json()["message"] == "User registered successfully"
    assert response.json()["email"] == "test@example.com"


def test_duplicate_email_registration():
    response = client.post(
        "/register",
        json={
            "full_name": "Another User",
            "email": "test@example.com",
            "password": "AnotherPassword123"
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


def test_user_login():
    response = client.post(
        "/login",
        data={
            "username": "test@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_with_wrong_password():
    response = client.post(
        "/login",
        data={
            "username": "test@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_authenticated_profile_access():
    login_response = client.post(
        "/login",
        data={
            "username": "test@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/profile",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


# =========================
# INCOME TESTS
# =========================

def test_create_income_requires_authentication():
    response = client.post(
        "/income",
        json={
            "amount": 50000,
            "source": "Allowance",
            "description": "Monthly allowance"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_create_income():
    token = get_test_token()

    response = client.post(
        "/income",
        json={
            "amount": 50000,
            "source": "Allowance",
            "description": "Monthly allowance"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 201


def test_get_income():
    token = get_test_token()

    response = client.get(
        "/income",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["source"] == "Allowance"


def test_get_single_income():
    token = get_test_token()

    response = client.get(
        "/income/1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["source"] == "Allowance"
    assert response.json()["amount"] == 50000


def test_update_income():
    token = get_test_token()

    response = client.put(
        "/income/1",
        json={
            "amount": 75000,
            "source": "Scholarship",
            "description": "Updated scholarship payment"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_delete_income():
    token = get_test_token()

    response = client.delete(
        "/income/1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_create_income_with_invalid_amount():
    token = get_test_token()

    response = client.post(
        "/income",
        json={
            "amount": -5000,
            "source": "Food",
            "description": "Invalid income"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


# =========================
# EXPENSE TESTS
# =========================

def test_create_expense_requires_authentication():
    response = client.post(
        "/expenses",
        json={
            "amount": 15000,
            "category": "Transportation",
            "description": "Transport to university"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_create_expense():
    token = get_test_token()

    response = client.post(
        "/expenses",
        json={
            "amount": 15000,
            "category": "Transportation",
            "description": "Transport to university"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 201


def test_get_expenses():
    token = get_test_token()

    response = client.get(
        "/expenses",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["category"] == "Transportation"


def test_get_single_expense():
    token = get_test_token()

    response = client.get(
        "/expenses/1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["category"] == "Transportation"
    assert response.json()["amount"] == 15000


def test_update_expense():
    token = get_test_token()

    response = client.put(
        "/expenses/1",
        json={
            "amount": 20000,
            "category": "Food",
            "description": "Updated food expense"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_delete_expense():
    token = get_test_token()

    response = client.delete(
        "/expenses/1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_create_expense_with_invalid_amount():
    token = get_test_token()

    response = client.post(
        "/expenses",
        json={
            "amount": -5000,
            "category": "Food",
            "description": "Invalid expense"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


# =========================
# BUDGET TESTS
# =========================

def test_create_budget():
    token = get_test_token()

    response = client.post(
        "/budgets",
        json={
            "category": "Transportation",
            "monthly_limit": 30000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 201
    assert response.json()["category"] == "Transportation"
    assert response.json()["monthly_limit"] == 30000


def test_get_budgets():
    token = get_test_token()

    response = client.get(
        "/budgets",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["category"] == "Transportation"


def test_get_single_budget():
    token = get_test_token()

    response = client.get(
        "/budgets/1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["category"] == "Transportation"
    assert response.json()["monthly_limit"] == 30000


def test_update_budget():
    token = get_test_token()

    response = client.put(
        "/budgets/1",
        json={
            "category": "Transportation",
            "monthly_limit": 40000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["monthly_limit"] == 40000


def test_create_duplicate_budget():
    token = get_test_token()

    response = client.post(
        "/budgets",
        json={
            "category": "Transportation",
            "monthly_limit": 50000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "A budget for this category already exists"


def test_update_budget_to_duplicate_category():
    token = get_test_token()

    client.post(
        "/budgets",
        json={
            "category": "Food",
            "monthly_limit": 20000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    response = client.put(
        "/budgets/2",
        json={
            "category": "Transportation",
            "monthly_limit": 25000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "A budget for this category already exists"


def test_delete_budget():
    token = get_test_token()

    response = client.delete(
        "/budgets/1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_create_budget_with_invalid_limit():
    token = get_test_token()

    response = client.post(
        "/budgets",
        json={
            "category": "Books",
            "monthly_limit": -10000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_budget_analysis():
    token = get_test_token()

    response = client.get(
        "/budgets/analysis",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_budget_analysis_requires_authentication():
    response = client.get("/budgets/analysis")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


# =========================
# CROSS-USER ACCESS TESTS
# =========================

def test_user_cannot_access_another_users_income():
    first_token = get_test_token()

    income_response = client.post(
        "/income",
        json={
            "amount": 50000,
            "source": "Salary",
            "description": "First user's income"
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    income_id = income_response.json()["income_id"]

    client.post(
        "/register",
        json={
            "full_name": "Second User",
            "email": "second@example.com",
            "password": "SecondPassword123"
        }
    )

    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.get(
        f"/income/{income_id}",
        headers={"Authorization": f"Bearer {second_token}"}
    )

    assert response.status_code == 404


def test_user_cannot_access_another_users_expense():
    first_token = get_test_token()

    expense_response = client.post(
        "/expenses",
        json={
            "amount": 10000,
            "category": "Food",
            "description": "First user's expense"
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    expense_id = expense_response.json()["expense_id"]

    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.get(
        f"/expenses/{expense_id}",
        headers={"Authorization": f"Bearer {second_token}"}
    )

    assert response.status_code == 404


def test_user_cannot_access_another_users_budget():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.get(
        "/budgets/2",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_user_cannot_update_another_users_budget():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.put(
        "/budgets/2",
        json={
            "category": "Entertainment",
            "monthly_limit": 50000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_budget():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.delete(
        "/budgets/2",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_user_cannot_update_another_users_income():
    first_token = get_test_token()

    income_response = client.post(
        "/income",
        json={
            "amount": 60000,
            "source": "Freelance",
            "description": "Freelance payment"
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    income_id = income_response.json()["income_id"]

    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.put(
        f"/income/{income_id}",
        json={
            "amount": 90000,
            "source": "Business",
            "description": "Unauthorized modification"
        },
        headers={"Authorization": f"Bearer {second_token}"}
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_income():
    first_token = get_test_token()

    income_response = client.post(
        "/income",
        json={
            "amount": 45000,
            "source": "Consulting",
            "description": "Consulting payment"
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    income_id = income_response.json()["income_id"]

    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.delete(
        f"/income/{income_id}",
        headers={"Authorization": f"Bearer {second_token}"}
    )

    assert response.status_code == 404


def test_user_cannot_update_another_users_expense():
    first_token = get_test_token()

    expense_response = client.post(
        "/expenses",
        json={
            "amount": 12000,
            "category": "Transport",
            "description": "Transport expense"
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    expense_id = expense_response.json()["expense_id"]

    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.put(
        f"/expenses/{expense_id}",
        json={
            "amount": 25000,
            "category": "Food",
            "description": "Unauthorized modification"
        },
        headers={"Authorization": f"Bearer {second_token}"}
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_expense():
    first_token = get_test_token()

    expense_response = client.post(
        "/expenses",
        json={
            "amount": 8000,
            "category": "Books",
            "description": "Study materials"
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    expense_id = expense_response.json()["expense_id"]

    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.delete(
        f"/expenses/{expense_id}",
        headers={"Authorization": f"Bearer {second_token}"}
    )

    assert response.status_code == 404


# =========================
# VALIDATION TESTS
# =========================

def test_registration_with_invalid_email():
    response = client.post(
        "/register",
        json={
            "full_name": "Invalid User",
            "email": "not-an-email",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 422


def test_registration_with_short_password():
    response = client.post(
        "/register",
        json={
            "full_name": "Short Password User",
            "email": "shortpassword@example.com",
            "password": "123"
        }
    )

    assert response.status_code == 422


def test_registration_with_long_password():
    response = client.post(
        "/register",
        json={
            "full_name": "Long Password User",
            "email": "longpassword@example.com",
            "password": "A" * 129
        }
    )

    assert response.status_code == 422


def test_registration_with_blank_full_name():
    response = client.post(
        "/register",
        json={
            "full_name": "   ",
            "email": "blankname@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 422


def test_registration_with_short_full_name():
    response = client.post(
        "/register",
        json={
            "full_name": "Jo",
            "email": "shortname@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 422


def test_registration_with_long_full_name():
    response = client.post(
        "/register",
        json={
            "full_name": "A" * 101,
            "email": "longname@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 422


# =========================
# ADDITIONAL API TESTS
# =========================

def get_test_token(email="test@example.com", password="TestPassword123"):
    response = client.post(
        "/login",
        data={
            "username": email,
            "password": password
        }
    )

    return response.json()["access_token"]


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_login_with_nonexistent_email():
    response = client.post(
        "/login",
        data={
            "username": "unknown@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_without_credentials():
    response = client.post("/login", data={})

    assert response.status_code == 422


def test_create_income_with_zero_amount():
    token = get_test_token()

    response = client.post(
        "/income",
        json={
            "amount": 0,
            "source": "Salary"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_income_with_blank_source():
    token = get_test_token()

    response = client.post(
        "/income",
        json={
            "amount": 5000,
            "source": "   "
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_income_with_long_source():
    token = get_test_token()

    response = client.post(
        "/income",
        json={
            "amount": 5000,
            "source": "A" * 51
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_expense_with_zero_amount():
    token = get_test_token()

    response = client.post(
        "/expenses",
        json={
            "amount": 0,
            "category": "Food"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_expense_with_blank_category():
    token = get_test_token()

    response = client.post(
        "/expenses",
        json={
            "amount": 5000,
            "category": "   "
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_expense_with_long_category():
    token = get_test_token()

    response = client.post(
        "/expenses",
        json={
            "amount": 5000,
            "category": "A" * 51
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_budget_with_zero_limit():
    token = get_test_token()

    response = client.post(
        "/budgets",
        json={
            "category": "Books",
            "monthly_limit": 0
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_budget_with_blank_category():
    token = get_test_token()

    response = client.post(
        "/budgets",
        json={
            "category": "   ",
            "monthly_limit": 10000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_budget_category_duplicate_is_case_insensitive():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    first_response = client.post(
        "/budgets",
        json={
            "category": "Entertainment",
            "monthly_limit": 20000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/budgets",
        json={
            "category": "entertainment",
            "monthly_limit": 30000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert second_response.status_code == 400


# =========================
# DASHBOARD AUTHENTICATION TESTS
# =========================

def test_dashboard_requires_authentication():
    response = client.get("/dashboard")

    assert response.status_code == 401


def test_income_breakdown_requires_authentication():
    response = client.get("/dashboard/income-breakdown")

    assert response.status_code == 401


def test_expense_breakdown_requires_authentication():
    response = client.get("/dashboard/expense-breakdown")

    assert response.status_code == 401


def test_monthly_income_requires_authentication():
    response = client.get("/dashboard/monthly-income")

    assert response.status_code == 401


def test_monthly_expenses_requires_authentication():
    response = client.get("/dashboard/monthly-expenses")

    assert response.status_code == 401


def test_monthly_summary_requires_authentication():
    response = client.get("/dashboard/monthly-summary")

    assert response.status_code == 401


# =========================
# FINANCIAL VALIDATION TESTS
# =========================

def test_create_income_with_negative_amount():
    token = get_test_token()

    response = client.post(
        "/income",
        json={
            "amount": -5000,
            "source": "Allowance",
            "description": "Invalid income"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_income_with_too_many_decimal_places():
    token = get_test_token()

    response = client.post(
        "/income",
        json={
            "amount": "1500.999",
            "source": "Allowance"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_income_with_excessive_amount():
    token = get_test_token()

    response = client.post(
        "/income",
        json={
            "amount": "12345678901.00",
            "source": "Allowance"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_expense_with_negative_amount():
    token = get_test_token()

    response = client.post(
        "/expenses",
        json={
            "amount": -2000,
            "category": "Food",
            "description": "Invalid expense"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_expense_with_too_many_decimal_places():
    token = get_test_token()

    response = client.post(
        "/expenses",
        json={
            "amount": "2500.999",
            "category": "Food"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_create_budget_with_excessive_monthly_limit():
    token = get_test_token()

    response = client.post(
        "/budgets",
        json={
            "category": "Education",
            "monthly_limit": "12345678901.00"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


# =========================
# USER DATA ISOLATION TESTS
# =========================

def test_user_cannot_see_another_users_income_in_list():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.get(
        "/income",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json() == []


def test_user_cannot_see_another_users_expenses_in_list():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.get(
        "/expenses",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json() == []


def test_dashboard_only_returns_authenticated_users_data():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.get(
        "/dashboard",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_income"] == 0
    assert data["total_expenses"] == 0
    assert data["balance"] == 0


def test_income_breakdown_is_empty_for_user_without_income():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.get(
        "/dashboard/income-breakdown",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json() == []


def test_expense_breakdown_is_empty_for_user_without_expenses():
    token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    response = client.get(
        "/dashboard/expense-breakdown",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json() == []


# =========================
# DATE TESTS
# =========================

def test_created_income_has_date_received():
    token = get_test_token()

    create_response = client.post(
        "/income",
        json={
            "amount": 15000,
            "source": "Test Income"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert create_response.status_code == 201

    income_id = create_response.json()["income_id"]

    response = client.get(
        f"/income/{income_id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["date_received"] is not None


def test_created_expense_has_date_spent():
    token = get_test_token()

    create_response = client.post(
        "/expenses",
        json={
            "amount": 5000,
            "category": "Test Expense"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert create_response.status_code == 201

    expense_id = create_response.json()["expense_id"]

    response = client.get(
        f"/expenses/{expense_id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["date_spent"] is not None


# =========================
# NONEXISTENT RECORD TESTS
# =========================

def test_get_nonexistent_income():
    token = get_test_token()

    response = client.get(
        "/income/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_get_nonexistent_expense():
    token = get_test_token()

    response = client.get(
        "/expenses/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_get_nonexistent_budget():
    token = get_test_token()

    response = client.get(
        "/budgets/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_update_nonexistent_income():
    token = get_test_token()

    response = client.put(
        "/income/99999",
        json={
            "amount": 10000,
            "source": "Salary"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_update_nonexistent_expense():
    token = get_test_token()

    response = client.put(
        "/expenses/99999",
        json={
            "amount": 5000,
            "category": "Food"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_update_nonexistent_budget():
    token = get_test_token()

    response = client.put(
        "/budgets/99999",
        json={
            "category": "Education",
            "monthly_limit": 20000
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_delete_nonexistent_income():
    token = get_test_token()

    response = client.delete(
        "/income/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_delete_nonexistent_expense():
    token = get_test_token()

    response = client.delete(
        "/expenses/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


def test_delete_nonexistent_budget():
    token = get_test_token()

    response = client.delete(
        "/budgets/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


# =========================
# JWT AUTHENTICATION TESTS
# =========================

def test_profile_rejects_invalid_token():
    response = client.get(
        "/profile",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401


def test_profile_rejects_expired_token():
    import jwt
    from datetime import datetime, timedelta, timezone
    from app.auth import SECRET_KEY, ALGORITHM

    expired_token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/profile",
        headers={"Authorization": f"Bearer {expired_token}"}
    )

    assert response.status_code == 401


def test_profile_rejects_invalid_token_subject():
    import jwt
    from app.auth import SECRET_KEY, ALGORITHM

    token = jwt.encode(
        {"sub": "invalid-user-id"},
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/profile",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401


def test_profile_rejects_token_for_nonexistent_user():
    import jwt
    from app.auth import SECRET_KEY, ALGORITHM

    token = jwt.encode(
        {"sub": "99999"},
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/profile",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401


# =========================
# COMBINED CROSS-USER TESTS
# =========================

def test_user_cannot_access_update_or_delete_another_users_income():
    first_token = get_test_token()
    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    created = client.post(
        "/income",
        json={
            "amount": 50000,
            "source": "Salary"
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    assert created.status_code == 201

    income_id = created.json()["income_id"]

    headers = {"Authorization": f"Bearer {second_token}"}

    assert client.get(
        f"/income/{income_id}",
        headers=headers
    ).status_code == 404

    assert client.put(
        f"/income/{income_id}",
        json={
            "amount": 60000,
            "source": "Updated Salary"
        },
        headers=headers
    ).status_code == 404

    assert client.delete(
        f"/income/{income_id}",
        headers=headers
    ).status_code == 404

    assert client.get(
        f"/income/{income_id}",
        headers={"Authorization": f"Bearer {first_token}"}
    ).status_code == 200


def test_user_cannot_access_update_or_delete_another_users_expense():
    first_token = get_test_token()
    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    created = client.post(
        "/expenses",
        json={
            "amount": 5000,
            "category": "Food"
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    assert created.status_code == 201

    expense_id = created.json()["expense_id"]

    headers = {"Authorization": f"Bearer {second_token}"}

    assert client.get(
        f"/expenses/{expense_id}",
        headers=headers
    ).status_code == 404

    assert client.put(
        f"/expenses/{expense_id}",
        json={
            "amount": 7000,
            "category": "Transport"
        },
        headers=headers
    ).status_code == 404

    assert client.delete(
        f"/expenses/{expense_id}",
        headers=headers
    ).status_code == 404

    assert client.get(
        f"/expenses/{expense_id}",
        headers={"Authorization": f"Bearer {first_token}"}
    ).status_code == 200


def test_user_cannot_access_update_or_delete_another_users_budget():
    first_token = get_test_token()
    second_token = get_test_token(
        "second@example.com",
        "SecondPassword123"
    )

    created = client.post(
        "/budgets",
        json={
            "category": "Books",
            "monthly_limit": 20000
        },
        headers={"Authorization": f"Bearer {first_token}"}
    )

    assert created.status_code == 201

    budget_id = created.json()["budget_id"]

    headers = {"Authorization": f"Bearer {second_token}"}

    assert client.get(
        f"/budgets/{budget_id}",
        headers=headers
    ).status_code == 404

    assert client.put(
        f"/budgets/{budget_id}",
        json={
            "category": "Books",
            "monthly_limit": 30000
        },
        headers=headers
    ).status_code == 404

    assert client.delete(
        f"/budgets/{budget_id}",
        headers=headers
    ).status_code == 404

    assert client.get(
        f"/budgets/{budget_id}",
        headers={"Authorization": f"Bearer {first_token}"}
    ).status_code == 200


# =========================
# MONTHLY DASHBOARD TESTS
# =========================

def test_monthly_dashboard_aggregation():
    from datetime import datetime
    from decimal import Decimal

    token = get_test_token()

    db = TestingSessionLocal()

    try:
        db.add_all([
            models.Income(
                amount=Decimal("100.00"),
                source="Test Monthly Income",
                user_id=1,
                date_received=datetime(2024, 1, 10)
            ),
            models.Income(
                amount=Decimal("50.00"),
                source="Test Monthly Income",
                user_id=1,
                date_received=datetime(2024, 1, 20)
            ),
            models.Expense(
                amount=Decimal("30.00"),
                category="Test Monthly Expense",
                user_id=1,
                date_spent=datetime(2024, 1, 15)
            ),
            models.Income(
                amount=Decimal("200.00"),
                source="Test Monthly Income",
                user_id=1,
                date_received=datetime(2024, 2, 10)
            ),
            models.Expense(
                amount=Decimal("40.00"),
                category="Test Monthly Expense",
                user_id=1,
                date_spent=datetime(2024, 3, 10)
            )
        ])

        db.commit()

    finally:
        db.close()

    headers = {"Authorization": f"Bearer {token}"}

    income_response = client.get(
        "/dashboard/monthly-income",
        headers=headers
    )

    assert income_response.status_code == 200

    income_data = {
        item["month"]: item["total_income"]
        for item in income_response.json()
    }

    assert income_data["2024-01"] == 150
    assert income_data["2024-02"] == 200

    expense_response = client.get(
        "/dashboard/monthly-expenses",
        headers=headers
    )

    assert expense_response.status_code == 200

    expense_data = {
        item["month"]: item["total_expenses"]
        for item in expense_response.json()
    }

    assert expense_data["2024-01"] == 30
    assert expense_data["2024-03"] == 40

    summary_response = client.get(
        "/dashboard/monthly-summary",
        headers=headers
    )

    assert summary_response.status_code == 200

    summary_data = {
        item["month"]: item
        for item in summary_response.json()
    }

    assert summary_data["2024-01"]["total_income"] == 150
    assert summary_data["2024-01"]["total_expenses"] == 30
    assert summary_data["2024-01"]["balance"] == 120

    assert summary_data["2024-02"]["total_income"] == 200
    assert summary_data["2024-02"]["total_expenses"] == 0
    assert summary_data["2024-02"]["balance"] == 200

    assert summary_data["2024-03"]["total_income"] == 0
    assert summary_data["2024-03"]["total_expenses"] == 40
    assert summary_data["2024-03"]["balance"] == -40

    months = [
        item["month"]
        for item in summary_response.json()
    ]

    assert months == sorted(months)


# =========================
# DATABASE ERROR TESTS
# =========================

def test_registration_integrity_error(monkeypatch):
    def forced_integrity_error(self):
        raise IntegrityError(
            "forced error",
            {},
            Exception("duplicate")
        )

    monkeypatch.setattr(Session, "commit", forced_integrity_error)

    response = client.post(
        "/register",
        json={
            "full_name": "Integrity Test",
            "email": "integrity_test@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


def test_registration_unexpected_error(monkeypatch):
    def forced_error(self):
        raise RuntimeError("forced commit failure")

    monkeypatch.setattr(Session, "commit", forced_error)

    with pytest.raises(RuntimeError, match="forced commit failure"):
        client.post(
            "/register",
            json={
                "full_name": "Unexpected Test",
                "email": "unexpected_test@example.com",
                "password": "TestPassword123"
            }
        )


@pytest.mark.parametrize(
    "operation",
    [
        "create_income",
        "update_income",
        "delete_income",
        "create_expense",
        "update_expense",
        "delete_expense",
        "create_budget",
        "update_budget",
        "delete_budget"
    ]
)
def test_database_errors_trigger_rollback(monkeypatch, operation):
    token = get_test_token()
    headers = {"Authorization": f"Bearer {token}"}

    income_data = {
        "amount": "100.00",
        "source": "Test Salary",
        "description": "Testing rollback"
    }

    expense_data = {
        "amount": "50.00",
        "category": "Test Food",
        "description": "Testing rollback"
    }

    budget_data = {
        "category": f"Test Emergency {operation}",
        "monthly_limit": "5000.00"
    }

    if operation in ("update_income", "delete_income"):
        response = client.post(
            "/income",
            json=income_data,
            headers=headers
        )

        assert response.status_code == 201
        record_id = response.json()["income_id"]

    elif operation in ("update_expense", "delete_expense"):
        response = client.post(
            "/expenses",
            json=expense_data,
            headers=headers
        )

        assert response.status_code == 201
        record_id = response.json()["expense_id"]

    elif operation in ("update_budget", "delete_budget"):
        response = client.post(
            "/budgets",
            json=budget_data,
            headers=headers
        )

        assert response.status_code == 201
        record_id = response.json()["budget_id"]

    def forced_error(self):
        raise RuntimeError("forced commit failure")

    monkeypatch.setattr(Session, "commit", forced_error)

    with pytest.raises(RuntimeError, match="forced commit failure"):

        if operation == "create_income":
            client.post(
                "/income",
                json=income_data,
                headers=headers
            )

        elif operation == "update_income":
            client.put(
                f"/income/{record_id}",
                json=income_data,
                headers=headers
            )

        elif operation == "delete_income":
            client.delete(
                f"/income/{record_id}",
                headers=headers
            )

        elif operation == "create_expense":
            client.post(
                "/expenses",
                json=expense_data,
                headers=headers
            )

        elif operation == "update_expense":
            client.put(
                f"/expenses/{record_id}",
                json=expense_data,
                headers=headers
            )

        elif operation == "delete_expense":
            client.delete(
                f"/expenses/{record_id}",
                headers=headers
            )

        elif operation == "create_budget":
            client.post(
                "/budgets",
                json=budget_data,
                headers=headers
            )

        elif operation == "update_budget":
            client.put(
                f"/budgets/{record_id}",
                json={
                    "category": f"Updated Emergency {operation}",
                    "monthly_limit": "7000.00"
                },
                headers=headers
            )

        elif operation == "delete_budget":
            client.delete(
                f"/budgets/{record_id}",
                headers=headers
            )


# =========================
# SCHEMA TESTS
# =========================

def test_income_description_explicitly_none():
    from app.schemas import IncomeCreate

    income = IncomeCreate(
        amount="100.00",
        source="Salary",
        description=None
    )

    assert income.description is None


def test_expense_description_explicitly_none():
    from app.schemas import ExpenseCreate

    expense = ExpenseCreate(
        amount="50.00",
        category="Food",
        description=None
    )

    assert expense.description is None


def test_database_dependency_generator():
    db_generator = get_db()

    db = next(db_generator)

    assert db is not None

    db_generator.close()


# =========================
# CROSS-USER RECORD PROTECTION
# =========================

def test_cross_user_record_access_protection():
    user_a_token = get_test_token()

    user_b_token = get_test_token(
        email="second@example.com",
        password="SecondPassword123"
    )

    user_a_headers = {
        "Authorization": f"Bearer {user_a_token}"
    }

    user_b_headers = {
        "Authorization": f"Bearer {user_b_token}"
    }

    income_response = client.post(
        "/income",
        json={
            "amount": "5000.00",
            "source": "Security Test",
            "description": "Private income"
        },
        headers=user_a_headers
    )

    income_id = income_response.json()["income_id"]

    expense_response = client.post(
        "/expenses",
        json={
            "amount": "1000.00",
            "category": "Security Test",
            "description": "Private expense"
        },
        headers=user_a_headers
    )

    expense_id = expense_response.json()["expense_id"]

    budget_response = client.post(
        "/budgets",
        json={
            "category": "Cross User Security",
            "monthly_limit": "10000.00"
        },
        headers=user_a_headers
    )

    budget_id = budget_response.json()["budget_id"]

    assert client.get(
        f"/income/{income_id}",
        headers=user_b_headers
    ).status_code == 404

    assert client.put(
        f"/income/{income_id}",
        json={
            "amount": "9000.00",
            "source": "Hacked",
            "description": "Modified"
        },
        headers=user_b_headers
    ).status_code == 404

    assert client.delete(
        f"/income/{income_id}",
        headers=user_b_headers
    ).status_code == 404

    assert client.get(
        f"/expenses/{expense_id}",
        headers=user_b_headers
    ).status_code == 404

    assert client.put(
        f"/expenses/{expense_id}",
        json={
            "amount": "9000.00",
            "category": "Hacked",
            "description": "Modified"
        },
        headers=user_b_headers
    ).status_code == 404

    assert client.delete(
        f"/expenses/{expense_id}",
        headers=user_b_headers
    ).status_code == 404

    assert client.get(
        f"/budgets/{budget_id}",
        headers=user_b_headers
    ).status_code == 404

    assert client.put(
        f"/budgets/{budget_id}",
        json={
            "category": "Hacked Budget",
            "monthly_limit": "50000.00"
        },
        headers=user_b_headers
    ).status_code == 404

    assert client.delete(
        f"/budgets/{budget_id}",
        headers=user_b_headers
    ).status_code == 404

    assert client.get(
        f"/income/{income_id}",
        headers=user_a_headers
    ).status_code == 200

    assert client.get(
        f"/expenses/{expense_id}",
        headers=user_a_headers
    ).status_code == 200

    assert client.get(
        f"/budgets/{budget_id}",
        headers=user_a_headers
    ).status_code == 200


# =========================
# RATE LIMITING TEST
# =========================

def test_login_rate_limit():
    registration = client.post(
        "/register",
        json={
            "full_name": "Rate Limit User",
            "email": "ratelimit@example.com",
            "password": "RateLimitPassword123"
        }
    )

    assert registration.status_code == 201

    rate_limit_client = TestClient(
        app,
        client=("192.0.2.55", 50000)
    )

    app.state.limiter.enabled = True

    try:
        for _ in range(5):
            response = rate_limit_client.post(
                "/login",
                data={
                    "username": "ratelimit@example.com",
                    "password": "RateLimitPassword123"
                }
            )

            assert response.status_code == 200

        response = rate_limit_client.post(
            "/login",
            data={
                "username": "ratelimit@example.com",
                "password": "RateLimitPassword123"
            }
        )

        assert response.status_code == 429

    finally:
        app.state.limiter.enabled = False
        rate_limit_client.close()


# =========================
# LOGOUT AND TOKEN REVOCATION TESTS
# =========================

def test_successful_logout_and_token_revocation():
    registration = client.post(
        "/register",
        json={
            "full_name": "Logout Test User",
            "email": "logouttest@example.com",
            "password": "LogoutTestPassword123"
        }
    )

    assert registration.status_code == 201

    token = get_test_token(
        email="logouttest@example.com",
        password="LogoutTestPassword123"
    )

    headers = {
        "Authorization": f"Bearer {token}"
    }

    response = client.post("/logout", headers=headers)

    assert response.status_code == 200
    assert response.json()["message"] == "Logout successful"

    profile_response = client.get("/profile", headers=headers)

    assert profile_response.status_code == 401


def test_logout_rejects_already_revoked_token():
    registration = client.post(
        "/register",
        json={
            "full_name": "Duplicate Logout User",
            "email": "duplicatelogout@example.com",
            "password": "DuplicateLogout123"
        }
    )

    assert registration.status_code == 201

    token = get_test_token(
        email="duplicatelogout@example.com",
        password="DuplicateLogout123"
    )

    headers = {"Authorization": f"Bearer {token}"}

    first_logout = client.post("/logout", headers=headers)

    assert first_logout.status_code == 200

    second_logout = client.post("/logout", headers=headers)

    assert second_logout.status_code == 401


def test_revoked_token_is_saved_in_database():
    registration = client.post(
        "/register",
        json={
            "full_name": "Database Logout User",
            "email": "databaselogout@example.com",
            "password": "DatabaseLogout123"
        }
    )

    assert registration.status_code == 201

    token = get_test_token(
        email="databaselogout@example.com",
        password="DatabaseLogout123"
    )

    headers = {"Authorization": f"Bearer {token}"}

    response = client.post("/logout", headers=headers)

    assert response.status_code == 200

    db = TestingSessionLocal()

    try:
        hashed_token = hash_token(token)

        revoked_token = db.query(models.RevokedToken).filter(
            models.RevokedToken.token == hashed_token
        ).first()

        assert revoked_token is not None
        assert revoked_token.token == hashed_token
        assert revoked_token.token != token
        assert revoked_token.revoked_at is not None

    finally:
        db.close()


def test_revoking_one_users_token_does_not_affect_another():
    first_registration = client.post(
        "/register",
        json={
            "full_name": "First Logout User",
            "email": "firstlogout@example.com",
            "password": "FirstLogout123"
        }
    )

    second_registration = client.post(
        "/register",
        json={
            "full_name": "Second Logout User",
            "email": "secondlogout@example.com",
            "password": "SecondLogout123"
        }
    )

    assert first_registration.status_code == 201
    assert second_registration.status_code == 201

    first_token = get_test_token(
        "firstlogout@example.com",
        "FirstLogout123"
    )

    second_token = get_test_token(
        "secondlogout@example.com",
        "SecondLogout123"
    )

    first_headers = {
        "Authorization": f"Bearer {first_token}"
    }

    second_headers = {
        "Authorization": f"Bearer {second_token}"
    }

    logout_response = client.post(
        "/logout",
        headers=first_headers
    )

    assert logout_response.status_code == 200

    first_profile = client.get(
        "/profile",
        headers=first_headers
    )

    assert first_profile.status_code == 401

    second_profile = client.get(
        "/profile",
        headers=second_headers
    )

    assert second_profile.status_code == 200


# =========================
# SECRET KEY CONFIGURATION TEST
# =========================

def test_missing_secret_key_raises_runtime_error(monkeypatch):
    original_getenv = auth.os.getenv

    monkeypatch.setattr(
        auth,
        "load_dotenv",
        lambda *args, **kwargs: None
    )

    monkeypatch.setattr(
        auth.os,
        "getenv",
        lambda key, *args: (
            None if key == "SECRET_KEY"
            else original_getenv(key, *args)
        )
    )

    try:
        with pytest.raises(
            RuntimeError,
            match="SECRET_KEY is not set"
        ):
            importlib.reload(auth)

    finally:
        monkeypatch.undo()
        importlib.reload(auth)