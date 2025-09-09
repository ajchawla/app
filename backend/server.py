from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import uuid
from datetime import datetime, date, timedelta
from decimal import Decimal
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Loan Interest Calculator API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Data Models
class Loan(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    borrower: str
    start_date: date
    amount: float
    status: str = "Active"  # Active, Closed, Default
    created_at: datetime = Field(default_factory=datetime.utcnow)

class LoanCreate(BaseModel):
    borrower: str
    start_date: date
    amount: float
    status: str = "Active"

class Tranche(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    loan_id: str
    disbursement_date: date
    amount: float
    status: str = "Active"
    created_at: datetime = Field(default_factory=datetime.utcnow)

class TrancheCreate(BaseModel):
    loan_id: str
    disbursement_date: date
    amount: float
    status: str = "Active"

class InterestRatePeriod(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tranche_id: str
    start_date: date
    end_date: Optional[date] = None  # None means current/ongoing
    rate_percent: float  # Annual interest rate as percentage
    created_at: datetime = Field(default_factory=datetime.utcnow)

class InterestRatePeriodCreate(BaseModel):
    tranche_id: str
    start_date: date
    end_date: Optional[date] = None
    rate_percent: float

class InterestCalculation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tranche_id: str
    calculation_date: date
    opening_balance: float
    rate_percent: float
    days: int
    interest_amount: float
    closing_balance: float
    created_at: datetime = Field(default_factory=datetime.utcnow)

class RepaymentSchedule(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tranche_id: str
    period_start: date
    period_end: date
    expected_amount: float
    actual_amount: float = 0.0
    status: str = "Pending"  # Pending, Paid, Overdue
    created_at: datetime = Field(default_factory=datetime.utcnow)

class RepaymentScheduleCreate(BaseModel):
    tranche_id: str
    period_start: date
    period_end: date
    expected_amount: float
    actual_amount: float = 0.0
    status: str = "Pending"

# Utility Functions for Interest Calculation
def calculate_act_365_interest(principal: float, rate_percent: float, days: int) -> float:
    """
    Calculate daily simple interest using ACT/365 basis
    Formula: Interest = (Principal × Rate × Days) / 365
    """
    return (principal * (rate_percent / 100) * days) / 365

async def get_applicable_rate(tranche_id: str, calculation_date: date) -> float:
    """Get the applicable interest rate for a tranche on a specific date"""
    rate_periods = await db.interest_rate_periods.find(
        {"tranche_id": tranche_id}
    ).sort("start_date", 1).to_list(None)
    
    applicable_rate = 0.0
    for period in rate_periods:
        period_start = datetime.fromisoformat(period['start_date']).date() if isinstance(period['start_date'], str) else period['start_date']
        period_end = None
        if period.get('end_date'):
            period_end = datetime.fromisoformat(period['end_date']).date() if isinstance(period['end_date'], str) else period['end_date']
        
        if calculation_date >= period_start:
            if period_end is None or calculation_date <= period_end:
                applicable_rate = period['rate_percent']
    
    return applicable_rate

async def calculate_tranche_interest(tranche_id: str, from_date: date, to_date: date):
    """Calculate daily interest for a tranche over a date range"""
    # Get tranche details
    tranche = await db.tranches.find_one({"id": tranche_id})
    if not tranche:
        raise HTTPException(status_code=404, detail="Tranche not found")
    
    current_date = from_date
    current_balance = tranche['amount']  # Starting with disbursed amount
    calculations = []
    
    while current_date <= to_date:
        # Get applicable rate for this date
        rate = await get_applicable_rate(tranche_id, current_date)
        
        # Calculate daily interest
        daily_interest = calculate_act_365_interest(current_balance, rate, 1)
        
        # Create calculation record
        calculation = InterestCalculation(
            tranche_id=tranche_id,
            calculation_date=current_date,
            opening_balance=current_balance,
            rate_percent=rate,
            days=1,
            interest_amount=daily_interest,
            closing_balance=current_balance + daily_interest
        )
        
        calculations.append(calculation.dict())
        current_balance += daily_interest
        current_date += timedelta(days=1)
    
    return calculations

# API Routes

# Loans
@api_router.post("/loans", response_model=Loan)
async def create_loan(loan: LoanCreate):
    loan_dict = loan.dict()
    loan_obj = Loan(**loan_dict)
    
    # Convert date to ISO string for MongoDB
    loan_data = loan_obj.dict()
    loan_data['start_date'] = loan_data['start_date'].isoformat()
    loan_data['created_at'] = loan_data['created_at'].isoformat()
    
    await db.loans.insert_one(loan_data)
    return loan_obj

@api_router.get("/loans", response_model=List[Loan])
async def get_loans():
    loans = await db.loans.find().to_list(1000)
    for loan in loans:
        if isinstance(loan.get('start_date'), str):
            loan['start_date'] = datetime.fromisoformat(loan['start_date']).date()
        if isinstance(loan.get('created_at'), str):
            loan['created_at'] = datetime.fromisoformat(loan['created_at'])
    return [Loan(**loan) for loan in loans]

@api_router.get("/loans/{loan_id}", response_model=Loan)
async def get_loan(loan_id: str):
    loan = await db.loans.find_one({"id": loan_id})
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    
    if isinstance(loan.get('start_date'), str):
        loan['start_date'] = datetime.fromisoformat(loan['start_date']).date()
    if isinstance(loan.get('created_at'), str):
        loan['created_at'] = datetime.fromisoformat(loan['created_at'])
    
    return Loan(**loan)

# Tranches
@api_router.post("/tranches", response_model=Tranche)
async def create_tranche(tranche: TrancheCreate):
    # Verify loan exists
    loan = await db.loans.find_one({"id": tranche.loan_id})
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    
    tranche_dict = tranche.dict()
    tranche_obj = Tranche(**tranche_dict)
    
    # Convert date to ISO string for MongoDB
    tranche_data = tranche_obj.dict()
    tranche_data['disbursement_date'] = tranche_data['disbursement_date'].isoformat()
    tranche_data['created_at'] = tranche_data['created_at'].isoformat()
    
    await db.tranches.insert_one(tranche_data)
    return tranche_obj

@api_router.get("/tranches", response_model=List[Tranche])
async def get_tranches(loan_id: Optional[str] = None):
    query = {}
    if loan_id:
        query["loan_id"] = loan_id
    
    tranches = await db.tranches.find(query).to_list(1000)
    for tranche in tranches:
        if isinstance(tranche.get('disbursement_date'), str):
            tranche['disbursement_date'] = datetime.fromisoformat(tranche['disbursement_date']).date()
        if isinstance(tranche.get('created_at'), str):
            tranche['created_at'] = datetime.fromisoformat(tranche['created_at'])
    
    return [Tranche(**tranche) for tranche in tranches]

@api_router.get("/tranches/{tranche_id}", response_model=Tranche)
async def get_tranche(tranche_id: str):
    tranche = await db.tranches.find_one({"id": tranche_id})
    if not tranche:
        raise HTTPException(status_code=404, detail="Tranche not found")
    
    if isinstance(tranche.get('disbursement_date'), str):
        tranche['disbursement_date'] = datetime.fromisoformat(tranche['disbursement_date']).date()
    if isinstance(tranche.get('created_at'), str):
        tranche['created_at'] = datetime.fromisoformat(tranche['created_at'])
    
    return Tranche(**tranche)

# Interest Rate Periods
@api_router.post("/interest-rate-periods", response_model=InterestRatePeriod)
async def create_interest_rate_period(period: InterestRatePeriodCreate):
    # Verify tranche exists
    tranche = await db.tranches.find_one({"id": period.tranche_id})
    if not tranche:
        raise HTTPException(status_code=404, detail="Tranche not found")
    
    period_dict = period.dict()
    period_obj = InterestRatePeriod(**period_dict)
    
    # Convert dates to ISO strings for MongoDB
    period_data = period_obj.dict()
    period_data['start_date'] = period_data['start_date'].isoformat()
    if period_data.get('end_date'):
        period_data['end_date'] = period_data['end_date'].isoformat()
    period_data['created_at'] = period_data['created_at'].isoformat()
    
    await db.interest_rate_periods.insert_one(period_data)
    return period_obj

@api_router.get("/interest-rate-periods", response_model=List[InterestRatePeriod])
async def get_interest_rate_periods(tranche_id: Optional[str] = None):
    query = {}
    if tranche_id:
        query["tranche_id"] = tranche_id
    
    periods = await db.interest_rate_periods.find(query).sort("start_date", 1).to_list(1000)
    for period in periods:
        if isinstance(period.get('start_date'), str):
            period['start_date'] = datetime.fromisoformat(period['start_date']).date()
        if period.get('end_date') and isinstance(period['end_date'], str):
            period['end_date'] = datetime.fromisoformat(period['end_date']).date()
        if isinstance(period.get('created_at'), str):
            period['created_at'] = datetime.fromisoformat(period['created_at'])
    
    return [InterestRatePeriod(**period) for period in periods]

# Interest Calculations
@api_router.post("/calculate-interest/{tranche_id}")
async def calculate_interest_for_tranche(
    tranche_id: str, 
    from_date: date, 
    to_date: date
):
    """Calculate and store daily interest for a tranche over a date range"""
    try:
        calculations = await calculate_tranche_interest(tranche_id, from_date, to_date)
        
        # Store calculations in database
        if calculations:
            # Convert dates to ISO strings for MongoDB
            for calc in calculations:
                calc['calculation_date'] = calc['calculation_date'].isoformat()
                calc['created_at'] = calc['created_at'].isoformat()
            
            await db.interest_calculations.insert_many(calculations)
        
        return {
            "message": "Interest calculations completed",
            "tranche_id": tranche_id,
            "calculations_count": len(calculations),
            "date_range": f"{from_date} to {to_date}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/interest-calculations/{tranche_id}", response_model=List[InterestCalculation])
async def get_interest_calculations(tranche_id: str):
    calculations = await db.interest_calculations.find(
        {"tranche_id": tranche_id}
    ).sort("calculation_date", 1).to_list(1000)
    
    for calc in calculations:
        if isinstance(calc.get('calculation_date'), str):
            calc['calculation_date'] = datetime.fromisoformat(calc['calculation_date']).date()
        if isinstance(calc.get('created_at'), str):
            calc['created_at'] = datetime.fromisoformat(calc['created_at'])
    
    return [InterestCalculation(**calc) for calc in calculations]

# Repayment Schedule
@api_router.post("/repayment-schedule", response_model=RepaymentSchedule)
async def create_repayment_schedule(schedule: RepaymentScheduleCreate):
    # Verify tranche exists
    tranche = await db.tranches.find_one({"id": schedule.tranche_id})
    if not tranche:
        raise HTTPException(status_code=404, detail="Tranche not found")
    
    schedule_dict = schedule.dict()
    schedule_obj = RepaymentSchedule(**schedule_dict)
    
    # Convert dates to ISO strings for MongoDB
    schedule_data = schedule_obj.dict()
    schedule_data['period_start'] = schedule_data['period_start'].isoformat()
    schedule_data['period_end'] = schedule_data['period_end'].isoformat()
    schedule_data['created_at'] = schedule_data['created_at'].isoformat()
    
    await db.repayment_schedules.insert_one(schedule_data)
    return schedule_obj

@api_router.get("/repayment-schedule", response_model=List[RepaymentSchedule])
async def get_repayment_schedules(tranche_id: Optional[str] = None):
    query = {}
    if tranche_id:
        query["tranche_id"] = tranche_id
    
    schedules = await db.repayment_schedules.find(query).sort("period_start", 1).to_list(1000)
    for schedule in schedules:
        if isinstance(schedule.get('period_start'), str):
            schedule['period_start'] = datetime.fromisoformat(schedule['period_start']).date()
        if isinstance(schedule.get('period_end'), str):
            schedule['period_end'] = datetime.fromisoformat(schedule['period_end']).date()
        if isinstance(schedule.get('created_at'), str):
            schedule['created_at'] = datetime.fromisoformat(schedule['created_at'])
    
    return [RepaymentSchedule(**schedule) for schedule in schedules]

# Dashboard/Summary endpoints
@api_router.get("/dashboard/summary")
async def get_dashboard_summary():
    """Get summary statistics for dashboard"""
    total_loans = await db.loans.count_documents({})
    total_tranches = await db.tranches.count_documents({})
    active_loans = await db.loans.count_documents({"status": "Active"})
    
    # Calculate total portfolio value
    pipeline = [
        {"$group": {"_id": None, "total_amount": {"$sum": "$amount"}}}
    ]
    loan_amounts = await db.loans.aggregate(pipeline).to_list(1)
    total_portfolio = loan_amounts[0]["total_amount"] if loan_amounts else 0
    
    return {
        "total_loans": total_loans,
        "total_tranches": total_tranches,
        "active_loans": active_loans,
        "total_portfolio_value": total_portfolio
    }

# Health check
@api_router.get("/")
async def root():
    return {"message": "Loan Interest Calculator API is running"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()