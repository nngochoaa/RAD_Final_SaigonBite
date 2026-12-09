# UC1: Place an Order
- **Owner:** Đinh Ngọc Hoa (524K0031)
- **Subsystem:** Ordering
- **Module:** `src/modules/ordering/`
- **Router:** `src/modules/ordering/router.py`
- **Layer classes:**
  - View: `src/modules/ordering/views.py` (`PlaceOrderView`) + template trong `src/modules/ordering/templates/`
  - Service: `src/modules/ordering/service.py` (`PlaceOrderController`)
  - Entities (`models.py` of each owning module): `Customer`, `LocalCustomer`, `ForeignTourist`, `DeliveryAddress`, `Hub`, `MenuItem`, `HubMenuItem`, `Order`, `OrderItem`, `Voucher`, `Payment`
  - Data Access (`crud.py`, `infrastructure/database/connection.py`): `OrderRepository`, `HubRepository`, `HubMenuItemRepository`, `VoucherRepository`, `PaymentRepository`, `UnitOfWork`
