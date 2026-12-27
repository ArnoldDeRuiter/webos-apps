# webOS apps

One Homebrew Channel repository with all of my apps for rooted LG webOS TVs.

In Homebrew Channel, open **Add repository** and enter:

```
https://raw.githubusercontent.com/ArnoldDeRuiter/webos-apps/master/repo.json
```

## How the list is kept up to date

`repo.json` is generated: do not edit it. `update.py` rebuilds it from the latest
release of every app in `apps.json`, and a GitHub job runs that script every hour.

**By hand:**

- **New, renamed or removed app:** change `apps.json` and push. The job does the rest.
- **Private app** (`"private": true`, now `npo-webos`): the job cannot see its
  releases. After each release, run `./update.py` on a computer where `gh` is
  signed in as the owner, then commit and push. The app is listed, but installing
  it fails until its repository is public. Once it is, remove `private` and
  `description` from its line.
- **No commits for 60 days:** GitHub switches the hourly job off. Turn it on again
  under **Actions**.

To run the job right away, for example after a release:

```sh
gh workflow run update.yml --repo ArnoldDeRuiter/webos-apps
```

`webos-home-customizer` is not listed because it has no release yet.

## License

MIT, for the script. Each app has its own license.
