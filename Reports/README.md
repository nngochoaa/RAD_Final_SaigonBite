# UC6: Produce Management Reports
- **Owner:** Trần Hoàng Khải (523V0003)
- **Subsystem:** Reporting
- **Layer classes:**
  - View: `src/view/uc_pages.py` (`ManagementReportView`)
  - Controller: `src/controller/uc_controllers.py` (`ManagementReportController`)
  - Domain: `Hub`, `Order`, `OrderItem`, `MenuItem`, `Payment`, `Delivery`, `ItemRefund` (read-only queries)
  - Data Access: `OrderRepository`, `HubRepository`, `DeliveryRepository`
