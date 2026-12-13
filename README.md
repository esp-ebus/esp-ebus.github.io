# esp-ebus browser installer

The [installer](https://esp-ebus.github.io/) flashes ESP devices through Web
Serial in a compatible desktop browser such as Chrome or Edge. It offers
full-flash ESP32-C3 eBUS firmware from GitHub releases, or a locally selected
binary at a user-specified offset. Confirm the image and flash offset before
installing; a wrong image or offset may prevent the device from booting.

The site reads the board version from the ESP32-C3 eFuse; other chips do not
have an eBUS board version displayed. It does not write eFuses.

Release images are copied into the generated site because GitHub's release
download URLs do not support cross-origin browser downloads. The Pages workflow
rebuilds the site on pushes, every six hours, and on manual dispatch. The
rolling release appears after its firmware workflow finishes and the next site
rebuild completes. Only releases with matching full-flash images are shown.

For a local preview, run:

```sh
python3 scripts/build_flash_site.py --site /tmp/esp-ebus-installer
python3 -m http.server 8000 --directory /tmp/esp-ebus-installer
```

Open `http://localhost:8000/`. Generating the site downloads images from
GitHub; a GitHub token in `GH_TOKEN` can be used to increase API rate limits.
The Web Serial API requires HTTPS or localhost and a compatible browser.
