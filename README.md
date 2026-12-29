# Rang OS website

Official static landing page for [Rang OS](https://github.com/gdassori/rangos), intended for https://rangos.org/.

## Local preview

```sh
python3 -m http.server 8000 --directory public
```

## Cloudflare Pages

Import this GitHub repository using Cloudflare Pages Git integration.

- Production branch: `master`
- Framework: None
- Build command: `exit 0`
- Build output directory: `public`

After the first successful deployment, attach `rangos.org` as a custom domain in the same Cloudflare account that manages the domain. The website does not need a runtime, package manager, environment variables, or secrets.

## Content provenance

- Logo: Rang OS documentation branding from `docs/GUI-181-readme` (blob `2d9c718729dfdfee134f16e033e13d6c4e144deb`).
- Screenshot assets: public CI run [52422695881](https://gdassori.github.io/rangos/runs/52422695881/), December 29, 2026 (launcher desktop dark, services, processes). The original screenshots are captured in a booted test VM, not mockups.
- Metrics: the same CI report (28.4 MiB ISO and 2.5 s OS-ready); these are measured test results, not hardware guarantees.
- Documentation: https://rang-os.readthedocs.io/en/latest/
- Source: https://github.com/gdassori/rangos

Do not link CI test images as official releases. Update the release status and measured figures when the project's public release and new representative results are available.
