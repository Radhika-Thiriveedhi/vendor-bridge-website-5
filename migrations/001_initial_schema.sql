-- VendorBridge Initial Relational Schema Reference (SQLite / SQLAlchemy)
-- Runtime tables are initialized automatically via SQLAlchemy models in app/models/.

PRAGMA foreign_keys = ON;
-- Core tables:
-- users, businesses, business_members, vendors, business_vendors, vendor_contacts,
-- categories, products, vendor_products, quotation_requests, quotation_request_vendors,
-- quotation_items, quotations, quotation_lines, purchase_orders, purchase_order_items,
-- deliveries, delivery_items, vendor_ratings, notifications, activity_logs.
