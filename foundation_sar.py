from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

import csv
from pydantic import BaseModel, Field


class CustomerData(BaseModel):
    customer_id: str
    name: str
    risk_profile: Optional[str] = None
    country: Optional[str] = None


class AccountData(BaseModel):
    account_id: str
    customer_id: str
    account_type: Optional[str] = None
    balance: Optional[float] = None
    currency: Optional[str] = None


class TransactionData(BaseModel):
    transaction_id: str
    account_id: str
    amount: float
    transaction_type: Optional[str] = None
    timestamp: Optional[str] = None
    counterparty: Optional[str] = None
    country: Optional[str] = None


class CaseData(BaseModel):
    case_id: str
    customer: CustomerData
    accounts: List[AccountData]
    transactions: List[TransactionData]


class AuditLogEntry(BaseModel):
    timestamp: datetime
    component: str
    action: str
    case_id: str
    input_data: Dict[str, Any] = Field(default_factory=dict)
    output_data: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ExplainabilityLogger:
    def __init__(self) -> None:
        self.entries: List[AuditLogEntry] = []

    def log(
        self,
        component: str,
        action: str,
        case_id: str,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        entry = AuditLogEntry(
            timestamp=datetime.utcnow(),
            component=component,
            action=action,
            case_id=case_id,
            input_data=input_data or {},
            output_data=output_data or {},
            metadata=metadata or {},
        )
        self.entries.append(entry)

    def export(self) -> List[Dict[str, Any]]:
        return [entry.model_dump() for entry in self.entries]


class DataLoader:
    def __init__(self, logger: Optional[ExplainabilityLogger] = None) -> None:
        self.logger = logger or ExplainabilityLogger()

    def load_customers(self, file_path: str) -> List[CustomerData]:
        customers: List[CustomerData] = []
        with open(file_path, "r", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                customers.append(CustomerData(**row))
        return customers

    def load_accounts(self, file_path: str) -> List[AccountData]:
        accounts: List[AccountData] = []
        with open(file_path, "r", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                accounts.append(AccountData(**row))
        return accounts

    def load_transactions(self, file_path: str) -> List[TransactionData]:
        transactions: List[TransactionData] = []
        with open(file_path, "r", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                transactions.append(TransactionData(**row))
        return transactions

    def build_cases(
        self,
        customers: List[CustomerData],
        accounts: List[AccountData],
        transactions: List[TransactionData],
    ) -> List[CaseData]:
        cases: List[CaseData] = []

        accounts_by_customer: Dict[str, List[AccountData]] = {}
        for account in accounts:
            accounts_by_customer.setdefault(account.customer_id, []).append(account)

        transactions_by_account: Dict[str, List[TransactionData]] = {}
        for transaction in transactions:
            transactions_by_account.setdefault(transaction.account_id, []).append(transaction)

        for customer in customers:
            customer_accounts = accounts_by_customer.get(customer.customer_id, [])
            customer_transactions: List[TransactionData] = []

            for account in customer_accounts:
                customer_transactions.extend(
                    transactions_by_account.get(account.account_id, [])
                )

            case = CaseData(
                case_id=f"CASE-{customer.customer_id}",
                customer=customer,
                accounts=customer_accounts,
                transactions=customer_transactions,
            )
            cases.append(case)

            self.logger.log(
                component="DataLoader",
                action="build_case",
                case_id=case.case_id,
                input_data={"customer_id": customer.customer_id},
                output_data={
                    "accounts_count": len(customer_accounts),
                    "transactions_count": len(customer_transactions),
                },
            )

        return cases
