
from sqlalchemy.orm import Session
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from decimal import Decimal
from datetime import datetime

from app.database import engine, Base, get_db
from app import models, schemas
from app.security import hash_password, verify_password, hash_token
from app.auth import create_access_token, get_current_user


from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from fastapi import FastAPI, Depends, HTTPException, Request

from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer

from fastapi.middleware.cors import CORSMiddleware



limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Student Finance API",
    description="A financial management system for university students",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:4173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Student Finance API",
        "status": "running"
    }


# =========================
# AUTHENTICATION
# =========================

@app.post("/register", status_code=201)
def register_user(
    user: schemas.UserCreate,
    db: Session = Depends(get_db)
):
    existing_user = db.query(models.User).filter(
        models.User.email == user.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    hashed_password = hash_password(user.password)

    new_user = models.User(
        full_name=user.full_name,
        email=user.email,
        hashed_password=hashed_password
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    except Exception:
        db.rollback()
        raise

    return {
        "message": "User registered successfully",
        "user_id": new_user.id,
        "full_name": new_user.full_name,
        "email": new_user.email
    }

@app.post("/login")
@limiter.limit("5/minute")
def login_user(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    existing_user = db.query(models.User).filter(
        models.User.email == form_data.username
    ).first()

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not verify_password(
        form_data.password,
        existing_user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        data={"sub": str(existing_user.id)}
    )

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer"
    }

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


@app.post("/logout")
def logout_user(
    token: str = Depends(oauth2_scheme),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    revoked_token = models.RevokedToken(
        token=hash_token(token)
    )

    db.add(revoked_token)
    db.commit()

    return {
        "message": "Logout successful"
    }


@app.get("/profile")
def get_profile(
    current_user: models.User = Depends(get_current_user)
):
    return {
        "message": "Profile retrieved successfully",
        "user_id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email
    }


# =========================
# INCOME
# =========================

@app.post("/income", status_code=201)
def create_income(
    income: schemas.IncomeCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    new_income = models.Income(
        amount=income.amount,
        source=income.source,
        description=income.description,
        user_id=current_user.id
    )

    try:
        db.add(new_income)
        db.commit()
        db.refresh(new_income)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Income recorded successfully",
        "income_id": new_income.id,
        "amount": new_income.amount,
        "source": new_income.source,
        "description": new_income.description
    }


@app.get("/income")
def get_income(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    incomes = db.query(models.Income).filter(
        models.Income.user_id == current_user.id
    ).all()

    return [
        {
            "income_id": income.id,
            "amount": income.amount,
            "source": income.source,
            "description": income.description,
            "date_received": income.date_received
        }
        for income in incomes
    ]


@app.get("/income/{income_id}")
def get_single_income(
    income_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    income = db.query(models.Income).filter(
        models.Income.id == income_id,
        models.Income.user_id == current_user.id
    ).first()

    if not income:
        raise HTTPException(
            status_code=404,
            detail="Income record not found"
        )

    return {
        "income_id": income.id,
        "amount": income.amount,
        "source": income.source,
        "description": income.description,
        "date_received": income.date_received
    }


@app.put("/income/{income_id}")
def update_income(
    income_id: int,
    updated_income: schemas.IncomeCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    income = db.query(models.Income).filter(
        models.Income.id == income_id,
        models.Income.user_id == current_user.id
    ).first()

    if not income:
        raise HTTPException(
            status_code=404,
            detail="Income record not found"
        )

    income.amount = updated_income.amount
    income.source = updated_income.source
    income.description = updated_income.description

    try:
        db.commit()
        db.refresh(income)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Income updated successfully",
        "income_id": income.id,
        "amount": income.amount,
        "source": income.source,
        "description": income.description,
        "date_received": income.date_received
    }


@app.delete("/income/{income_id}")
def delete_income(
    income_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    income = db.query(models.Income).filter(
        models.Income.id == income_id,
        models.Income.user_id == current_user.id
    ).first()

    if not income:
        raise HTTPException(
            status_code=404,
            detail="Income record not found"
        )

    try:
        db.delete(income)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Income deleted successfully",
        "income_id": income_id
    }


# =========================
# EXPENSES
# =========================

@app.post("/expenses", status_code=201)
def create_expense(
    expense: schemas.ExpenseCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    new_expense = models.Expense(
        amount=expense.amount,
        category=expense.category,
        description=expense.description,
        user_id=current_user.id
    )

    try:
        db.add(new_expense)
        db.commit()
        db.refresh(new_expense)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Expense recorded successfully",
        "expense_id": new_expense.id,
        "amount": new_expense.amount,
        "category": new_expense.category,
        "description": new_expense.description
    }


@app.get("/expenses")
def get_expenses(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    expenses = db.query(models.Expense).filter(
        models.Expense.user_id == current_user.id
    ).all()

    return [
        {
            "expense_id": expense.id,
            "amount": expense.amount,
            "category": expense.category,
            "description": expense.description,
            "date_spent": expense.date_spent
        }
        for expense in expenses
    ]


@app.get("/expenses/{expense_id}")
def get_single_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    expense = db.query(models.Expense).filter(
        models.Expense.id == expense_id,
        models.Expense.user_id == current_user.id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Expense record not found"
        )

    return {
        "expense_id": expense.id,
        "amount": expense.amount,
        "category": expense.category,
        "description": expense.description,
        "date_spent": expense.date_spent
    }


@app.put("/expenses/{expense_id}")
def update_expense(
    expense_id: int,
    updated_expense: schemas.ExpenseCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    expense = db.query(models.Expense).filter(
        models.Expense.id == expense_id,
        models.Expense.user_id == current_user.id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Expense record not found"
        )

    expense.amount = updated_expense.amount
    expense.category = updated_expense.category
    expense.description = updated_expense.description

    try:
        db.commit()
        db.refresh(expense)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Expense updated successfully",
        "expense_id": expense.id,
        "amount": expense.amount,
        "category": expense.category,
        "description": expense.description,
        "date_spent": expense.date_spent
    }


@app.delete("/expenses/{expense_id}")
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    expense = db.query(models.Expense).filter(
        models.Expense.id == expense_id,
        models.Expense.user_id == current_user.id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Expense record not found"
        )

    try:
        db.delete(expense)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Expense deleted successfully",
        "expense_id": expense_id
    }



@app.get("/dashboard")
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    total_income = db.query(
        func.sum(models.Income.amount)
    ).filter(
        models.Income.user_id == current_user.id
    ).scalar() or Decimal("0.00")

    total_expenses = db.query(
        func.sum(models.Expense.amount)
    ).filter(
        models.Expense.user_id == current_user.id
    ).scalar() or Decimal("0.00")

    balance = total_income - total_expenses

    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "balance": balance
    }


@app.get("/dashboard/income-breakdown")
def income_breakdown(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    results = db.query(
        models.Income.source,
        func.sum(models.Income.amount).label("total")
    ).filter(
        models.Income.user_id == current_user.id
    ).group_by(
        models.Income.source
    ).all()

    return [
        {
            "source": source,
            "total": total
        }
        for source, total in results
    ]


@app.get("/dashboard/expense-breakdown")
def expense_breakdown(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    results = db.query(
        models.Expense.category,
        func.sum(models.Expense.amount).label("total")
    ).filter(
        models.Expense.user_id == current_user.id
    ).group_by(
        models.Expense.category
    ).all()

    return [
        {
            "category": category,
            "total": total
        }
        for category, total in results
    ]


@app.get("/dashboard/monthly-income")
def monthly_income(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    results = db.query(
        func.strftime(
            "%Y-%m", models.Income.date_received
        ).label("month"),
        func.sum(models.Income.amount).label("total")
    ).filter(
        models.Income.user_id == current_user.id
    ).group_by(
        func.strftime("%Y-%m", models.Income.date_received)
    ).order_by(
        func.strftime("%Y-%m", models.Income.date_received)
    ).all()

    return [
        {
            "month": month,
            "total_income": total
        }
        for month, total in results
    ]


@app.get("/dashboard/monthly-expenses")
def monthly_expenses(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    results = db.query(
        func.strftime(
            "%Y-%m", models.Expense.date_spent
        ).label("month"),
        func.sum(models.Expense.amount).label("total")
    ).filter(
        models.Expense.user_id == current_user.id
    ).group_by(
        func.strftime("%Y-%m", models.Expense.date_spent)
    ).order_by(
        func.strftime("%Y-%m", models.Expense.date_spent)
    ).all()

    return [
        {
            "month": month,
            "total_expenses": total
        }
        for month, total in results
    ]


@app.get("/dashboard/monthly-summary")
def monthly_summary(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    income_results = db.query(
        func.strftime(
            "%Y-%m", models.Income.date_received
        ).label("month"),
        func.sum(models.Income.amount).label("total")
    ).filter(
        models.Income.user_id == current_user.id
    ).group_by(
        func.strftime("%Y-%m", models.Income.date_received)
    ).all()

    expense_results = db.query(
        func.strftime(
            "%Y-%m", models.Expense.date_spent
        ).label("month"),
        func.sum(models.Expense.amount).label("total")
    ).filter(
        models.Expense.user_id == current_user.id
    ).group_by(
        func.strftime("%Y-%m", models.Expense.date_spent)
    ).all()

    monthly_data = {}

    for month, total in income_results:
        monthly_data[month] = {
            "total_income": total,
            "total_expenses": Decimal("0.00")
        }

    for month, total in expense_results:
        if month not in monthly_data:
            monthly_data[month] = {
                "total_income": Decimal("0.00"),
                "total_expenses": Decimal("0.00")
            }

        monthly_data[month]["total_expenses"] = total

    summary = []

    for month, data in sorted(monthly_data.items()):
        balance = (
            data["total_income"] - data["total_expenses"]
        )

        summary.append({
            "month": month,
            "total_income": data["total_income"],
            "total_expenses": data["total_expenses"],
            "balance": balance
        })

    return summary



@app.post("/budgets", status_code=201)
def create_budget(
    budget: schemas.BudgetCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    existing_budget = db.query(models.Budget).filter(
        models.Budget.user_id == current_user.id,
        func.lower(models.Budget.category) == budget.category.lower()
    ).first()

    if existing_budget:
        raise HTTPException(
            status_code=400,
            detail="A budget for this category already exists"
        )

    new_budget = models.Budget(
        category=budget.category,
        monthly_limit=budget.monthly_limit,
        user_id=current_user.id
    )

    try:
        db.add(new_budget)
        db.commit()
        db.refresh(new_budget)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Budget created successfully",
        "budget_id": new_budget.id,
        "category": new_budget.category,
        "monthly_limit": new_budget.monthly_limit
    }


@app.get("/budgets")
def get_budgets(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    budgets = db.query(models.Budget).filter(
        models.Budget.user_id == current_user.id
    ).all()

    return [
        {
            "budget_id": budget.id,
            "category": budget.category,
            "monthly_limit": budget.monthly_limit
        }
        for budget in budgets
    ]


@app.put("/budgets/{budget_id}")
def update_budget(
    budget_id: int,
    budget_data: schemas.BudgetCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    budget = db.query(models.Budget).filter(
        models.Budget.id == budget_id,
        models.Budget.user_id == current_user.id
    ).first()

    if budget is None:
        raise HTTPException(
            status_code=404,
            detail="Budget not found"
        )

    existing_budget = db.query(models.Budget).filter(
        models.Budget.user_id == current_user.id,
        func.lower(models.Budget.category) == budget_data.category.lower(),
        models.Budget.id != budget_id
    ).first()

    if existing_budget:
        raise HTTPException(
            status_code=400,
            detail="A budget for this category already exists"
        )

    budget.category = budget_data.category
    budget.monthly_limit = budget_data.monthly_limit

    try:
        db.commit()
        db.refresh(budget)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Budget updated successfully",
        "budget_id": budget.id,
        "category": budget.category,
        "monthly_limit": budget.monthly_limit
    }


@app.get("/budgets/analysis")
def budget_analysis(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    current_month = datetime.now().strftime("%Y-%m")

    budgets = db.query(models.Budget).filter(
        models.Budget.user_id == current_user.id
    ).all()

    spending_results = db.query(
        models.Expense.category,
        func.sum(models.Expense.amount).label("total")
    ).filter(
        models.Expense.user_id == current_user.id,
        func.strftime(
            "%Y-%m", models.Expense.date_spent
        ) == current_month
    ).group_by(
        models.Expense.category
    ).all()

    spending_by_category = {
        category: total
        for category, total in spending_results
    }

    results = []

    for budget in budgets:
        actual_spending = spending_by_category.get(
            budget.category,
            Decimal("0.00")
        )

        remaining = budget.monthly_limit - actual_spending

        results.append({
            "category": budget.category,
            "monthly_limit": budget.monthly_limit,
            "actual_spending": actual_spending,
            "remaining": remaining,
            "over_budget": actual_spending > budget.monthly_limit
        })

    return results


@app.get("/budgets/{budget_id}")
def get_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    budget = db.query(models.Budget).filter(
        models.Budget.id == budget_id,
        models.Budget.user_id == current_user.id
    ).first()

    if budget is None:
        raise HTTPException(
            status_code=404,
            detail="Budget not found"
        )

    return {
        "budget_id": budget.id,
        "category": budget.category,
        "monthly_limit": budget.monthly_limit
    }


@app.delete("/budgets/{budget_id}")
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    budget = db.query(models.Budget).filter(
        models.Budget.id == budget_id,
        models.Budget.user_id == current_user.id
    ).first()

    if budget is None:
        raise HTTPException(
            status_code=404,
            detail="Budget not found"
        )

    try:
        db.delete(budget)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Budget deleted successfully"
    }