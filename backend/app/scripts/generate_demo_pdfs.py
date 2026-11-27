import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def create_pdf(filename, title, pages_content, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    file_path = os.path.join(output_dir, filename)
    doc = SimpleDocTemplate(
        file_path,
        pagesize=letter,
        rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#102a43'),
        spaceAfter=14
    )
    h2_style = ParagraphStyle(
        'DocH2',
        parent=styles['Heading2'],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#334e68'),
        spaceBefore=12,
        spaceAfter=8
    )
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#243b53'),
        spaceAfter=8
    )
    callout_style = ParagraphStyle(
        'DocCallout',
        parent=styles['Normal'],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#486581'),
        backColor=colors.HexColor('#f0f4f8'),
        borderPadding=6,
        spaceBefore=6,
        spaceAfter=8
    )

    story = []
    
    for page_idx, page_sections in enumerate(pages_content):
        if page_idx > 0:
            story.append(PageBreak())
        
        # Header for the document
        story.append(Paragraph(f"<b>TechNova Solutions Official Knowledge Base</b>", callout_style))
        story.append(Paragraph(title, title_style))
        story.append(Paragraph(f"<i>Document: {filename} &bull; Page {page_idx + 1} of {len(pages_content)}</i>", callout_style))
        story.append(Spacer(1, 10))
        
        for section in page_sections:
            sec_title = section.get('title')
            sec_text = section.get('text', '')
            if sec_title:
                story.append(Paragraph(sec_title, h2_style))
            if sec_text:
                for para in sec_text.split('\n\n'):
                    if para.strip():
                        story.append(Paragraph(para.strip(), body_style))
            if 'table' in section:
                table_data = section['table']
                t = Table(table_data, colWidths=[150, 200, 150])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#d9e2ec')),
                    ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#102a43')),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                    ('BOTTOMPADDING', (0,0), (-1,0), 6),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#bcccdc')),
                ]))
                story.append(t)
                story.append(Spacer(1, 8))

    doc.build(story)
    print(f"Generated: {file_path}")

def generate_all():
    target_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "knowledge_base_demo"))
    os.makedirs(target_dir, exist_ok=True)
    
    # 01 Company Guidelines
    create_pdf(
        "01_Company_Guidelines.pdf",
        "Company Code of Conduct and Customer Interaction Guidelines",
        [
            [
                {
                    "title": "1. Purpose and Philosophy",
                    "text": "TechNova Solutions is committed to providing outstanding, transparent, and respectful customer service. Our AI and human support systems are designed to deliver factual, helpful, and courteous communication across all channels.\n\nAll official communications must represent our brand with empathy, accuracy, and clear direction. We never promise unauthorized compensation or guarantee unverified exceptions."
                },
                {
                    "title": "2. Tone and Style Standards",
                    "text": "Every response must begin with a cordial greeting, address the customer by name if known, provide direct answers substantiated by official policies, and close with a supportive sign-off from the TechNova Support Team.\n\nAgents and AI assistants must never speculate about unannounced features or fabricate policy exceptions."
                }
            ],
            [
                {
                    "title": "3. Escalation Protocols",
                    "text": "Requests involving suspected fraud, legal representation, unresolved billing disputes over $500, or abusive correspondence must be marked for human review immediately.\n\nWhen a customer is frustrated, acknowledge the inconvenience sincerely while maintaining objective policy adherence."
                }
            ]
        ],
        target_dir
    )

    # 02 Refund and Return Policy
    create_pdf(
        "02_Refund_Return_Policy.pdf",
        "Official Refund and Return Policy",
        [
            [
                {
                    "title": "1. Eligibility Period and Conditions",
                    "text": "TechNova Solutions provides a comprehensive 30-day return window starting from the verified delivery date. Customers who submit a return request within 10 days of delivery are eligible for an immediate full refund to their original payment method without any restocking fees.\n\nTo qualify for a refund, products must be in their original packaging, including all accessories, power adapters, manuals, and protective packaging. The serial number must match TechNova sales records."
                },
                {
                    "title": "2. Exclusions and Non-Refundable Items",
                    "text": "Opened software licenses, personalized custom engravings, downloadable digital products, and items with customer-induced liquid or impact damage are strictly non-refundable.\n\nPromotional bundle items must be returned in their entirety to receive a full refund."
                }
            ],
            [
                {
                    "title": "3. Return Process and Timelines",
                    "text": "To initiate a return, customers must request a Return Merchandise Authorization (RMA) through support@technova.example.com or via their customer portal.\n\nOnce the return shipment is delivered to our central inspection facility, inspection takes 2 business days. Approved refunds are credited to the customer's original payment method within 5 to 7 business days depending on their financial institution.\n\nReturn shipping is prepaid for all returns initiated within 14 days of delivery."
                }
            ]
        ],
        target_dir
    )

    # 03 Shipping & Delivery Guidelines
    create_pdf(
        "03_Shipping_Delivery_Guidelines.pdf",
        "Shipping, Fulfillment and Delivery Guidelines",
        [
            [
                {
                    "title": "1. Order Processing and Dispatch Times",
                    "text": "All in-stock orders are processed and dispatched within 1 to 2 business days (Monday through Friday, excluding public holidays). Orders placed after 2:00 PM EST are dispatched the next business day.\n\nUpon dispatch, an automated notification containing an active carrier tracking number (FedEx, UPS, or DHL) is sent to the customer's registered email address."
                },
                {
                    "title": "2. Shipping Options and Transit Times",
                    "text": "TechNova offers two primary domestic shipping tiers:\n\n1. Standard Shipping: 3 to 5 business days delivery. Free on orders exceeding $50.00, or a flat $5.99 rate for smaller orders.\n\n2. Express Priority Shipping: 1 to 2 business days delivery for a flat fee of $19.99.\n\nInternational shipments typically take 6 to 10 business days and are subject to destination customs clearance."
                }
            ],
            [
                {
                    "title": "3. Shipment Tracking and Delivery Issues",
                    "text": "Customers can track parcels in real time at https://track.technova.example.com by entering their order number and email.\n\nIf a parcel shows 'Delivered' but cannot be found, customers should check with neighbors and building management, then allow 24 hours as carrier GPS updates occasionally precede physical drop-off. If still missing, our team initiates a carrier investigation within 48 hours."
                }
            ]
        ],
        target_dir
    )

    # 04 Product Catalog
    create_pdf(
        "04_Product_Catalog.pdf",
        "Official TechNova Hardware and Product Catalog 2026",
        [
            [
                {
                    "title": "1. Laptop and Desktop Systems",
                    "text": "TechNova flagship personal computing systems are engineered with our energy-efficient silicon architecture.",
                    "table": [
                        ["Product Name", "Key Specifications", "Official Retail Price"],
                        ["NovaBook Air 14", "14-inch OLED, 16GB RAM, 512GB SSD, 18hr Battery", "$1,199.00 USD"],
                        ["NovaBook Pro 16", "16-inch 120Hz Mini-LED, 32GB RAM, 1TB SSD, M-Pro GPU", "$1,899.00 USD"],
                        ["NovaDesk Studio", "Compact Workstation, 64GB RAM, 2TB SSD, Ultra CPU", "$2,499.00 USD"]
                    ]
                },
                {
                    "title": "2. Tablets and Mobile Accessories",
                    "text": "Designed for creative professionals and mobile productivity.",
                    "table": [
                        ["Product Name", "Key Specifications", "Official Retail Price"],
                        ["NovaTab Ultra 11", "11-inch Liquid Retina, Stylus Ready, 256GB", "$649.00 USD"],
                        ["NovaPod Pro Earbuds", "Active Noise Cancellation, Spatial Audio, 30hr Case", "$179.00 USD"],
                        ["NovaPulse Smartwatch", "ECG, SpO2, Sapphire Glass, Titanium Chassis", "$249.00 USD"]
                    ]
                }
            ],
            [
                {
                    "title": "3. Accessories and Extended Services",
                    "text": "Essential accessories and service plans:\n\n- TechNova 100W Multi-Port GaN Charger: $69.00 USD\n- TechNova Magnetic Precision Stylus: $99.00 USD\n- TechNova Care+ 2-Year Extended Protection: $149.00 USD for NovaBook Air 14, $229.00 USD for NovaBook Pro 16.\n\nAll pricing is subject to standard applicable state and regional taxes."
                }
            ]
        ],
        target_dir
    )

    # 05 Warranty Guidelines
    create_pdf(
        "05_Warranty_Guidelines.pdf",
        "Limited Hardware Warranty and Protection Guidelines",
        [
            [
                {
                    "title": "1. Standard Limited Warranty Coverage",
                    "text": "All new TechNova hardware includes a 1-year limited manufacturer warranty from the verified purchase date. The standard warranty covers defects in materials, manufacturing workmanship, logic board failures, display panel malfunctions, and battery capacity degradation below 80% of original rating within the first 12 months."
                },
                {
                    "title": "2. Exclusions from Standard Warranty",
                    "text": "The standard warranty does not cover: accidental drops, cracked displays resulting from external force, water or beverage spills, cosmetic wear and tear, unauthorized third-party repairs or motherboard modifications, or damage caused by non-certified power adapters."
                }
            ],
            [
                {
                    "title": "3. TechNova Care+ Protection Plan",
                    "text": "Customers who purchased TechNova Care+ receive up to 2 accidental damage repair claims per 12-month period subject to a nominal $49 service deductible for screen damage or $99 for liquid spill repairs. TechNova Care+ also provides express replacement service with overnight loaner dispatch."
                }
            ]
        ],
        target_dir
    )

    # 06 Payment and Billing Policy
    create_pdf(
        "06_Payment_and_Billing_Policy.pdf",
        "Payment Methods, Billing, and Invoice Policy",
        [
            [
                {
                    "title": "1. Accepted Payment Methods",
                    "text": "TechNova Solutions accepts major credit and debit cards (Visa, MasterCard, American Express, Discover), PayPal, Apple Pay, Google Pay, and Wire Transfer for commercial B2B orders above $2,500.\n\nAll transactions are encrypted with 256-bit SSL protocols. TechNova never stores full card numbers on internal servers."
                },
                {
                    "title": "2. Invoicing and Tax Exemptions",
                    "text": "PDF VAT/Sales Tax invoices are automatically generated and linked in the confirmation email upon order authorization. Tax-exempt corporate entities must submit valid exemption certificates prior to order placement to avoid sales tax calculation."
                }
            ],
            [
                {
                    "title": "3. Chargebacks and Billing Inquiries",
                    "text": "Before initiating a credit card dispute or chargeback, customers are strongly encouraged to contact billing@technova.example.com. Most billing discrepancies (such as duplicate holds or subscription adjustments) are resolved in under 24 business hours."
                }
            ]
        ],
        target_dir
    )

    # 07 Customer Support FAQ
    create_pdf(
        "07_Customer_Support_FAQ.pdf",
        "Frequently Asked Questions and Support Procedures",
        [
            [
                {
                    "title": "1. General Support Information",
                    "text": "Customer Support Hours: Monday - Friday 8:00 AM to 8:00 PM EST, Saturday 9:00 AM to 5:00 PM EST.\nSupport Email: support@technova.example.com\nPriority Support Hotline: 1-800-555-NOVA (6682)\nResponse Time Commitment: Email inquiries answered within 4 business hours."
                },
                {
                    "title": "2. Frequently Asked Technical Questions",
                    "text": "Q: Can I upgrade the RAM on my NovaBook Air 14?\nA: No, RAM is unified on-board silicon memory and cannot be expanded after purchase. Storage expansion is available via high-speed Thunderbolt 4 external drives.\n\nQ: How do I perform a factory reset on my NovaTab Ultra?\nA: Navigate to Settings > System > Reset Options > Erase All Data (Factory Reset). Back up your data first."
                }
            ],
            [
                {
                    "title": "3. Troubleshooting Orders and Accounts",
                    "text": "Q: What if I didn't receive my order confirmation email?\nA: Check your spam or junk folder. If missing after 30 minutes, verify that the order was placed under the correct email address or contact support with your payment transaction ID.\n\nQ: Can I change my delivery address after placing an order?\nA: Address adjustments can be made within 1 hour of order placement before warehouse processing begins."
                }
            ]
        ],
        target_dir
    )

if __name__ == "__main__":
    generate_all()
