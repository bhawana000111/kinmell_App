from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from django.conf import settings
from django.http import HttpResponse
from django.template.loader import render_to_string
from io import BytesIO
import os
from datetime import datetime


def generate_invoice_pdf(order):
    """
    Generate PDF invoice for an order
    """
    buffer = BytesIO()
    
    # Create the PDF object, using the buffer as its "file."
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        textColor=colors.HexColor('#2c3e50'),
        alignment=1  # Center alignment
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=12,
        textColor=colors.HexColor('#34495e'),
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
        textColor=colors.HexColor('#2c3e50')
    )
    
    # Add company logo if exists
    try:
        logo_path = os.path.join(settings.STATIC_ROOT or settings.BASE_DIR, 'static', 'images', 'logo.png')
        if os.path.exists(logo_path):
            logo = Image(logo_path, width=2*inch, height=1*inch)
            elements.append(logo)
            elements.append(Spacer(1, 12))
    except:
        pass
    
    # Title
    elements.append(Paragraph("INVOICE", title_style))
    elements.append(Spacer(1, 12))
    
    # Invoice details table
    invoice_data = [
        ['Invoice Number:', f'INV-{order.id}'],
        ['Order Number:', f'ORD-{order.id}'],
        ['Invoice Date:', datetime.now().strftime('%B %d, %Y')],
        ['Order Date:', order.created_at.strftime('%B %d, %Y')],
        ['Payment Status:', order.get_payment_status_display()],
        ['Order Status:', order.get_status_display()],
    ]
    
    invoice_table = Table(invoice_data, colWidths=[2*inch, 3*inch])
    invoice_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    
    elements.append(invoice_table)
    elements.append(Spacer(1, 20))
    
    # Billing and Shipping Information
    elements.append(Paragraph("BILLING & SHIPPING INFORMATION", heading_style))
    
    billing_shipping_data = []
    
    # Customer information
    customer_info = [
        f"Customer: {order.user.get_full_name() or order.user.username}",
        f"Email: {order.user.email}",
    ]
    
    # Shipping address
    if order.shipping_address:
        shipping_info = [
            f"Shipping Address:",
            f"{order.shipping_address.full_name}",
            f"{order.shipping_address.address_line_1}",
        ]
        if order.shipping_address.address_line_2:
            shipping_info.append(f"{order.shipping_address.address_line_2}")
        shipping_info.extend([
            f"{order.shipping_address.city}, {order.shipping_address.state}",
            f"{order.shipping_address.postal_code}",
            f"{order.shipping_address.country}",
        ])
        if order.shipping_address.phone_number:
            shipping_info.append(f"Phone: {order.shipping_address.phone_number}")
    else:
        shipping_info = ["Shipping Address: Not provided"]
    
    # Create two-column layout for customer and shipping info
    billing_shipping_data = [
        ['\n'.join(customer_info), '\n'.join(shipping_info)]
    ]
    
    billing_shipping_table = Table(billing_shipping_data, colWidths=[3*inch, 3*inch])
    billing_shipping_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))
    
    elements.append(billing_shipping_table)
    elements.append(Spacer(1, 20))
    
    # Order Items
    elements.append(Paragraph("ORDER ITEMS", heading_style))
    
    # Items table header
    items_data = [
        ['Product', 'SKU', 'Qty', 'Unit Price', 'Total']
    ]
    
    # Add order items
    for item in order.items.all():
        items_data.append([
            item.product.title[:40] + ('...' if len(item.product.title) > 40 else ''),
            item.product.sku or 'N/A',
            str(item.quantity),
            f'${item.price:.2f}',
            f'${item.get_total_price():.2f}'
        ])
    
    # Add totals
    items_data.extend([
        ['', '', '', 'Subtotal:', f'${order.subtotal:.2f}'],
        ['', '', '', 'Shipping:', f'${order.shipping_cost:.2f}'],
        ['', '', '', 'Tax:', f'${order.tax_amount:.2f}'],
    ])
    
    # Add discount if applicable
    if order.discount_amount > 0:
        items_data.append(['', '', '', 'Discount:', f'-${order.discount_amount:.2f}'])
    
    items_data.append(['', '', '', 'TOTAL:', f'${order.total_amount:.2f}'])
    
    items_table = Table(items_data, colWidths=[3*inch, 1*inch, 0.7*inch, 1*inch, 1*inch])
    items_table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        
        # Data rows
        ('FONTNAME', (0, 1), (-1, -4), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -4), 10),
        ('ALIGN', (0, 1), (0, -4), 'LEFT'),  # Product names left-aligned
        ('ROWBACKGROUNDS', (0, 1), (-1, -4), [colors.beige, colors.white]),
        
        # Totals section
        ('FONTNAME', (0, -4), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -4), (-1, -1), 10),
        ('ALIGN', (3, -4), (3, -1), 'RIGHT'),
        ('ALIGN', (4, -4), (4, -1), 'RIGHT'),
        
        # Final total row
        ('BACKGROUND', (3, -1), (-1, -1), colors.HexColor('#2c3e50')),
        ('TEXTCOLOR', (3, -1), (-1, -1), colors.whitesmoke),
        ('FONTSIZE', (3, -1), (-1, -1), 12),
        
        # Grid
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    elements.append(items_table)
    elements.append(Spacer(1, 30))
    
    # Footer
    footer_text = """
    <para align=center>
    <b>Thank you for your business!</b><br/>
    Kinmel Ecommerce - Your trusted online marketplace<br/>
    For support, contact us at support@kinmel.com
    </para>
    """
    
    elements.append(Paragraph(footer_text, normal_style))
    
    # Build PDF
    doc.build(elements)
    
    # Get the value of the BytesIO buffer and return it
    pdf = buffer.getvalue()
    buffer.close()
    
    return pdf


def generate_invoice_response(order):
    """
    Generate HTTP response with PDF invoice
    """
    pdf = generate_invoice_pdf(order)
    
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice-{order.id}.pdf"'
    
    return response


def save_invoice_pdf(order, file_path=None):
    """
    Save invoice PDF to file system
    """
    if not file_path:
        # Create invoices directory if it doesn't exist
        invoices_dir = os.path.join(settings.MEDIA_ROOT, 'invoices')
        os.makedirs(invoices_dir, exist_ok=True)
        file_path = os.path.join(invoices_dir, f'invoice-{order.id}.pdf')
    
    pdf = generate_invoice_pdf(order)
    
    with open(file_path, 'wb') as f:
        f.write(pdf)
    
    return file_path
