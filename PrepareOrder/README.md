# UC3: Prepare an Order and Mark It Ready
- **Owner:** Phi (524K0008)
- **Subsystem:** Kitchen
- **Module:** `src/modules/kitchen/`
- **Router:** `src/modules/kitchen/router.py`
- **Layer classes:**
  - View: `src/modules/kitchen/views.py` (`OrderPreparationView`) + template trong `src/modules/kitchen/templates/`
  - Service: `src/modules/kitchen/service.py` (`OrderPreparationController`)
  - Entities (`models.py` of each owning module): `KitchenStaff`, `Hub`, `Order`, `OrderItem`, `MenuItem`, `HubMenuItem`, `StockIssue`
  - Data Access (`crud.py`, `infrastructure/database/connection.py`): `OrderRepository`, `HubRepository`, `HubMenuItemRepository`, `StockIssueRepository`, `UnitOfWork`
