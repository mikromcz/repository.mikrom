# mikrom's Kodi repository

This repository contains the following Kodi addons:
- [TALK.cz Video Addon](https://github.com/mikromcz/plugin.video.talk.cz)
- [HeroHero.co Video Addon](https://github.com/mikromcz/plugin.video.herohero.co)

## Installation Instructions

1. Download the repository: [repository.mikrom-1.0.0.zip](https://raw.githubusercontent.com/mikromcz/repository.mikrom/main/repo/repository.mikrom/repository.mikrom-1.0.0.zip)
2. In Kodi, go to Settings > Add-ons > Install from zip file
3. Navigate to the downloaded zip file and install it
4. Go to Install from repository > mikrom's repository
5. Choose the addon you want to install

## Development

The repository updates itself. Publishing a release `vX.Y.Z` in an addon's GitHub repository builds the zip, attaches it to the release and starts the [Update addons](.github/workflows/update.yml) workflow here, which downloads the latest releases, runs `_repo_generator.py` and pushes the result. Pre-releases are skipped.

The workflow can also be started manually: Actions > Update addons > Run workflow.

To add a new addon:
1. Add its repository name to `ADDONS` in [update.yml](.github/workflows/update.yml)
2. Copy `.github/workflows/release.yml` and the `export-ignore` lines of `.gitattributes` from an existing addon
3. Add the `KODI_REPO_TOKEN` secret to its repository: a fine-grained token limited to `repository.mikrom` with the Actions: Read and write permission
