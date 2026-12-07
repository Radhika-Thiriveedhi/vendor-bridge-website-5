"""Seed realistic multi-business, multi-vendor procurement demo data into VendorBridge."""

from datetime import date, timedelta
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from extensions import db
from app.models import (
    Business,
    BusinessMember,
    BusinessVendor,
    Category,
    Product,
    User,
    Vendor,
    VendorContact,
    VendorProduct,
)
from app.services.comparison_service import select_winning_quotation
from app.services.delivery_service import create_dispatch_for_order, record_goods_receipt
from app.services.performance_service import submit_vendor_rating
from app.services.purchase_order_service import create_po_from_quotation, transition_purchase_order_status
from app.services.quotation_service import create_quotation_request, submit_vendor_quotation


def seed_demo_data() -> None:
    """Populate database with multi-tenant businesses, vendors, RFQs, quotes, POs, and deliveries."""
    demo_pass = os.environ.get("VENDORBRIDGE_DEMO_PASS", "DemoPass@2026")
    app = create_app("development")

    with app.app_context():
        db.create_all()
        if User.query.filter_by(email="admin@vendorbridge.local").first():
            print("Demo data already seeded. Skipping duplicate creation.")
            return

        # 1. Users
        admin = User(name="Radhika Admin", email="admin@vendorbridge.local", role="admin", job_title="Platform Administrator")
        admin.set_password(demo_pass)

        owner_a = User(name="Ananya Sharma", email="owner@meridian.local", role="business_owner", job_title="Managing Director", phone="+91 98400 10001")
        owner_a.set_password(demo_pass)

        manager_a = User(name="Vikram Rao", email="manager@meridian.local", role="purchase_manager", job_title="Senior Purchase Manager", phone="+91 98400 10002")
        manager_a.set_password(demo_pass)

        owner_b = User(name="Meera Nair", email="owner@solstice.local", role="business_owner", job_title="Procurement Head", phone="+91 98400 20001")
        owner_b.set_password(demo_pass)

        v1_user = User(name="Karthik Reddy", email="vendor1@deccansteel.local", role="vendor", job_title="Sales Director", phone="+91 98400 30001")
        v1_user.set_password(demo_pass)

        v2_user = User(name="Priya Deshmukh", email="vendor2@kaveripack.local", role="vendor", job_title="Key Account Lead", phone="+91 98400 30002")
        v2_user.set_password(demo_pass)

        v3_user = User(name="Arjun Verma", email="vendor3@vanguardtools.local", role="vendor", job_title="Commercial Manager", phone="+91 98400 30003")
        v3_user.set_password(demo_pass)

        v4_user = User(name="Suresh Menon", email="pending_vendor@suryalogistics.local", role="vendor", job_title="Director")
        v4_user.set_password(demo_pass)

        db.session.add_all([admin, owner_a, manager_a, owner_b, v1_user, v2_user, v3_user, v4_user])
        db.session.flush()

        # 2. Businesses
        biz_a = Business(
            business_name="Meridian Precision Manufacturing",
            legal_name="Meridian Precision Mfg. Pvt. Ltd.",
            registration_number="CIN-U29100TG2021PTC01",
            tax_id="36AABCM4821K1Z9",
            industry="Industrial Manufacturing",
            email="procurement@meridian.local",
            phone="+91 40 2311 4500",
            address="Plot 42, Jeedimetla Industrial Estate, Phase II",
            city="Hyderabad",
            country="India",
            currency="USD",
            owner_id=owner_a.id,
        )
        biz_b = Business(
            business_name="Solstice Hospitality Supplies",
            legal_name="Solstice Hospitality LLP",
            registration_number="LLPIN-AAH-9921",
            tax_id="29AABCS7712M1Z2",
            industry="Hospitality & Facilities",
            email="buying@solstice.local",
            phone="+91 80 4412 8800",
            address="18 Residency Road, Shanthala Nagar",
            city="Bengaluru",
            country="India",
            currency="USD",
            owner_id=owner_b.id,
        )
        db.session.add_all([biz_a, biz_b])
        db.session.flush()

        db.session.add_all([
            BusinessMember(business_id=biz_a.id, user_id=owner_a.id, role="business_owner", department="Executive", invited_by=owner_a.id),
            BusinessMember(business_id=biz_a.id, user_id=manager_a.id, role="purchase_manager", department="Procurement", invited_by=owner_a.id),
            BusinessMember(business_id=biz_b.id, user_id=owner_b.id, role="business_owner", department="Operations", invited_by=owner_b.id),
        ])

        # 3. Vendors (Deccan & Kaveri supply multiple businesses)
        v1 = Vendor(
            user_id=v1_user.id,
            business_name="Deccan Steel & Fasteners",
            registration_number="U27100TG2018PTC112",
            tax_id="36AABCD1122E1Z4",
            email="vendor1@deccansteel.local",
            phone="+91 40 2788 1200",
            address="Balanagar Industrial Park, Unit 7",
            city="Hyderabad",
            country="India",
            category_focus="Metals, Fasteners & Hardware",
            payment_terms="Net 30",
            lead_time_days=5,
            description="ISO-9001 certified supplier of stainless fasteners, brackets, and sheet assemblies.",
            status="active",
            is_verified=True,
        )
        v2 = Vendor(
            user_id=v2_user.id,
            business_name="Kaveri Paper & Packaging",
            registration_number="U21000KA2019PTC445",
            tax_id="29AABCK3344H1Z1",
            email="vendor2@kaveripack.local",
            phone="+91 80 2234 5678",
            address="Peenya Industrial Area, Stage III",
            city="Bengaluru",
            country="India",
            category_focus="Corrugated Packaging & Safety Labels",
            payment_terms="Net 30",
            lead_time_days=4,
            description="High-volume corrugated cartons, stretch wrap, and export-grade packaging.",
            status="active",
            is_verified=True,
        )
        v3 = Vendor(
            user_id=v3_user.id,
            business_name="Vanguard Industrial Tools",
            registration_number="U29200MH2017PTC890",
            tax_id="27AABCV9087P1Z7",
            email="vendor3@vanguardtools.local",
            phone="+91 22 4901 3300",
            address="MIDC Andheri East, Sector 4",
            city="Mumbai",
            country="India",
            category_focus="Workshop Tooling & Safety Gear",
            payment_terms="Net 45",
            lead_time_days=6,
            description="Precision hand tools, PPE kits, and warehouse safety equipment.",
            status="active",
            is_verified=True,
        )
        v4 = Vendor(
            user_id=v4_user.id,
            business_name="Surya Logistics & Hardware",
            email="pending_vendor@suryalogistics.local",
            city="Chennai",
            country="India",
            category_focus="Pallet Racking & Fleet Consumables",
            status="pending",
            is_verified=False,
        )
        db.session.add_all([v1, v2, v3, v4])
        db.session.flush()

        db.session.add_all([
            VendorContact(vendor_id=v1.id, name="Karthik Reddy", designation="Sales Director", email=v1.email, phone=v1.phone, is_primary=True),
            VendorContact(vendor_id=v2.id, name="Priya Deshmukh", designation="Key Account Lead", email=v2.email, phone=v2.phone, is_primary=True),
            VendorContact(vendor_id=v3.id, name="Arjun Verma", designation="Commercial Manager", email=v3.email, phone=v3.phone, is_primary=True),
            BusinessVendor(business_id=biz_a.id, vendor_id=v1.id, is_preferred=True, notes="Primary fastener supplier"),
            BusinessVendor(business_id=biz_a.id, vendor_id=v2.id, is_preferred=True, notes="Reliable carton lead times"),
            BusinessVendor(business_id=biz_a.id, vendor_id=v3.id, is_preferred=False),
            BusinessVendor(business_id=biz_b.id, vendor_id=v1.id, is_preferred=False, notes="Kitchen hardware supply"),
            BusinessVendor(business_id=biz_b.id, vendor_id=v2.id, is_preferred=True, notes="Takeaway & bulk cartons"),
        ])

        # 4. Categories & Products
        cat_pack = Category(business_id=biz_a.id, name="Packaging & Cartons", slug="packaging-cartons")
        cat_metal = Category(business_id=biz_a.id, name="Fasteners & Hardware", slug="fasteners-hardware")
        cat_safety = Category(business_id=biz_a.id, name="Safety & PPE", slug="safety-ppe")
        cat_hosp = Category(business_id=biz_b.id, name="Facility Consumables", slug="facility-consumables")
        db.session.add_all([cat_pack, cat_metal, cat_safety, cat_hosp])
        db.session.flush()

        p_box = Product(business_id=biz_a.id, vendor_id=v2.id, category_id=cat_pack.id, sku="PKG-4001", name="5-Ply Export Corrugated Carton", unit_of_measure="pcs", reference_price=2.40, min_order_qty=100, description="Heavy-duty 18x14x12 export box")
        p_bolt = Product(business_id=biz_a.id, vendor_id=v1.id, category_id=cat_metal.id, sku="FST-2010", name="SS304 Hex Bolt M10x40 Pack (100)", unit_of_measure="pack", reference_price=14.50, min_order_qty=10, description="Marine grade stainless steel fasteners")
        p_gloves = Product(business_id=biz_a.id, vendor_id=v3.id, category_id=cat_safety.id, sku="PPE-1105", name="Cut-Resistant Assembly Gloves", unit_of_measure="pack", reference_price=18.00, min_order_qty=5, description="EN388 Level 5 nitrile-coated gloves (12 pairs/pack)")
        p_solstice = Product(business_id=biz_b.id, vendor_id=v2.id, category_id=cat_hosp.id, sku="SOL-9001", name="Kraft Linen Storage Cartons", unit_of_measure="pcs", reference_price=3.10, min_order_qty=50)
        db.session.add_all([p_box, p_bolt, p_gloves, p_solstice])
        db.session.flush()

        db.session.add_all([
            VendorProduct(vendor_id=v2.id, product_id=p_box.id, vendor_sku="KVR-BX5", unit_price=2.25, lead_time_days=4),
            VendorProduct(vendor_id=v1.id, product_id=p_bolt.id, vendor_sku="DEC-M10", unit_price=13.80, lead_time_days=5),
            VendorProduct(vendor_id=v3.id, product_id=p_gloves.id, vendor_sku="VGD-GLV5", unit_price=17.25, lead_time_days=6),
        ])
        db.session.commit()

        # 5. Open RFQ with 3 competing vendor quotes ready for side-by-side comparison
        rfq_open = create_quotation_request(
            business_id=biz_a.id,
            created_by_id=manager_a.id,
            header_data={
                "title": "Q1 Plant Packaging & Fastener Replenishment",
                "deadline": date.today() + timedelta(days=10),
                "required_by_date": date.today() + timedelta(days=20),
                "payment_terms": "Net 30",
                "delivery_address": biz_a.address,
                "description": "Quarterly restock for Assembly Line B.",
            },
            items_data=[
                {"product_id": p_box.id, "item_name": p_box.name, "quantity": 500, "unit_of_measure": "pcs", "target_unit_price": 2.40},
                {"product_id": p_bolt.id, "item_name": p_bolt.name, "quantity": 40, "unit_of_measure": "pack", "target_unit_price": 14.50},
            ],
            vendor_ids=[v1.id, v2.id, v3.id],
            currency="USD",
        )
        item_box, item_bolt = rfq_open.items[0], rfq_open.items[1]
        submit_vendor_quotation(
            rfq=rfq_open,
            vendor=v1,
            line_prices={
                item_box.id: {"unit_price": 2.45, "remarks": "Standard carton"},
                item_bolt.id: {"unit_price": 13.40, "remarks": "In stock, immediate dispatch"},
            },
            tax_rate=5.0,
            shipping_cost=45.0,
            delivery_days=5,
            valid_until=date.today() + timedelta(days=25),
            notes="Direct plant delivery included within Hyderabad.",
        )
        submit_vendor_quotation(
            rfq=rfq_open,
            vendor=v2,
            line_prices={
                item_box.id: {"unit_price": 2.15, "remarks": "Volume discount applied"},
                item_bolt.id: {"unit_price": 14.10, "remarks": "Partner supply"},
            },
            tax_rate=5.0,
            discount_amount=30.0,
            shipping_cost=35.0,
            delivery_days=4,
            valid_until=date.today() + timedelta(days=30),
            notes="Lowest carton rate with 4-day guaranteed dispatch.",
        )
        submit_vendor_quotation(
            rfq=rfq_open,
            vendor=v3,
            line_prices={
                item_box.id: {"unit_price": 2.60, "remarks": "Heavy-duty spec"},
                item_bolt.id: {"unit_price": 14.80, "remarks": "Includes inspection cert"},
            },
            tax_rate=5.0,
            shipping_cost=60.0,
            delivery_days=7,
            valid_until=date.today() + timedelta(days=20),
            notes="Includes batch test certificates.",
        )

        # 6. Awarded RFQ -> PO -> Dispatch -> Goods Receipt -> Vendor Rating
        rfq_done = create_quotation_request(
            business_id=biz_a.id,
            created_by_id=manager_a.id,
            header_data={
                "title": "Assembly PPE & Safety Glove Order",
                "deadline": date.today() + timedelta(days=5),
                "required_by_date": date.today() + timedelta(days=12),
                "payment_terms": "Net 30",
                "delivery_address": biz_a.address,
            },
            items_data=[
                {"product_id": p_gloves.id, "item_name": p_gloves.name, "quantity": 25, "unit_of_measure": "pack", "target_unit_price": 18.00},
            ],
            vendor_ids=[v1.id, v3.id],
            currency="USD",
        )
        glove_item = rfq_done.items[0]
        q_v1 = submit_vendor_quotation(
            rfq=rfq_done,
            vendor=v1,
            line_prices={glove_item.id: {"unit_price": 18.20}},
            tax_rate=5.0,
            delivery_days=7,
            valid_until=date.today() + timedelta(days=20),
        )
        q_v3 = submit_vendor_quotation(
            rfq=rfq_done,
            vendor=v3,
            line_prices={glove_item.id: {"unit_price": 16.80, "remarks": "EN388 certified batch"}},
            tax_rate=5.0,
            delivery_days=4,
            valid_until=date.today() + timedelta(days=20),
        )
        select_winning_quotation(rfq_done, q_v3, owner_a.id, decision_notes="Lowest eligible price and fastest 4-day delivery.")
        po = create_po_from_quotation(q_v3, owner_a)
        transition_purchase_order_status(po, "sent", owner_a)
        dlv = create_dispatch_for_order(
            po,
            v3_user,
            {"carrier_name": "BlueDart Freight", "tracking_number": "BD-883412", "status": "delivered"},
        )
        record_goods_receipt(
            dlv,
            manager_a,
            item_receipts={dlv.items[0].id: {"received_quantity": 25, "damaged_quantity": 0, "missing_quantity": 0, "remarks": "Verified at Gate 2"}},
            delivery_date=date.today(),
            receiving_notes="All 25 packs arrived intact.",
            close_order=True,
        )
        submit_vendor_rating(
            business_id=biz_a.id,
            vendor=v3,
            rated_by_user=manager_a,
            quality_rating=5,
            delivery_rating=5,
            communication_rating=4,
            feedback="Prompt dispatch and clean EN388 batch documentation.",
            order_id=po.id,
        )
        submit_vendor_rating(
            business_id=biz_a.id,
            vendor=v2,
            rated_by_user=owner_a,
            quality_rating=5,
            delivery_rating=5,
            communication_rating=5,
            feedback="Consistently crisp packaging quality and accurate counts.",
        )

        # Business 2 isolated RFQ (verifies Business A cannot see Business B)
        rfq_b = create_quotation_request(
            business_id=biz_b.id,
            created_by_id=owner_b.id,
            header_data={
                "title": "Solstice Guest Linen Cartons",
                "deadline": date.today() + timedelta(days=12),
                "payment_terms": "Net 15",
                "delivery_address": biz_b.address,
            },
            items_data=[
                {"product_id": p_solstice.id, "item_name": p_solstice.name, "quantity": 200, "unit_of_measure": "pcs", "target_unit_price": 3.10},
            ],
            vendor_ids=[v2.id],
            currency="USD",
        )
        submit_vendor_quotation(
            rfq=rfq_b,
            vendor=v2,
            line_prices={rfq_b.items[0].id: {"unit_price": 2.95}},
            delivery_days=3,
            valid_until=date.today() + timedelta(days=20),
        )

        print("VendorBridge demo dataset seeded successfully.")


if __name__ == "__main__":
    seed_demo_data()
