# App Store screenshots

Ready to upload in App Store Connect:

| Folder | Device class | Size (px) | Orientation |
| --- | --- | --- | --- |
| `iphone-6.9/` | 6.9" iPhone (also used for smaller iPhones) | 1320 × 2868 | Portrait |
| `ipad-13/` | 13" iPad (also used for smaller iPads) | 2752 × 2064 | Landscape |

Upload them in file-name order. The first three iPhone images are the ones shown in search results.

## How they were made

These pages were drawn in HTML from the app's SwiftUI code (theme colors, type sizes, spacing and layout), then rendered with Playwright.
They are not Simulator captures:

- The typeface is Nunito, standing in for SF Pro Rounded.
- The icons are Lucide icons, standing in for SF Symbols.

The sample figures are the app's own results for $85,000 a year in New York City under the bundled 2027 tax tables.

Apple asks that screenshots show the app in use (App Review Guideline 2.3.3). Before you submit, compare them with the app running on a device. If anything differs, retake that screen in the Simulator:

1. Run on an iPhone 16 Pro Max or iPad Pro 13-inch simulator.
2. Take the screenshot with ⌘S.

## Regenerating

```sh
cd design/app-store
mkdir -p vendor && cd vendor
npm pack lucide-static@0.460.0 @fontsource-variable/nunito@5.1.0
for f in *.tgz; do mkdir -p "${f%.tgz}" && tar -xzf "$f" -C "${f%.tgz}"; done
cd ..
python3 make_shots.py   # writes build/html/*.html
node render.js          # needs the playwright package; writes iphone-6.9/ and ipad-13/
```

Captions, sample data and screen order are set at the top and bottom of `make_shots.py`.
