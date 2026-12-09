# UC6: Produce Management Reports
- **Owner:** Trần Hoàng Khải (523V0003)
- **Subsystem:** Reporting
- **Module:** `src/modules/reporting/`
- **Router:** `src/modules/reporting/router.py`
- **Layer classes:**
  - View: `src/modules/reporting/views.py` (`ManagementReportView`) + template trong `src/modules/reporting/templates/`
  - Service: `src/modules/reporting/service.py` (`ManagementReportController`)
  - Entities (`models.py` of each owning module): `Hub`, `Order`, `OrderItem`, `MenuItem`, `Payment`, `Delivery`, `ItemRefund` (read-only queries)
  - Data Access (`crud.py`, `infrastructure/database/connection.py`): `OrderRepository`, `HubRepository`, `DeliveryRepository`
