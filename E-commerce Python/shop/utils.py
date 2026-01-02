from django.template.loader import get_template
from xhtml2pdf import pisa
from django.core.mail import EmailMessage
from django.core.mail import send_mail
from django.conf import settings
from django.core.mail import EmailMessage
import os


def generate_invoice_pdf(order):
    order_items = order.orderitems.all()

    template = get_template('shop/invoice_template.html') 
    html = template.render({'order': order, 'order_items': order_items})

    invoice_dir = 'media/invoices/'
    os.makedirs(invoice_dir, exist_ok=True) 

    file_path = os.path.join(invoice_dir, f'invoice_{order.id}.pdf')
    with open(file_path, "wb+") as file:
        pisa.CreatePDF(html, dest=file)

    return file_path

def send_invoice_email(recipient_email, invoice_path):
    subject = "Your Invoice from E-Commerce"
    message = "Thank you for your purchase. Please find your invoice attached."

    email = EmailMessage(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient_email])
    email.attach_file(invoice_path)
    email.send()
