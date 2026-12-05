# UC2: Confirm or Reject an Incoming Order
- **Owner:** Phi (524K0008)
- **Subsystem:** Ordering
- **Layer classes:**
  - View: `src/view/uc_pages.py` (`IncomingOrderView`)
  - Controller: `src/controller/uc_controllers.py` (`IncomingOrderController`)
  - Domain: `KitchenStaff`, `Hub`, `Customer`, `Order`, `OrderItem`, `Payment`, `HubMenuItem`, `MenuItem`
  - Data Access: `OrderRepository`, `HubRepository`, `HubMenuItemRepository`, `UnitOfWork`
