# UC1: Place an Order
- **Owner:** Đinh Ngọc Hoa (524K0031)
- **Subsystem:** Ordering
- **Layer classes:**
  - View: `src/view/uc_pages.py` (`PlaceOrderView`)
  - Controller: `src/controller/uc_controllers.py` (`PlaceOrderController`)
  - Domain: `Customer`, `LocalCustomer`, `ForeignTourist`, `DeliveryAddress`, `Hub`, `MenuItem`, `HubMenuItem`, `Order`, `OrderItem`, `Voucher`, `Payment`
  - Data Access: `OrderRepository`, `HubRepository`, `HubMenuItemRepository`, `VoucherRepository`, `PaymentRepository`, `UnitOfWork`
