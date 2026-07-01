import sys
import clr
from System.Collections.Generic import List

from .models import Invoice
from .utils import invoice_timestamp
from .exceptions import (
    AuthenticationError,
    SendInvoiceError
)


class MoadianClient:
    def __init__(
        self,
        dll_path,
        memory_id,
        fiscal_id,
        pem_file,
        base_url="https://tp.tax.gov.ir/requestsmanager/api/"
    ):
        self.memory_id = memory_id
        self.fiscal_id = fiscal_id

        sys.path.append(dll_path)

        clr.AddReference("TaxCollectData.Library")

        from TaxCollectData.Library.Business import (
            TaxApiService
        )
        from TaxCollectData.Library.Dto.Config import (
            Pkcs8SignatoryConfig
        )
        from TaxCollectData.Library.Dto.Properties import (
            NormalProperties
        )
        from TaxCollectData.Library.Enums import (
            ClientType
        )

        TaxApiService.Instance.Init(
            memory_id,
            Pkcs8SignatoryConfig(
                pem_file,
                None
            ),
            NormalProperties(
                ClientType.SELF_TSP
            ),
            base_url
        )

        self.api = (
            TaxApiService
            .Instance
            .TaxApis
        )

        self.generator = (
            TaxApiService
            .Instance
            .TaxIdGenerator
        )

    def request_token(self):
        token = self.api.RequestToken()

        if token is None:
            raise AuthenticationError(
                "Token دریافت نشد."
            )

        return token

    def send_invoice(
        self,
        invoice: Invoice
    ):
        from TaxCollectData.Library.Dto.Content import (
            InvoiceDto,
            InvoiceHeaderDto,
            InvoiceBodyDto
        )

        from TaxCollectData.Library.Enums import (
            InvoiceType,
            InvoicePattern,
            InvoiceSubject
        )

        timestamp = invoice_timestamp()

        tax_id = (
            self.generator.GenerateTaxId(
                self.fiscal_id,
                timestamp,
                int(invoice.invoice_no)
            )
        )

        body = List[InvoiceBodyDto]()

        total_before_discount = 0
        total_discount = 0
        total_after_discount = 0
        total_vat = 0

        for row in invoice.items:

            amount = int(
                row.quantity *
                row.unit_price
            )

            after_discount = (
                amount -
                row.discount
            )

            vat = int(
                after_discount *
                row.vat_rate /
                100
            )

            total_before_discount += amount
            total_discount += row.discount
            total_after_discount += (
                after_discount
            )
            total_vat += vat

            item = InvoiceBodyDto(
                Sstid=row.code,
                Sstt=row.title,
                Mu=row.unit,
                Am=row.quantity,
                Fee=row.unit_price,
                Prdis=amount,
                Dis=row.discount,
                Adis=after_discount,
                Vra=row.vat_rate,
                Vam=vat,
                Tsstam=after_discount + vat
            )

            body.Add(item)

        header = InvoiceHeaderDto(
            Taxid=tax_id,
            Inno=invoice.invoice_no,
            Indatim=timestamp,

            Inty=int(
                InvoiceType.SALE
            ),

            Inp=int(
                InvoicePattern.GENERAL
            ),

            Ins=int(
                InvoiceSubject.ORIGINAL
            ),

            Tins=self.fiscal_id,
            Tob=(
                2
                if invoice.buyer.is_legal
                else 1
            ),

            Tinb=invoice.buyer.tax_id,

            Tprdis=total_before_discount,
            Tdis=total_discount,
            Tadis=total_after_discount,
            Tvam=total_vat,
            Todam=0,
            Tbill=(
                total_after_discount
                + total_vat
            ),
            Cap=(
                total_after_discount
                + total_vat
            )
        )

        sdk_invoice = InvoiceDto(
            Header=header,
            Body=body,
            Payments=None,
            Extension=None
        )

        invoices = List[InvoiceDto]()
        invoices.Add(sdk_invoice)

        try:
            result = (
                self.api
                .SendInvoicesAsync(
                    invoices,
                    None
                )
                .Result
            )

            return result

        except Exception as ex:
            raise SendInvoiceError(
                str(ex)
            )

    def inquiry(
        self,
        uid,
        fiscal_id=None
    ):
        if fiscal_id is None:
            fiscal_id = self.fiscal_id

        return (
            self.api
            .InquiryByUidAndFiscalId(
                uid,
                fiscal_id
            )
        )