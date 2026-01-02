from django.shortcuts import render,redirect
import json
from .models import *
from django.contrib import messages
from shop.form import CustomUserForm
from django.contrib.auth import authenticate,login,logout
from django.http import JsonResponse

import razorpay
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponseBadRequest
from .models import Cart
from django.http import HttpResponse
from .utils import generate_invoice_pdf
from .utils import generate_invoice_pdf,send_invoice_email
from .models import Order
from django.db import transaction



def home(request):
    products = Product.objects.filter(trending=1)
    return render(request,"shop/index.html",{"products": products})


def logout_page(request):
    if request.user.is_authenticated:
        logout(request)
        messages.success(request,"Logged out Successfully!")
        return redirect("/")

def login_page(request):
    if request.user.is_authenticated:
        return redirect("/")
    else:
        if request.method == 'POST':
            name=request.POST.get('username')
            pwd=request.POST.get('password')
            user=authenticate(request,username=name,password=pwd)
            if user is not None: 
                login(request,user)
                messages.success(request,"Logged in Successfully!")
                return redirect("/")
            else:
                messages.error(request,"Invalid User Name and Password")
        return render(request,"shop/login.html")

def register(request):
    form = CustomUserForm()
    if request.method=='POST':
        form=CustomUserForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request,"Registration Success You Can Login Now..!")
            return redirect('/login')
    return render(request,"shop/register.html",{'form':form})

def collections(request):
    catagory = Catagory.objects.filter(status=0)
    return render(request,"shop/collections.html", {"catagory": catagory})
    # return render(request, 'shop/collections.html', context)


def collectionsview(request,name):
    if(Catagory.objects.filter(name=name,status=0)):
        products = Product.objects.filter(catagory__name = name)
        return render(request,"shop/products/index.html", {"products": products,"catagory_name":name})
    else:
        messages.warning(request,"No Such Catagory Found")
        return redirect('collections')

def product_details(request,cname,pname):
    if(Catagory.objects.filter(name=cname,status=0)):
        if(Product.objects.filter(name=pname,status=0)):
            products = Product.objects.filter(name=pname,status=0).first()
            return render(request,"shop/products/product_details.html", {"products": products})
        else:
            messages.warning(request,"No Such Catagory Found")
            return redirect('collections',cname)
    else:
        messages.warning(request,"No Such Catagory Found")
        return redirect('collections',cname)

def add_to_cart(request):
    if request.headers.get('x-requested-with')=='XMLHttpRequest':
        if request.user.is_authenticated:
            data = json.load(request)
            product_qty = data['product_qty']
            product_id = data['pid']
            # print(request.user.id)
            product_status = Product.objects.get(id=product_id)
            if product_status:
                if Cart.objects.filter(user=request.user.id,product_id=product_id):
                    return JsonResponse({'status':'Product Already in cart'},status=200)
                else:
                    if product_status.quantity>=product_qty:
                        Cart.objects.create(user=request.user,product_id=product_id,product_qty=product_qty)
                        return JsonResponse({'status':'Product Added to cart successfully'},status=200)
                    else:
                        return JsonResponse({'status':'Product Stack not Available'},status=200)
        else:
            return JsonResponse({'status':'Login to Add Cart'},status=200)
    else:
        return JsonResponse({'status':'Invalid Access'},status=200)
    
# def cart_page(request):
#     if request.user.is_authenticated:
#         cart = Cart.objects.filter(user=request.user)
#         return render(request,"shop/cart.html",{"cart":cart})
#     else:
#         return redirect("/")
    
def cart_page(request):
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user)
        
        total_price = 0
        for item in cart:
            total_price += item.product.selling_price * item.product_qty

        return render(request, "shop/cart.html", {
            "cart": cart,
            "total_price": total_price
        })
    else:
        return redirect("/")

def remove_cart(request,cid):
    cartitem = Cart.objects.get(id=cid)
    cartitem.delete()
    return redirect("/cart")
    
def fav_page(request):
   if request.headers.get('x-requested-with')=='XMLHttpRequest':
    if request.user.is_authenticated:
      data=json.load(request)
      product_id=data['pid']
      product_status=Product.objects.get(id=product_id)
      if product_status:
         if Favourite.objects.filter(user=request.user.id,product_id=product_id):
          return JsonResponse({'status':'Product Already in Favourite'}, status=200)
         else:
          Favourite.objects.create(user=request.user,product_id=product_id)
          return JsonResponse({'status':'Product Added to Favourite'}, status=200)
    else:
      return JsonResponse({'status':'Login to Add Favourite'}, status=200)
   else:
    return JsonResponse({'status':'Invalid Access'}, status=200)
   
def favviewpage(request):
    if request.user.is_authenticated:
        fav = Favourite.objects.filter(user=request.user)
        return render(request,"shop/fav.html",{"fav":fav})
    else:
        return redirect("/")
    
def remove_fav(request,fid):
  item=Favourite.objects.get(id=fid)
  item.delete()
  return redirect("/favviewpage")

#------------------------
# def checkout(request):
#     if request.method == "POST":
#         rupees = float(request.POST.get("amount"))  # e.g. 40.00
#         amount = int(rupees * 100)  # convert ₹ to paise

#         client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
#         payment = client.order.create({'amount': amount, 'currency': 'INR', 'payment_capture': '1'})

#         context = {
#             'payment': payment,
#             'key_id': settings.RAZORPAY_KEY_ID,
#             'amount_rupees': rupees,  # for button display
#         }
#         return render(request, "shop/checkout.html", context)
#     return HttpResponseBadRequest("Invalid request")

def checkout(request):
    if request.method == "POST":
        # Get the total amount (converted to paise) from the form
        rupees = float(request.POST.get("amount"))  # e.g., 40.00
        amount = int(rupees * 100)  # convert ₹ to paise
 
        # Razorpay Client setup
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        payment = client.order.create({'amount': amount, 'currency': 'INR', 'payment_capture': '1'})
 
        # Create the Order (this will save it to the database)
        order = Order.objects.create(
            user=request.user,
            total_price=rupees,
            payment_mode="Razorpay",  # You can also have this dynamic depending on the payment method
            status="Pending",
            tracking_no="Track1234"  # This can be dynamically generated or left as is
        )
 
        # Create OrderItems for each item in the user's cart
        cart_items = Cart.objects.filter(user=request.user)
        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                price=cart_item.product.selling_price,
                quantity=cart_item.product_qty
            )
 
        # Save the order_id in session to be used after payment success
        request.session['order_id'] = order.id
 
        context = {
            'payment': payment,
            'key_id': settings.RAZORPAY_KEY_ID,
            'amount_rupees': rupees,  # for button display
        }
        return render(request, "shop/checkout.html", context)
 
    return HttpResponseBadRequest("Invalid request")
 


# def payment_success(request):
#     payment_id = request.GET.get("payment_id")
#     return render(request, "shop/payment_success.html", {"payment_id": payment_id})

        
# def payment_success(request):
#     payment_id = request.GET.get('payment_id')
#     if payment_id is None:
#         return HttpResponse("Payment ID not provided", status=400)

#     try:
#         # Here we should find order based on session/cart ID or other known data
#         # EXAMPLE: You saved order_id inside session during checkout
#         order_id = request.session.get('order_id')  
#         order = Order.objects.get(id=order_id)

#         # Update Order with payment ID
#         order.payment_id = payment_id
#         order.status = "Completed"
#         order.save()

#     except Order.DoesNotExist:
#         return HttpResponse("Order not found!", status=404)

#     # Now generate Invoice
#     invoice_path = generate_invoice_pdf(order)
#     send_invoice_email(order.user.email, invoice_path)

#     return render(request, 'shop/payment_success.html', {'order': order})

def payment_success(request):
    payment_id = request.GET.get('payment_id')
    
    # Check if payment ID is provided
    if payment_id is None:
        return HttpResponse("Payment ID not provided", status=400)

    try:
        # Retrieve the order ID from the session
        order_id = request.session.get('order_id')
        if not order_id:
            return HttpResponse("Order ID is missing from session", status=400)

        # Retrieve the Order object
        order = Order.objects.get(id=order_id)

        # Using a transaction to ensure atomicity of updates
        with transaction.atomic():
            # Update order with payment ID and status
            order.payment_id = payment_id
            order.status = "Completed"
            order.save()

        # Generate invoice PDF
        invoice_path = generate_invoice_pdf(order)

        # Send invoice email
        send_invoice_email(order.user.email, invoice_path)

        # Clear the cart (session-based cart example)
        request.session.pop('cart', None)

    except Order.DoesNotExist:
        return HttpResponse("Order not found!", status=404)
    except Exception as e:
        # Log the error (for debugging or alerting purposes)
        return HttpResponse(f"An error occurred: {str(e)}", status=500)

    # Render the success page with order details
    return render(request, 'shop/payment_success.html', {'order': order})



