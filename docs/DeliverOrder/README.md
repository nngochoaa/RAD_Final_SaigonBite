# UC4: Deliver an Order
- **Owner:** Đinh Ngọc Hoa (524K0031)
- **Subsystem:** Delivery
- **Module:** `src/modules/delivery/`
- **Router:** `src/modules/delivery/router.py`
- **Layer classes:**
  - View: `src/modules/delivery/views.py` (`DeliverOrderView`) + template trong `src/modules/delivery/templates/`
  - Service: `src/modules/delivery/service.py` (`DeliverOrderController`)
  - Entities (`models.py` of each owning module): `Shipper`, `Hub`, `Order`, `Delivery`, `Payment`
  - Data Access (`crud.py`, `infrastructure/database/connection.py`): `OrderRepository`, `DeliveryRepository`, `PaymentRepository`, `UnitOfWork`
