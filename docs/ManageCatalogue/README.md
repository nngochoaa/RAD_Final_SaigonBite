# UC5: Manage Brands and Menu Items
- **Owner:** Trần Hoàng Khải (523V0003)
- **Subsystem:** Catalogue
- **Module:** `src/modules/catalogue/`
- **Router:** `src/modules/catalogue/router.py`
- **Layer classes:**
  - View: `src/modules/catalogue/views.py` (`CatalogueManagementView`) + template trong `src/modules/catalogue/templates/`
  - Service: `src/modules/catalogue/service.py` (`CatalogueManagementController`)
  - Entities (`models.py` of each owning module): `Admin`, `Brand`, `MenuItem`, `Hub`, `HubMenuItem`
  - Data Access (`crud.py`, `infrastructure/database/connection.py`): `BrandRepository`, `MenuItemRepository`, `HubMenuItemRepository`, `HubRepository`, `OrderItemRepository`, `UnitOfWork`
