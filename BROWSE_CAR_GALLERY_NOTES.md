# Drive-Ease car photo gallery updates

## What changed

- Customer and admin browse cards now show previous/next arrows when a car has more than one gallery image.
- The details dialog continues to provide its larger photo viewer and navigation arrows.
- Car cards use a more compact, wrapping price/action row so the booking action stays inside narrower cards.
- Admin Add/Edit Vehicle now accepts multiple photos in one selection and previews the first selected image.
- Photos are saved in the existing car storage folder when one exists; otherwise a stable `CAR-{id}` folder is created.
- The API returns the folder's photos as `image_gallery` and labels known angles.

## Photo naming

For predictable labels and ordering, name images with an angle at the end of the filename, for example:

- `Toyota Vios Front.jpg`
- `Toyota Vios Side.jpg`
- `Toyota Vios Rear.jpg`
- `Toyota Vios Trunk.jpg`
- `Toyota Vios Interior.jpg`
- `Toyota Vios Dashboard.jpg`

The admin uploader recognizes `front`, `front_left`, `front_right`, `left_side`, `right_side`, `side`, `rear`, `back`, `trunk`, `interior`, `dashboard`, `engine`, `main`, and `cover`.

If you upload an angle with the same category again, it replaces that category's file in the car's gallery folder.

## Local development

Start the API from the `backend` directory:

```powershell
uvicorn app.main:app --reload --port 8001
```

The frontend API client now defaults to port 8001. You can override it with `API_BASE_URL` if needed.

The API serves gallery images from `/storage/...`. Do not remove the `backend/storage` directory; it contains the existing vehicle photos.

## Notes

- The existing database schema is unchanged.
- Uploaded photos are limited to 5 MB each and JPG, JPEG, PNG, and WebP formats.
- Python syntax compilation passed for the edited backend and frontend modules. Full automated tests could not be run in this Linux environment because the project archive contains Windows-built Python extension binaries; run tests from the project's Windows virtual environment.
