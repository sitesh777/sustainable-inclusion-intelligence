# Local globe texture sources

The browser loads only local copies from this directory. The files were built from the examples shipped with `three-globe` 2.45.6:

- `earth-day.jpg` and `earth-day-2k.jpg`: `example/img/earth-blue-marble.jpg`, a NASA Blue Marble daytime Earth texture. NASA Earth Observatory imagery is generally public domain; the bundled source is redistributed by `three-globe` under its MIT package license.
- `earth-night.jpg` and `earth-night-2k.jpg`: `example/img/earth-night.jpg`, the night Earth / city-light texture bundled by `three-globe`, based on NASA Earth at Night imagery. NASA source imagery is public domain; the package example is covered by the package's MIT license.
- `clouds.png` and `clouds-2k.png`: `example/clouds/clouds.png`, converted from its indexed palette to RGBA while preserving the source alpha transparency. It is rendered through an alpha-aware white cloud shader so its RGB values cannot darken the oceans.

All day/night outputs are equirectangular and sized 4096×2048 or 2048×1024, saved as JPEG quality 88. The cloud texture remains RGBA PNG. Regenerate with `python scripts/prepare_globe_assets.py` from `frontend/` after installing the locked frontend dependencies. The preparation step does not fetch assets at application runtime.

Upstream package: <https://www.npmjs.com/package/three-globe> (MIT). NASA imagery: <https://earthobservatory.nasa.gov/features/BlueMarble> and <https://earthobservatory.nasa.gov/features/NightLights> (public-domain NASA Earth imagery). Retain this attribution and verify source-specific third-party credits if the source package changes.
