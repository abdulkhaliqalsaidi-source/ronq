"""
Enterprise Role-Based Access Control (RBAC) Setup for Jarir Bookstore:
1. مدير المتجر (Store Manager / Admin): Full store control.
2. موظف مبيعات (Sales): Orders processing, catalog viewing, customer communication.
3. مسؤول المستودع (Warehouse / Fulfillment): Inventory updates, order picking & packing.
4. كاشير المعرض (Branch Cashier): Click & collect order verification and pickup handoff.
5. مندوب التوصيل (Courier): Viewing assigned orders, updating delivery status, capturing delivery proof.
6. دعم العملاء (Customer Support): Reading orders, managing customer support inquiries.
7. المحاسبة والمالية (Finance & Tax): ZATCA invoices, payment transactions, refund proofs, tax reports.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from core.models import StoreSettings, StoreBranch, TaxClass, HeroBanner, PromoBanner, FAQItem, StaticPage
from catalog.models import Category, Product, ProductImage, ProductVariant, Brand, Collection, BookMetadata
from delivery.models import Zone, Courier
from orders.models import Order, OrderItem, OrderStatusEvent
from payments.models import PaymentMethod, PaymentProof
from customers.models import Customer
from notifications.models import NotificationTemplate, NotificationLog


class Command(BaseCommand):
    help = "تهيئة مجموعات وصلاحيات الأدوار المؤسسية لمنظومة مكتبة جرير (7 أدوار)"

    def handle(self, *args, **options):
        # 1. Store Manager (Full access)
        manager_group, _ = Group.objects.get_or_create(name="مدير المتجر")
        all_models = [
            StoreSettings, StoreBranch, TaxClass, HeroBanner, PromoBanner, FAQItem, StaticPage,
            Category, Product, ProductImage, ProductVariant, Brand, Collection, BookMetadata,
            Zone, Courier, Order, OrderItem, OrderStatusEvent, PaymentMethod, PaymentProof,
            Customer, NotificationTemplate, NotificationLog
        ]
        manager_permissions = []
        for model in all_models:
            ct = ContentType.objects.get_for_model(model)
            manager_permissions.extend(Permission.objects.filter(content_type=ct))
        manager_group.permissions.set(manager_permissions)
        self.stdout.write(self.style.SUCCESS("✓ 1. مدير المتجر: صلاحيات شاملة"))

        # 2. Sales Employee
        sales_group, _ = Group.objects.get_or_create(name="موظف مبيعات")
        sales_models_view = [Category, Product, ProductVariant, Brand, Collection, Zone, Customer, PaymentMethod]
        sales_permissions = []
        for model in sales_models_view:
            ct = ContentType.objects.get_for_model(model)
            sales_permissions.extend(Permission.objects.filter(content_type=ct, codename__startswith="view_"))
        for model in [Order, OrderItem, OrderStatusEvent, PaymentProof]:
            ct = ContentType.objects.get_for_model(model)
            sales_permissions.extend(Permission.objects.filter(
                content_type=ct,
                codename__in=[f"view_{model._meta.model_name}", f"change_{model._meta.model_name}"]
            ))
        sales_group.permissions.set(sales_permissions)
        self.stdout.write(self.style.SUCCESS("✓ 2. موظف مبيعات: متابعة وتحديث الطلبات والكتالوج"))

        # 3. Warehouse / Fulfillment
        warehouse_group, _ = Group.objects.get_or_create(name="مسؤول المستودع والتجهيز")
        warehouse_permissions = []
        for model in [Product, ProductVariant]:
            ct = ContentType.objects.get_for_model(model)
            warehouse_permissions.extend(Permission.objects.filter(
                content_type=ct,
                codename__in=[f"view_{model._meta.model_name}", f"change_{model._meta.model_name}"]
            ))
        for model in [Order, OrderItem, OrderStatusEvent]:
            ct = ContentType.objects.get_for_model(model)
            warehouse_permissions.extend(Permission.objects.filter(
                content_type=ct,
                codename__in=[f"view_{model._meta.model_name}", f"change_{model._meta.model_name}"]
            ))
        warehouse_group.permissions.set(warehouse_permissions)
        self.stdout.write(self.style.SUCCESS("✓ 3. مسؤول المستودع: إدارة المخزون وتجهيز الطلبات"))

        # 4. Branch Cashier
        cashier_group, _ = Group.objects.get_or_create(name="كاشير المعرض")
        cashier_permissions = []
        for model in [StoreBranch, Product, ProductVariant]:
            ct = ContentType.objects.get_for_model(model)
            cashier_permissions.extend(Permission.objects.filter(content_type=ct, codename__startswith="view_"))
        for model in [Order, OrderStatusEvent]:
            ct = ContentType.objects.get_for_model(model)
            cashier_permissions.extend(Permission.objects.filter(
                content_type=ct,
                codename__in=[f"view_{model._meta.model_name}", f"change_{model._meta.model_name}"]
            ))
        cashier_group.permissions.set(cashier_permissions)
        self.stdout.write(self.style.SUCCESS("✓ 4. كاشير المعرض: التحقق وتسليم طلبات الاستلام من الفرع"))

        # 5. Courier
        courier_group, _ = Group.objects.get_or_create(name="مندوب التوصيل")
        courier_permissions = []
        for model in [Order, OrderStatusEvent]:
            ct = ContentType.objects.get_for_model(model)
            courier_permissions.extend(Permission.objects.filter(
                content_type=ct,
                codename__in=[f"view_{model._meta.model_name}", f"change_{model._meta.model_name}"]
            ))
        courier_group.permissions.set(courier_permissions)
        self.stdout.write(self.style.SUCCESS("✓ 5. مندوب التوصيل: مسارات الشحنات وتحديث التسليم"))

        # 6. Customer Support
        support_group, _ = Group.objects.get_or_create(name="دعم العملاء")
        support_permissions = []
        for model in [Customer, Order, OrderItem, OrderStatusEvent, Product, Category, FAQItem]:
            ct = ContentType.objects.get_for_model(model)
            support_permissions.extend(Permission.objects.filter(content_type=ct, codename__startswith="view_"))
        support_group.permissions.set(support_permissions)
        self.stdout.write(self.style.SUCCESS("✓ 6. دعم العملاء: استعلامات العملاء والطلبات"))

        # 7. Finance & Tax
        finance_group, _ = Group.objects.get_or_create(name="المحاسبة والمالية")
        finance_permissions = []
        for model in [Order, OrderItem, PaymentMethod, PaymentProof, TaxClass]:
            ct = ContentType.objects.get_for_model(model)
            finance_permissions.extend(Permission.objects.filter(
                content_type=ct,
                codename__in=[f"view_{model._meta.model_name}", f"change_{model._meta.model_name}"]
            ))
        finance_group.permissions.set(finance_permissions)
        self.stdout.write(self.style.SUCCESS("✓ 7. المحاسبة والمالية: الفواتير وإثباتات الدفع والضرائب"))
