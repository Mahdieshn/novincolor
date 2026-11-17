# Homepage hero banners

The hero uses finished WebP artwork with the Persian headings, descriptions, captions and button designs inside the image. The three initial banners were rasterized from the existing desktop design at a 1248 px content width, at double resolution. The original photos remain unchanged alongside the new `*-banner.webp` assets in `backend/pages/initial_homepage_images/`.

`HomeHero.vue` renders the whole image at `width: 100%; height: auto`, preserving its composition on desktop and showing it without cropping on mobile. Up to 800 px, the interactive slide controls sit below the image. The primary link covers the image; the secondary button has a separate transparent link whose percentage coordinates are in `frontend/app/assets/data/hero-banners.json`. Both remain keyboard accessible. Alternative text contains the title and description, and the page retains a visually hidden H1.

Run `python manage.py migrate` when deploying the frontend change. Migration `pages.0006` copies the bundled banners into media storage and replaces only the three original seed hero image paths. Uploaded replacements are preserved. The API schema is unchanged.

In Django admin, upload a complete banner including its text; the recommended dimensions are 2496 × 1276 px. Changing text fields updates accessibility metadata, not the text pixels. When changing a button label, replace the artwork too. Links remain editable independently. A custom image without a manifest entry links to its primary destination and shows the secondary link beside the slide controls. For custom artwork with a secondary button inside the image, add its filename, dimensions and percentage hotspot coordinates to the manifest.

## Mid-page collection banners

`HomeCollections.vue` uses the same finished-artwork approach. The initial polish and microfiber banners are 1228 × 700 px, rasterized from the existing desktop cards at double resolution. Both are displayed at full width with automatic height, with no text overlay, gradient overlay or image cropping. Desktop retains two columns; mobile stacks the banners. Each banner is a normal crawlable link. Its image alt text includes the title, destination label and image description, and the section has an accessible heading.

Migration `pages.0007` installs the two collection banners, replacing only the original seed paths and preserving uploaded replacements. Admin help explains that visible copy is edited by uploading a finished banner; the title, link label and image description should stay in sync for accessibility. The API schema is unchanged. Important product and category information should remain available as visible HTML on the relevant pages; alt text helps describe an image but does not guarantee equivalent search ranking to HTML content.
