# Rang OS website

Official static landing page for [Rang OS](https://github.com/gdassori/rangos), intended for https://rangos.org/.

## Local preview

```sh
python3 -m http.server 8000 --directory public
```

## Cloudflare Pages (GitHub Actions)

The website is deployed through `.github/workflows/pages.yml`, using Direct Upload
to a Pages project called `rangos-website` (production branch: `master`).

1. Create a Cloudflare custom API token with **Account > Cloudflare Pages > Edit**,
   restricted to the account that owns the domain.
2. Add GitHub Actions repository secrets named `CLOUDFLARE_API_TOKEN` and
   `CLOUDFLARE_ACCOUNT_ID`. Never put credentials in Git, issues, or logs.
3. In GitHub Actions, manually run **Website CI and deploy** on `master`, enabling
   `initialize_project` for the first deployment to create the Direct Upload project
   if it does not exist. Subsequent pushes to `master` deploy automatically.
4. In Cloudflare Pages, attach `rangos.org` as a custom domain in the same account.
   Check that DNS and HTTPS become active.

Pull requests run static validation and desktop/mobile Chromium tests without
Cloudflare credentials. Production deploys run only after validation on
`master`. No DNS-edit or global API key is needed for the deployment workflow.

## Content provenance

- Logo: Rang OS documentation branding from `docs/GUI-181-readme` (blob `2d9c718729dfdfee134f16e033e13d6c4e144deb`).
- Screenshot assets: public CI run [52422695881](https://gdassori.github.io/rangos/runs/52422695881/), December 29, 2026 (launcher desktop dark, services, processes). The original screenshots are captured in a booted test VM, not mockups.
- Metrics: the same CI report (28.4 MiB ISO and 2.5 s OS-ready); these are measured test results, not hardware guarantees.
- Documentation: https://rang-os.readthedocs.io/en/latest/
- Source: https://github.com/gdassori/rangos

Do not link CI test images as official releases. Update the release status and measured figures when the project's public release and new representative results are available.
