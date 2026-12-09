# UC2: Confirm or Reject an Incoming Order
- **Owner:** Phi (524K0008)
- **Subsystem:** Ordering
- **Module:** `src/modules/ordering/`
- **Router:** `src/modules/ordering/router.py`
- **Layer classes:**
  - View: `src/modules/ordering/views.py` (`IncomingOrderView`) + template trong `src/modules/ordering/templates/`
  - Service: `src/modules/ordering/service.py` (`IncomingOrderController`)
  - Entities (`models.py` of each owning module): `KitchenStaff`, `Hub`, `Customer`, `Order`, `OrderItem`, `Payment`, `HubMenuItem`, `MenuItem`
  - Data Access (`crud.py`, `infrastructure/database/connection.py`): `OrderRepository`, `HubRepository`, `HubMenuItemRepository`, `UnitOfWork`
