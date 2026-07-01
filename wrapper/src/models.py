from pydantic import BaseModel
from typing import List, Optional


class Buyer(BaseModel):
    tax_id: str
    is_legal: bool = True
    branch_code: Optional[str] = None


class InvoiceItem(BaseModel):
    code: str
    title: str
    quantity: float
    unit_price: int
    unit: str = "عدد"
    vat_rate: int = 10
    discount: int = 0


class Invoice(BaseModel):
    invoice_no: str
    buyer: Buyer
    items: List[InvoiceItem]
    description: Optional[str] = None