# DriveEase

    pip install flet
    python main.py

## Package layout

    main.py                         entry point
    driveease/
    ├─ app.py                       DriveEaseApp (window setup)
    ├─ core/                        constants, Theme, Compat, formatting helpers
    ├─ models/                      Car, Review, Booking, RentalPeriod
    ├─ services/                    CarRepository, PriceCalculator, BookingService
    ├─ state/                       CarFilter, CompareList, RecentlyViewed, Paginator
    ├─ pages/                       BrowseCarsPage
    └─ ui/
       ├─ component.py              Component (abstract base)
       ├─ components/               buttons, chips, cards, sidebar, bars, grid...
       └─ dialogs/                  Dialog, CarDetailsDialog, CompareDialog, BookingsDialog

Dependency direction: core <- models <- services <- state <- ui <- pages <- app
