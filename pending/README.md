# Pending workflow

`publish-denmark-map.yml` is the monthly map publishing workflow. It is stored here because the token used to create this repository could not write to `.github/workflows/` (GitHub requires the `workflow` permission for that).

To activate it, move the file to `.github/workflows/publish-denmark-map.yml` and push. It needs no changes: it publishes to whichever repository it runs in (`github.repository`) and so writes the `maps-latest` release here.
