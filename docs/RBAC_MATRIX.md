# Role-Based Access Control Matrix

| Capability | Business Owner | Purchase Manager | Vendor | Platform Admin |
|---|---|---|---|---|
| Edit Business Profile & Members | Yes | No (`403`) | No (`403`) | View |
| Create RFQs & Compare Bids | Yes | Yes | No (`403`) | View |
| Submit Vendor Quotations | No (`403`) | No (`403`) | Invited Only | No |
| Approve / Reject Purchase Orders | Yes | No (`403`) | No | Yes |
| Dispatch Shipments | No | No | Assigned PO | No |
| Record Goods Receipts | Yes | Yes | No (`403`) | View |
| Moderate Users & Vendors | No (`403`) | No (`403`) | No (`403`) | Yes |
