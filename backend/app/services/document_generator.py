import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

class DocumentGenerator:
    @staticmethod
    def generate_bill_of_lading(shipment) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            textColor=colors.HexColor("#0a192f"),
            spaceAfter=15,
            alignment=1  # Centered
        )
        
        section_style = ParagraphStyle(
            'SectionStyle',
            fontName='Helvetica-Bold',
            fontSize=10,
            textColor=colors.HexColor("#0a192f"),
            spaceAfter=5
        )
        
        normal_style = ParagraphStyle(
            'NormalStyle',
            fontName='Helvetica',
            fontSize=9,
            textColor=colors.HexColor("#333333"),
            leading=12
        )
        
        bold_style = ParagraphStyle(
            'BoldStyle',
            fontName='Helvetica-Bold',
            fontSize=9,
            textColor=colors.HexColor("#333333"),
            leading=12
        )

        elements = []
        
        # Header title
        elements.append(Paragraph("BILL OF LADING", title_style))
        elements.append(Spacer(1, 10))
        
        # Upper info block: Shipper / Consignee / Document Reference
        data_upper = [
            [
                Paragraph("<b>SHIPPER / EXPORTER:</b><br/>" + shipment.customer.company_name + "<br/>" + shipment.customer.address + "<br/>Phone: " + shipment.customer.phone, normal_style),
                Paragraph("<b>BOOKING & B/L DETAILS:</b><br/>"
                          f"<b>B/L No:</b> BL-{shipment.booking_number}<br/>"
                          f"<b>Booking No:</b> {shipment.booking_number}<br/>"
                          f"<b>Shipment ID:</b> {shipment.shipment_id}<br/>"
                          f"<b>Date:</b> {datetime.now().strftime('%Y-%m-%d')}", normal_style)
            ],
            [
                Paragraph("<b>CONSIGNEE:</b><br/>TO ORDER OF MERCHANT<br/>Notify Party: " + shipment.customer.contact_person + "<br/>Email: " + shipment.customer.email, normal_style),
                Paragraph("<b>EXPORTING CARRIER / SERVICE:</b><br/>"
                          f"<b>Vessel:</b> {shipment.vessel_name}<br/>"
                          f"<b>Voyage:</b> V-{random_voyage_num(shipment.booking_number)}<br/>"
                          "<b>Carrier:</b> ShipOps Analytics Line", normal_style)
            ]
        ]
        
        t_upper = Table(data_upper, colWidths=[270, 270])
        t_upper.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#cccccc")),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('PADDING', (0,0), (-1,-1), 8),
            ('BACKGROUND', (0,0), (0,0), colors.HexColor("#f8f9fa")),
            ('BACKGROUND', (1,1), (1,1), colors.HexColor("#f8f9fa")),
        ]))
        elements.append(t_upper)
        elements.append(Spacer(1, 15))
        
        # Ports table
        data_ports = [
            ["PRE-CARRIAGE BY", "PLACE OF RECEIPT", "PORT OF LOADING", "PORT OF DISCHARGE"],
            ["Ocean Vessel", shipment.origin_port.port_name, shipment.origin_port.port_name + f" ({shipment.origin_port_code})", shipment.destination_port.port_name + f" ({shipment.destination_port_code})"]
        ]
        t_ports = Table(data_ports, colWidths=[135, 135, 135, 135])
        t_ports.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#cccccc")),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#eeeeee")),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 8),
            ('FONTSIZE', (0,1), (-1,1), 9),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        elements.append(t_ports)
        elements.append(Spacer(1, 15))
        
        # Cargo Table
        container_display = shipment.container_number if shipment.container_number else "TBA"
        data_cargo = [
            ["CONTAINER NO / SEAL NO", "MARKS & NOS", "NO OF PKGS", "DESCRIPTION OF CARGO", "GROSS WEIGHT (MT)"],
            [
                container_display,
                "S.T.C. (Said to Contain)",
                "1 LOT",
                f"{shipment.cargo_type} Cargo\nFreight prepaid as per agreement.",
                f"{shipment.weight} MT"
            ]
        ]
        t_cargo = Table(data_cargo, colWidths=[130, 90, 70, 160, 90])
        t_cargo.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#cccccc")),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#0a192f")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 9),
            ('FONTSIZE', (0,1), (-1,1), 9),
            ('PADDING', (0,0), (-1,-1), 10),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ]))
        elements.append(t_cargo)
        elements.append(Spacer(1, 30))
        
        # Clause / Terms & Conditions summary
        terms_text = (
            "RECEIVED by the Carrier in apparent good order and condition unless otherwise indicated hereon, "
            "the Goods to be carried subject to all the terms and conditions printed on the back hereof, "
            "to which the Merchant agrees by accepting this Bill of Lading. In witness whereof, three (3) "
            "original Bills of Lading have been signed, one of which being accomplished, the others to stand void."
        )
        elements.append(Paragraph(terms_text, ParagraphStyle('TermsStyle', parent=styles['Normal'], fontSize=7, leading=9, textColor=colors.HexColor("#777777"))))
        elements.append(Spacer(1, 40))
        
        # Signatures Block
        data_sig = [
            ["", "SHIPOPS ANALYTICS LOGISTICS INC."],
            ["", "_____________________________________"],
            ["", "As Agent for the Carrier / Master"]
        ]
        t_sig = Table(data_sig, colWidths=[300, 240])
        t_sig.setStyle(TableStyle([
            ('ALIGN', (1,0), (1,-1), 'CENTER'),
            ('FONTNAME', (1,1), (1,1), 'Helvetica-Bold'),
            ('FONTSIZE', (1,0), (1,-1), 8),
            ('PADDING', (0,0), (-1,-1), 2),
        ]))
        elements.append(t_sig)
        
        doc.build(elements)
        buffer.seek(0)
        return buffer

    @staticmethod
    def generate_delivery_order(shipment) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'DOTitleStyle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            textColor=colors.HexColor("#00b4d8"),
            spaceAfter=15,
            alignment=1
        )
        
        normal_style = ParagraphStyle('DONormalStyle', fontName='Helvetica', fontSize=9, textColor=colors.HexColor("#333333"), leading=12)
        
        elements = []
        elements.append(Paragraph("DELIVERY ORDER", title_style))
        elements.append(Spacer(1, 10))
        
        data_upper = [
            [
                Paragraph("<b>DELIVERY TO / CONSIGNEE:</b><br/>" + shipment.customer.company_name + "<br/>" + shipment.customer.address + "<br/>Contact: " + shipment.customer.contact_person, normal_style),
                Paragraph("<b>DELIVERY ORDER DETAILS:</b><br/>"
                          f"<b>D/O No:</b> DO-{shipment.booking_number}<br/>"
                          f"<b>Booking No:</b> {shipment.booking_number}<br/>"
                          f"<b>Shipment ID:</b> {shipment.shipment_id}<br/>"
                          f"<b>Date:</b> {datetime.now().strftime('%Y-%m-%d')}", normal_style)
            ],
            [
                Paragraph("<b>PORT OF DISCHARGE:</b><br/>" + shipment.destination_port.port_name + f" ({shipment.destination_port_code})<br/>Country: " + shipment.destination_port.country, normal_style),
                Paragraph("<b>VESSEL & VOYAGE:</b><br/>"
                          f"<b>Vessel:</b> {shipment.vessel_name}<br/>"
                          f"<b>ETA:</b> {shipment.eta.strftime('%Y-%m-%d %H:%M')}", normal_style)
            ]
        ]
        t_upper = Table(data_upper, colWidths=[270, 270])
        t_upper.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#cccccc")),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('PADDING', (0,0), (-1,-1), 8),
            ('BACKGROUND', (0,0), (0,0), colors.HexColor("#f8f9fa")),
            ('BACKGROUND', (1,1), (1,1), colors.HexColor("#f8f9fa")),
        ]))
        elements.append(t_upper)
        elements.append(Spacer(1, 20))
        
        # Release instruction text
        release_text = (
            "<b>TO THE PORT AUTHORITY / TERMINAL OPERATOR:</b><br/>"
            "Please release the undermentioned container / cargo to the Consignee "
            "stated above. All carrier charges have been prepaid or secured."
        )
        elements.append(Paragraph(release_text, normal_style))
        elements.append(Spacer(1, 15))
        
        # Cargo Table
        container_display = shipment.container_number if shipment.container_number else "TBA"
        data_cargo = [
            ["CONTAINER NUMBER", "CONTAINER TYPE", "CARGO TYPE", "GROSS WEIGHT", "AVAILABILITY STATUS"],
            [container_display, shipment.container.container_type if shipment.container else "N/A", shipment.cargo_type, f"{shipment.weight} MT", "CLEARED FOR DELIVERY"]
        ]
        t_cargo = Table(data_cargo, colWidths=[130, 100, 100, 100, 110])
        t_cargo.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#cccccc")),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#00b4d8")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 9),
            ('PADDING', (0,0), (-1,-1), 10),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ]))
        elements.append(t_cargo)
        elements.append(Spacer(1, 40))
        
        # Terms & Signatures
        terms_do = (
            "1. The receiver is requested to verify the container number and seal integrity upon receipt.<br/>"
            "2. Empty container must be returned to the designated depot within 7 days from delivery date to avoid demurrage."
        )
        elements.append(Paragraph("<b>Notice & Instructions:</b>", normal_style))
        elements.append(Paragraph(terms_do, ParagraphStyle('DONotice', parent=styles['Normal'], fontSize=8, leading=10, textColor=colors.HexColor("#666666"))))
        elements.append(Spacer(1, 50))
        
        data_sig = [
            ["", "Authorised Signatory"],
            ["", "_____________________________________"],
            ["", "ShipOps Analytics Operations Team"]
        ]
        t_sig = Table(data_sig, colWidths=[300, 240])
        t_sig.setStyle(TableStyle([
            ('ALIGN', (1,0), (1,-1), 'CENTER'),
            ('FONTSIZE', (1,0), (1,-1), 8),
            ('PADDING', (0,0), (-1,-1), 2),
        ]))
        elements.append(t_sig)
        
        doc.build(elements)
        buffer.seek(0)
        return buffer

    @staticmethod
    def generate_invoice(shipment) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'InvTitle',
            fontName='Helvetica-Bold',
            fontSize=22,
            textColor=colors.HexColor("#0a192f"),
            alignment=2 # Right aligned
        )
        
        normal_style = ParagraphStyle('InvNormal', fontName='Helvetica', fontSize=9, textColor=colors.HexColor("#333333"), leading=12)
        bold_style = ParagraphStyle('InvBold', fontName='Helvetica-Bold', fontSize=9, textColor=colors.HexColor("#333333"), leading=12)
        
        elements = []
        
        # Header block (Logo/Company Name and Invoice title)
        data_header = [
            [Paragraph("<b>SHIPOPS ANALYTICS</b><br/>Maritime Operations & Logistics<br/>www.shipops-analytics.com", normal_style),
             Paragraph("SHIPPING INVOICE", title_style)]
        ]
        t_header = Table(data_header, colWidths=[270, 270])
        t_header.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 0),
        ]))
        elements.append(t_header)
        elements.append(Spacer(1, 20))
        
        # Invoice metadata
        inv_no = f"INV-{shipment.booking_number[3:]}"
        data_meta = [
            [
                Paragraph("<b>BILLED TO:</b><br/>" + shipment.customer.company_name + "<br/>" + shipment.customer.address + "<br/>GSTIN: " + shipment.customer.gst_number, normal_style),
                Paragraph(f"<b>Invoice Number:</b> {inv_no}<br/>"
                          f"<b>Invoice Date:</b> {datetime.now().strftime('%Y-%m-%d')}<br/>"
                          f"<b>Booking Ref:</b> {shipment.booking_number}<br/>"
                          f"<b>Vessel/Voyage:</b> {shipment.vessel_name}", normal_style)
            ]
        ]
        t_meta = Table(data_meta, colWidths=[270, 270])
        t_meta.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#dddddd")),
            ('PADDING', (0,0), (-1,-1), 8),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BACKGROUND', (0,0), (0,0), colors.HexColor("#f8f9fa")),
        ]))
        elements.append(t_meta)
        elements.append(Spacer(1, 20))
        
        # Charges details
        freight = float(shipment.freight_charges)
        doc_fee = 150.00
        handling_fee = 200.00
        customs_fee = 250.00
        subtotal = freight + doc_fee + handling_fee + customs_fee
        tax = subtotal * 0.18 # 18% GST
        total = subtotal + tax
        
        data_charges = [
            ["SR.", "DESCRIPTION", "UNIT PRICE (USD)", "QUANTITY", "TOTAL (USD)"],
            ["1", "Ocean Freight Charges (Port-to-Port Voyage)", f"${freight:,.2f}", "1 LOT", f"${freight:,.2f}"],
            ["2", "Documentation & Bill of Lading Issuance", f"${doc_fee:,.2f}", "1", f"${doc_fee:,.2f}"],
            ["3", "Origin & Destination Port Handling Charges", f"${handling_fee:,.2f}", "1", f"${handling_fee:,.2f}"],
            ["4", "Customs Documentation & Clearances", f"${customs_fee:,.2f}", "1", f"${customs_fee:,.2f}"],
            ["", "", "", "SUBTOTAL:", f"${subtotal:,.2f}"],
            ["", "", "", "GST (18%):", f"${tax:,.2f}"],
            ["", "", "", "TOTAL DUE:", f"${total:,.2f}"]
        ]
        
        t_charges = Table(data_charges, colWidths=[30, 250, 100, 80, 80])
        t_charges.setStyle(TableStyle([
            ('GRID', (0,0), (-1,4), 1, colors.HexColor("#cccccc")),
            ('GRID', (3,5), (-1,-1), 1, colors.HexColor("#cccccc")),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#0a192f")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 9),
            ('ALIGN', (2,0), (-1,-1), 'RIGHT'),
            ('ALIGN', (0,0), (0,4), 'CENTER'),
            ('ALIGN', (3,0), (3,4), 'CENTER'),
            ('FONTNAME', (3,5), (3,7), 'Helvetica-Bold'),
            ('FONTNAME', (4,7), (4,7), 'Helvetica-Bold'),
            ('BACKGROUND', (3,7), (4,7), colors.HexColor("#eef1f6")),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        elements.append(t_charges)
        elements.append(Spacer(1, 30))
        
        # Payment instructions
        pay_info = (
            "<b>Payment Terms:</b> Net 15 Days from Invoice Date.<br/>"
            "Please transfer the total due amount to ShipOps Bank Account:<br/>"
            "<b>Bank Name:</b> Maritime Federal Bank<br/>"
            "<b>Account Number:</b> 9876-5432-10-09<br/>"
            "<b>Routing / Swift Code:</b> MARIFEDNY1XX"
        )
        elements.append(Paragraph(pay_info, normal_style))
        
        doc.build(elements)
        buffer.seek(0)
        return buffer

    @staticmethod
    def generate_shipment_summary(shipment) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'SumTitle',
            fontName='Helvetica-Bold',
            fontSize=22,
            textColor=colors.HexColor("#0a192f"),
            spaceAfter=15,
            alignment=1
        )
        normal_style = ParagraphStyle('SumNormal', fontName='Helvetica', fontSize=9, textColor=colors.HexColor("#333333"), leading=12)
        
        elements = []
        elements.append(Paragraph(f"SHIPMENT SUMMARY: {shipment.shipment_id}", title_style))
        elements.append(Spacer(1, 10))
        
        data_summary = [
            ["SHIPMENT METRIC", "VALUE / DESCRIPTION"],
            ["Booking Number", shipment.booking_number],
            ["Customer Name", shipment.customer.company_name],
            ["Vessel Name", shipment.vessel_name],
            ["Origin Port", f"{shipment.origin_port.port_name} ({shipment.origin_port_code}), {shipment.origin_port.country}"],
            ["Destination Port", f"{shipment.destination_port.port_name} ({shipment.destination_port_code}), {shipment.destination_port.country}"],
            ["Cargo Description", f"{shipment.cargo_type} Cargo ({shipment.weight} MT)"],
            ["Container Assigned", shipment.container_number if shipment.container_number else "TBA"],
            ["ETD", shipment.etd.strftime('%Y-%m-%d %H:%M')],
            ["ETA", shipment.eta.strftime('%Y-%m-%d %H:%M')],
            ["Current Status", shipment.status.upper()],
            ["Total Freight Charges", f"${float(shipment.freight_charges):,.2f}"]
        ]
        t_summary = Table(data_summary, colWidths=[200, 340])
        t_summary.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#cccccc")),
            ('BACKGROUND', (0,0), (1,0), colors.HexColor("#0a192f")),
            ('TEXTCOLOR', (0,0), (1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
            ('PADDING', (0,0), (-1,-1), 8),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        elements.append(t_summary)
        
        doc.build(elements)
        buffer.seek(0)
        return buffer

    @staticmethod
    def generate_excel_report(report_type: str, data: list) -> io.BytesIO:
        """Generates structured Excel sheet using openpyxl based on report type"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Report Data"
        
        # Color codes: Navy header with White text
        header_fill = PatternFill(start_color="0A192F", end_color="0A192F", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        regular_font = Font(name="Calibri", size=11)
        bold_font = Font(name="Calibri", size=11, bold=True)
        
        thin_border = Border(
            left=Side(style='thin', color="DDDDDD"),
            right=Side(style='thin', color="DDDDDD"),
            top=Side(style='thin', color="DDDDDD"),
            bottom=Side(style='thin', color="DDDDDD")
        )
        
        double_bottom_border = Border(
            top=Side(style='thin', color="000000"),
            bottom=Side(style='double', color="000000")
        )

        align_center = Alignment(horizontal='center', vertical='center')
        align_right = Alignment(horizontal='right', vertical='center')
        align_left = Alignment(horizontal='left', vertical='center')

        if report_type == "revenue":
            headers = ["Shipment ID", "Booking No", "Customer Name", "Origin Port", "Dest Port", "Cargo Type", "ETD", "ETA", "Vessel", "Status", "Revenue (USD)"]
            ws.append(["SHIPOPS ANALYTICS - REVENUE REPORT"])
            ws.append([f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"])
            ws.append([]) # spacer
            ws.append(headers)
            
            # Formatting title block
            ws.merge_cells("A1:K1")
            ws["A1"].font = Font(name="Calibri", size=16, bold=True, color="0A192F")
            ws.merge_cells("A2:K2")
            ws["A2"].font = Font(name="Calibri", size=10, italic=True)
            
            # Seed data rows
            start_row = 5
            for idx, item in enumerate(data):
                row = [
                    item.shipment_id,
                    item.booking_number,
                    item.customer.company_name,
                    item.origin_port_code,
                    item.destination_port_code,
                    item.cargo_type,
                    item.etd.strftime('%Y-%m-%d'),
                    item.eta.strftime('%Y-%m-%d'),
                    item.vessel_name,
                    item.status,
                    float(item.freight_charges)
                ]
                ws.append(row)
                
            # Add summary total row
            last_row = len(data) + start_row - 1
            ws.append(["", "", "", "", "", "", "", "", "", "TOTAL REVENUE:", f"=SUM(K5:K{last_row})"])
            
            # Style header row
            for col in range(1, 12):
                cell = ws.cell(row=start_row - 1, column=col)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = align_center
                
            # Style data rows
            for r in range(start_row, last_row + 1):
                for c in range(1, 12):
                    cell = ws.cell(row=r, column=c)
                    cell.border = thin_border
                    cell.font = regular_font
                    if c in [1, 2, 4, 5, 7, 8, 10]:
                        cell.alignment = align_center
                    elif c == 11:
                        cell.alignment = align_right
                        cell.number_format = "$#,##0.00"
                        
            # Style total row
            tot_row = last_row + 1
            ws.cell(row=tot_row, column=10).font = bold_font
            ws.cell(row=tot_row, column=10).alignment = align_right
            tot_cell = ws.cell(row=tot_row, column=11)
            tot_cell.font = bold_font
            tot_cell.alignment = align_right
            tot_cell.number_format = "$#,##0.00"
            tot_cell.border = double_bottom_border

        elif report_type == "delayed":
            headers = ["Shipment ID", "Booking No", "Customer Name", "Origin Port", "Dest Port", "Vessel", "ETD", "Original ETA", "Current Status", "Delay Duration (Days)"]
            ws.append(["SHIPOPS ANALYTICS - DELAYED SHIPMENT REPORT"])
            ws.append([f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"])
            ws.append([])
            ws.append(headers)
            
            ws.merge_cells("A1:J1")
            ws["A1"].font = Font(name="Calibri", size=16, bold=True, color="0A192F")
            ws.merge_cells("A2:J2")
            ws["A2"].font = Font(name="Calibri", size=10, italic=True)
            
            start_row = 5
            for item in data:
                # Estimate delay duration
                delay_days = max(1, (item.eta - item.etd).days - 5)
                row = [
                    item.shipment_id,
                    item.booking_number,
                    item.customer.company_name,
                    item.origin_port_code,
                    item.destination_port_code,
                    item.vessel_name,
                    item.etd.strftime('%Y-%m-%d'),
                    item.eta.strftime('%Y-%m-%d'),
                    item.status,
                    delay_days
                ]
                ws.append(row)
                
            last_row = len(data) + start_row - 1
            
            for col in range(1, 11):
                cell = ws.cell(row=start_row - 1, column=col)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = align_center
                
            for r in range(start_row, last_row + 1):
                for c in range(1, 11):
                    cell = ws.cell(row=r, column=c)
                    cell.border = thin_border
                    cell.font = regular_font
                    if c in [1, 2, 4, 5, 7, 8, 9, 10]:
                        cell.alignment = align_center

        else: # general shipment list report
            headers = ["Shipment ID", "Booking No", "Customer Name", "Origin Port", "Dest Port", "Cargo Type", "Weight (MT)", "Vessel", "ETD", "ETA", "Status", "Freight Charges"]
            ws.append([f"SHIPOPS ANALYTICS - SHIPMENT REPORT ({report_type.upper()})"])
            ws.append([f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"])
            ws.append([])
            ws.append(headers)
            
            ws.merge_cells("A1:L1")
            ws["A1"].font = Font(name="Calibri", size=16, bold=True, color="0A192F")
            ws.merge_cells("A2:L2")
            ws["A2"].font = Font(name="Calibri", size=10, italic=True)
            
            start_row = 5
            for item in data:
                row = [
                    item.shipment_id,
                    item.booking_number,
                    item.customer.company_name,
                    item.origin_port_code,
                    item.destination_port_code,
                    item.cargo_type,
                    float(item.weight),
                    item.vessel_name,
                    item.etd.strftime('%Y-%m-%d'),
                    item.eta.strftime('%Y-%m-%d'),
                    item.status,
                    float(item.freight_charges)
                ]
                ws.append(row)
                
            last_row = len(data) + start_row - 1
            ws.append(["", "", "", "", "", "", "", "", "", "", "TOTAL FREIGHT:", f"=SUM(L5:L{last_row})"])
            
            for col in range(1, 13):
                cell = ws.cell(row=start_row - 1, column=col)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = align_center
                
            for r in range(start_row, last_row + 1):
                for c in range(1, 13):
                    cell = ws.cell(row=r, column=c)
                    cell.border = thin_border
                    cell.font = regular_font
                    if c in [1, 2, 4, 5, 9, 10, 11]:
                        cell.alignment = align_center
                    elif c in [7, 12]:
                        cell.alignment = align_right
                        if c == 12:
                            cell.number_format = "$#,##0.00"
                        else:
                            cell.number_format = "#,##0.00"
                            
            tot_row = last_row + 1
            ws.cell(row=tot_row, column=11).font = bold_font
            ws.cell(row=tot_row, column=11).alignment = align_right
            tot_cell = ws.cell(row=tot_row, column=12)
            tot_cell.font = bold_font
            tot_cell.alignment = align_right
            tot_cell.number_format = "$#,##0.00"
            tot_cell.border = double_bottom_border

        # Auto-adjust column widths
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            # Skip title and date rows for width calculation
            for cell in col[3:]:
                val = str(cell.value or '')
                if len(val) > max_len:
                    max_len = len(val)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer

def random_voyage_num(bkn):
    # Deterministic voyage code from booking number for consistency
    val = sum(ord(char) for char in bkn)
    return f"{val % 999:03d}E"
