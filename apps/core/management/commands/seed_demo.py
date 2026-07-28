"""Demo/test verisi olusturur (sartname 21/10).

Kullanim:
    python manage.py seed_demo            # veri olustur (varsa ekler)
    python manage.py seed_demo --if-empty # yalniz fabrika yoksa olustur
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Role, User
from factories.models import Factory
from warehouses.models import Warehouse, WarehouseType
from products.models import Product, ProductCategory, ProductType, Unit
from inventory.services import create_movement
from inventory.models import MovementType
from customers.models import Customer
from employees.models import Employee
from quotes.models import Quote, QuoteLine, QuoteStatus
from orders.models import Order, OrderLine, OrderStatus
from machines.models import Machine, MachineStatus, MachineType
from workorders.models import WorkOrder, WorkOrderMaterial, WorkOrderStatus
from materialrequests.models import MaterialRequest, MaterialRequestLine


class Command(BaseCommand):
    help = "Demo fabrika, depo, ürün, kullanıcı ve stok verisi oluşturur."

    def add_arguments(self, parser):
        parser.add_argument("--if-empty", action="store_true",
                            help="Yalnızca hiç fabrika yoksa çalışır.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["if_empty"] and Factory.objects.exists():
            self.stdout.write("Veri mevcut, demo oluşturma atlandı.")
            return

        # --- Yonetici ---
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "first_name": "Sistem", "last_name": "Yöneticisi",
                "email": "admin@ermaks.local", "role": Role.MANAGER,
                "is_staff": True, "is_superuser": True,
            },
        )
        if created:
            admin.set_password("admin123")
            admin.save()
            self.stdout.write(self.style.SUCCESS("Yönetici oluşturuldu: admin / admin123"))

        # --- Fabrikalar ---
        factories = []
        for i in range(1, 6):
            f, _ = Factory.objects.get_or_create(
                code=f"FAB{i}",
                defaults={
                    "name": f"Fabrika {i}",
                    "authorized_person": f"Yetkili {i}",
                    "phone": f"0312 000 00 0{i}",
                    "address": f"Organize Sanayi Bölgesi {i}. Cadde, Ankara",
                },
            )
            factories.append(f)

        # --- Depolar ---
        wh_specs = [
            ("Ana Depo", WarehouseType.MAIN),
            ("Hammadde Deposu", WarehouseType.RAW),
            ("Mamul Deposu", WarehouseType.FINISHED),
        ]
        warehouses = {}
        for f in factories:
            warehouses[f.code] = []
            for idx, (wname, wtype) in enumerate(wh_specs, start=1):
                w, _ = Warehouse.objects.get_or_create(
                    code=f"{f.code}-D{idx}",
                    defaults={
                        "name": f"{f.name} {wname}",
                        "factory": f, "warehouse_type": wtype,
                    },
                )
                warehouses[f.code].append(w)

        # --- Kategoriler ve urunler ---
        cat_metal, _ = ProductCategory.objects.get_or_create(name="Metal")
        cat_baglanti, _ = ProductCategory.objects.get_or_create(name="Bağlantı Elemanları")
        cat_mamul, _ = ProductCategory.objects.get_or_create(name="Tünel Ekipmanları")

        product_specs = [
            ("HAM-001", "Ø9/4 mm Umbrella Muffsuz L=6 Metre", cat_metal, Unit.PIECE, ProductType.RAW, 50),
            ("HAM-002", "R32 İBO Bulon Somunu", cat_baglanti, Unit.PIECE, ProductType.RAW, 500),
            ("HAM-003", "R32 İBO Bulon 4 Metre", cat_baglanti, Unit.PIECE, ProductType.RAW, 200),
            ("HAM-004", "S355 Çelik Sac 10mm", cat_metal, Unit.KG, ProductType.RAW, 1000),
            ("HAM-005", "Kaynak Teli 1.2mm", cat_metal, Unit.KG, ProductType.CONSUMABLE, 100),
            ("YAR-001", "Kesilmiş Profil 2m", cat_metal, Unit.PIECE, ProductType.SEMI, 30),
            ("MAM-001", "Tünel Bağlantı Elemanı", cat_mamul, Unit.PIECE, ProductType.FINISHED, 20),
            ("MAM-002", "Umbrella Montaj Takımı", cat_mamul, Unit.SET, ProductType.FINISHED, 10),
            ("HIR-001", "M12 Cıvata", cat_baglanti, Unit.BOX, ProductType.HARDWARE, 20),
            ("SAR-001", "Kesme Diski 230mm", cat_metal, Unit.PIECE, ProductType.CONSUMABLE, 40),
        ]
        products = []
        for code, name, cat, unit, ptype, minstock in product_specs:
            p, _ = Product.objects.get_or_create(
                code=code,
                defaults={
                    "name": name, "category": cat, "unit": unit,
                    "product_type": ptype, "min_stock": Decimal(minstock),
                },
            )
            products.append(p)

        # --- Diger kullanicilar ---
        f1 = factories[0]
        demo_users = [
            ("fabrika1", Role.FACTORY_MANAGER, "Fabrika", "Sorumlusu", [f1]),
            ("depo1", Role.WAREHOUSE_STAFF, "Depo", "Personeli", [f1]),
            ("uretim1", Role.PRODUCTION_STAFF, "Üretim", "Personeli", [f1]),
        ]
        for uname, role, fn, ln, facs in demo_users:
            u, created = User.objects.get_or_create(
                username=uname,
                defaults={"first_name": fn, "last_name": ln, "role": role},
            )
            if created:
                u.set_password("ermaks123")
                u.save()
                u.factories.set(facs)

        # --- Ornek stok girisleri ---
        if not f1.stock_movements.exists():
            main_wh = warehouses[f1.code][0]
            raw_wh = warehouses[f1.code][1]
            create_movement(movement_type=MovementType.IN, warehouse=raw_wh,
                            product=products[0], quantity=1000, user=admin,
                            description="Açılış stoğu")
            create_movement(movement_type=MovementType.IN, warehouse=raw_wh,
                            product=products[1], quantity=5000, user=admin,
                            description="Açılış stoğu")
            create_movement(movement_type=MovementType.IN, warehouse=raw_wh,
                            product=products[2], quantity=2000, user=admin,
                            description="Açılış stoğu")
            # Kritik stok ornegi (min altinda)
            create_movement(movement_type=MovementType.IN, warehouse=main_wh,
                            product=products[6], quantity=5, user=admin,
                            description="Az miktarlı giriş (kritik stok örneği)")

        # --- Musteriler ---
        cust1, _ = Customer.objects.get_or_create(
            code="MUS-001",
            defaults={
                "name": "Korhan Çörtenlioğlu İnşaat", "contact_person": "Korhan Çörtenlioğlu",
                "phone": "0312 354 77 58", "email": "korhan@ornek.com.tr",
                "tax_office": "Ostim", "tax_number": "3640289179",
                "address": "OSB 1. Cadde, Ankara",
            },
        )
        cust2, _ = Customer.objects.get_or_create(
            code="MUS-002",
            defaults={"name": "Anadolu Tünel A.Ş.", "contact_person": "Mehmet Demir",
                      "phone": "0216 000 00 00"},
        )

        # --- Calisanlar (teklif veren) ---
        emp_korhan, _ = Employee.objects.get_or_create(
            name="Korhan Çörtenlioğlu",
            defaults={"title": "Satış Sorumlusu", "phone": "0312 354 77 58",
                      "email": "korhan@ermaksmuhendislik.com.tr"},
        )
        emp_ali, _ = Employee.objects.get_or_create(
            name="Ali Yılmaz",
            defaults={"title": "Satış Temsilcisi", "phone": "0312 354 77 59",
                      "email": "ali@ermaksmuhendislik.com.tr"},
        )

        # --- Ornek teklif ---
        from datetime import timedelta
        from django.utils import timezone as tz
        today = tz.localdate()
        if not Quote.objects.exists():
            q = Quote.objects.create(
                customer=cust1, quote_date=today,
                valid_until=today + timedelta(days=60),
                delivery_time="30 gün", prepared_by=admin, salesperson=emp_korhan,
                status=QuoteStatus.SENT, tax_rate=20,
                notes="30 gün vadeli hazırlanmıştır.\nFiyatlarımıza nakliye dahildir.",
            )
            QuoteLine.objects.create(quote=q, product=products[0],
                                     description="Ø9/4 mm Umbrella Muffsuz L=6 Metre",
                                     quantity=1000, unit="Adet", unit_price=Decimal("1800"))
            QuoteLine.objects.create(quote=q, product=products[1],
                                     description="R32 İBO Bulon Somunu",
                                     quantity=5000, unit="Adet", unit_price=Decimal("30"))
            QuoteLine.objects.create(quote=q, product=products[2],
                                     description="R32 İBO Bulon 4 Metre",
                                     quantity=2000, unit="Adet", unit_price=Decimal("640"))

        # --- Ornek siparis ---
        if not Order.objects.exists():
            o = Order.objects.create(
                customer=cust2, order_date=today,
                deadline=today + timedelta(days=5),
                status=OrderStatus.IN_PRODUCTION, created_by=admin,
                description="Örnek üretim siparişi",
            )
            OrderLine.objects.create(order=o, product=products[6],
                                     description="Tünel Bağlantı Elemanı",
                                     quantity=100, unit="Adet", completed_quantity=40)
            OrderLine.objects.create(order=o, product=products[7],
                                     description="Umbrella Montaj Takımı",
                                     quantity=50, unit="Takım", completed_quantity=10)

        # --- Makineler ---
        machine_specs = [
            ("CNC Torna 1", "MAK-001", MachineType.CNC_TORNA, MachineStatus.RUNNING, "Haas", "ST-20"),
            ("CNC Freze 1", "MAK-002", MachineType.CNC_FREZE, MachineStatus.IDLE, "DMG", "DMU 50"),
            ("Lazer Kesim", "MAK-003", MachineType.LAZER, MachineStatus.MAINTENANCE, "Trumpf", "TruLaser 3030"),
            ("Büküm Presi", "MAK-004", MachineType.BUKUM, MachineStatus.FAULTY, "Baykal", "APHS"),
            ("Kaynak Robotu", "MAK-005", MachineType.KAYNAK, MachineStatus.RUNNING, "Fronius", "TPS 400i"),
        ]
        for name, code, mtype, mstatus, brand, model in machine_specs:
            Machine.objects.get_or_create(
                code=code,
                defaults={"name": name, "factory": f1, "machine_type": mtype,
                          "status": mstatus, "brand": brand, "model": model,
                          "capacity": "8 saat/gün"},
            )

        # --- İş emri (üretimde) ---
        if not WorkOrder.objects.exists():
            mamul_wh = warehouses[f1.code][2]  # Mamul Deposu
            ham_wh = warehouses[f1.code][1]    # Hammadde Deposu
            wo = WorkOrder.objects.create(
                product=products[6], planned_quantity=50, produced_quantity=15,
                factory=f1, machine=Machine.objects.filter(code="MAK-001").first(),
                target_warehouse=mamul_wh, status=WorkOrderStatus.IN_PRODUCTION,
                description="Demo iş emri", created_by=admin,
            )
            WorkOrderMaterial.objects.create(
                work_order=wo, product=products[3], quantity=100,
                unit="Kilogram", source_warehouse=ham_wh,
            )

            # --- Malzeme talebi (bekliyor) ---
            uretim = User.objects.filter(username="uretim1").first()
            mr = MaterialRequest.objects.create(
                factory=f1, warehouse=ham_wh, requester=uretim, work_order=wo,
                description="Üretim için malzeme talebi",
            )
            MaterialRequestLine.objects.create(request=mr, product=products[1], requested_quantity=200, unit="Adet")
            MaterialRequestLine.objects.create(request=mr, product=products[2], requested_quantity=100, unit="Adet")

        self.stdout.write(self.style.SUCCESS(
            "Demo veri hazır. Giriş: admin / admin123 (fabrika1, depo1, uretim1 / ermaks123)"
        ))
