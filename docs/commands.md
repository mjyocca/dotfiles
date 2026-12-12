# Command Reference

Run commands from the checkout. Bare `make` shows help without provisioning.
Supported profiles are `macos` (Apple Silicon) and `omarchy`; other Linux distros
need their own configuration and platform entrypoints.

## Setup notes

Git and Make must be available before cloning and running `make bootstrap`.

- **macOS:** if missing, run `xcode-select --install` and complete Command Line
  Tools installation. These supply Git and Make. Bootstrap also checks for the
  tools; if it opens the installer, finish installation and rerun bootstrap.
- **Omarchy:** if needed, run `sudo pacman -S --needed git make`.

Bootstrap installs or reuses mise and ensures platform prerequisites, including
Homebrew on macOS. Existing mise providers and machine-local configuration are
preserved. Review deployment conflicts before applying; conflicting local files
are not force-overwritten. Bootstrap can be rerun after resolving a failure.

## Workflows

| Command | Stages |
|---|---|
| `make` / `make help` | Show available commands |
| `make bootstrap` | prerequisites → packages → repos → link → tools → plugins → config → hooks |
| `make sync` | packages → repos → link → tools → plugins |

Stages run sequentially, including under `make -j`, and stop on failure. Update
this checkout explicitly with Git before syncing when you want newer declarations.
Neither workflow pulls this checkout, requests package upgrades/removals, or
activates macOS LaunchAgents. Their tools stage can install discovered language
versions through mise; existing asdf runtime installations are not transferred.
Sync also skips prerequisites, platform preferences, and repository hook installation.

## Individual stages

| Command | Responsibility |
|---|---|
| `make prerequisites` | Install/reuse mise and ensure platform prerequisites |
| `make packages` | Install system packages, including interactive AUR review on Omarchy |
| `make repos` | Provision optional configured workspace checkouts; does not request updates to latest remote commits |
| `make link` | Deploy selected dotfiles, global mise tool fragments, and discovery policy |
| `make tools` | Install effective mise tool requests; requires deployed global configuration |
| `make plugins` | Install TPM, gh-dash, and the pinned Zellij plugin |
| `make config` | Apply additional platform preferences where implemented |
| `make hooks` | Install the repository's Gitleaks pre-commit hook when Gitleaks is available |

`make config` currently applies macOS defaults only. Individual tmux plugin
installation and updates remain explicit; installing TPM does not install them.

### Scoped previews

Before deployment, inspect effective configuration, selected platform groups, and
target collisions. With your intended environment selected, use `mise config ls`
and `mise dotfiles status`; before initial deployment, select it explicitly, for
example `mise -E macos config ls`. See [platform selection](#platform-selection-and-direct-mise-use)
if `PROFILE`, `MISE_ENV`, or a workspace default disagree.

`DOTFILES_ARGS` passes arguments to `mise dotfiles apply`; `TOOLS_ARGS` passes
arguments to `mise install`. Preview Bash startup and discovery policy together:

```bash
make link DOTFILES_ARGS='--dry-run ~/.config/mise/miserc.toml ~/.bashrc ~/.bash_profile'
```

After reviewing the preview and resolving conflicts, apply that scope:

```bash
make link DOTFILES_ARGS='~/.config/mise/miserc.toml ~/.bashrc ~/.bash_profile'
```

For Zsh, select `~/.zshenv` and `~/.zshrc` instead of the Bash files. Include the
discovery policy in either case. These commands deploy only shell startup and
discovery policy, not the complete setup. Native dependencies order selected entries
without expanding a scoped apply; template previews do not validate rendered content.
For complete deployment, use the procedure below.

### Updating existing deployments

From the repository root, preview all selected dotfiles. The subsequent apply
deploys configuration to your home directory; review the selected groups, changes,
and target collisions first. Templates are rendered copies that can replace local
edits; editing through an existing symlink changes its tracked source. Preserve
local settings in supported overrides rather than rendered files.

```bash
make link DOTFILES_ARGS=--dry-run
```

After reviewing the preview and resolving conflicts, apply the selected dotfiles:

```bash
make link
```

This also deploys the global mise tool configuration, discovery policy, Neovim
templates, scaffolder, and prompt configuration. Linked files reflect checkout
edits immediately; newly added files require deployment. Open a fresh shell
afterward—re-sourcing may leave old hooks or environment state.

Review `.tool-versions` requests for mise backend compatibility before installing.
The checkout and deployed discovery policies enable these files; preserved
machine-local overrides can still affect discovery. Prefer native mise backends;
an asdf plugin used through mise neither needs the asdf manager nor shares its
install directory.

After deploying the global tool configuration and discovery policy, preview tool
installation:

```bash
make tools TOOLS_ARGS=--dry-run
```

Run `make tools` when ready to install the effective requests, including intentional
machine-local additions. Existing asdf runtime installations are not transferred.
Removing declarations does not authorize pruning deployed files or uninstalling
tools; treat removal as a separately scoped operation.

### Spaceman configuration copies

The macOS profile deploys
`packages/spaceman/Library/Application Support/Spaceman/config.toml` as a regular
file at `~/Library/Application Support/Spaceman/config.toml`. The dotfile group manages
only configuration, not login startup, logs, or recovery state. App installation is
[a separate operation](#spaceman-installation).
Keep parked-window recovery files intact; never copy the entire Application Support
directory into Git.

Spaceman replaces its config atomically when saving Settings or workspace display
routes, which would replace a file symlink. GUI changes therefore stay in the live
copy until you bring them back into the checkout. Before applying repository
changes, review any live changes so deployment does not discard them.

From the repository root, set these paths and compare the two files. `diff` exits
with status 1 when they differ:

```bash
spaceman="/Applications/Spaceman.app/Contents/MacOS/spaceman"
source_config="packages/spaceman/Library/Application Support/Spaceman/config.toml"
live_config="$HOME/Library/Application Support/Spaceman/config.toml"
diff -u "$source_config" "$live_config"
```

To keep GUI changes, validate the live file, then copy only that file back for
review. Skip the copy if validation fails. Review rules and display identifiers
before sharing them:

```bash
"$spaceman" config-check "$live_config" && cp -i "$live_config" "$source_config"
git diff -- "$source_config"
```

To deploy repository changes instead, validate and preview this target alone.
Inspect effective configuration and platform selection as described under
[Scoped previews](#scoped-previews), and ensure new package files are in Git's
index for the group's Git-filtered manifest:

```bash
"$spaceman" config-check "$source_config"
mise -E macos dotfiles apply --dry-run "$live_config"
```

After validation succeeds and you have reviewed the preview and preserved any
live edits, deploy just that file:

```bash
mise -E macos dotfiles apply "$live_config"
```

Spaceman reloads supported edits automatically. In v0.3.11, shortcuts can be
customized through Settings or `[shortcuts]` and `[shortcuts.bindings]` in TOML.
This source leaves built-in bindings unchanged, but enables experimental Labs:
some add shortcuts or replace interactions such as native ⌘Tab and workspace
swipes. Review live Lab preferences before deploying an older source, because
omitted Lab switches revert to disabled defaults. See the upstream
[configuration schema](https://github.com/anomalyco/spaceman/blob/v0.3.11/docs/configuration.md)
and [controls](https://github.com/anomalyco/spaceman/blob/v0.3.11/docs/controls.md).
Last synced: 2026-12-12.

## Upgrades

| Command | Scope |
|---|---|
| `make upgrade` | Upgrade effective mise tools and runtimes within configured version ranges; keep old versions |
| `make upgrade-system` | macOS: upgrade installed system packages declared in the effective mise configuration, including Brew formulae and casks. Omarchy: run the official full-system updater |

These are separate from bootstrap and sync. Exact runtime pins stay pinned;
neither target bumps version requests, deploys dotfiles, or pulls this checkout.
Effective configuration includes machine-local overrides, not just tracked defaults.
The macOS system target skips missing packages; use `make packages` to install them.

On Omarchy, `make upgrade-system` requires an interactive terminal and confirmation
that the update covers the whole system and may prompt for a reboot. It then calls
`omarchy-update` without bypassing its own prompts. Omarchy manages snapshots,
migrations, AUR updates, and orphan cleanup. There is no direct Pacman/Yay fallback:
upgrading only declared Pacman packages risks an unsupported partial upgrade.
See the [official Omarchy update workflow](https://omarchy.org/manual/updates/).

To run both sequentially, with system updates last because Omarchy may reboot:

```bash
make upgrade && make upgrade-system
```

Do not pass both targets to parallel Make; they are independent and could run
concurrently. For a mise-only preview, select the platform as described below:

```bash
mise -E macos upgrade --no-prune --dry-run
mise -E macos bootstrap packages upgrade --dry-run
```

The second preview is macOS-only; it is not a safe Omarchy upgrade path. The
Omarchy updater has no equivalent full dry-run exposed by these targets.

## Utilities

| Command | Responsibility |
|---|---|
| `make aur` | Rerun Omarchy's interactive AUR stage |
| `make ghostty-shader REPO=<git-url>` | Import Ghostty shaders into the checkout for review |

### Hex voice dictation

Hex is declared as the official Homebrew cask on macOS and the `hex-bin` AUR
package on Omarchy. Both paths are included in `make packages`; Omarchy prompts
for the normal AUR package review. The macOS cask requires Apple silicon and
macOS 15 or later. Review the
[official cask](https://github.com/anomalyco/homebrew-tap/blob/master/Casks/hex.rb)
before granting Homebrew 6 trust for the third-party tap:

```bash
brew trust --cask anomalyco/tap/hex
brew install --cask anomalyco/tap/hex
```

Hex transcribes on-device after downloading a speech model. Its Linux app is
beta; on Omarchy it uses `wl-clipboard` and `wtype` to paste into Wayland apps.
The first launch downloads the model and may request microphone or desktop
keyboard permissions; package installation does not grant them or enable login
startup. Optional OpenCode rewriting sends dictated text to the configured
model provider; leave that step off to keep dictation local.

Upstream: [Hex](https://anoma.ly/hex/),
[Homebrew cask](https://github.com/anomalyco/homebrew-tap/blob/master/Casks/hex.rb),
[Linux guide](https://github.com/anomalyco/hex/blob/dev/docs/linux.md), and
[AUR package](https://aur.archlinux.org/packages/hex-bin).
Last synced: 2026-11-24.

### Browse browser access

Browse is declared as the shared `npm:@opencode/browse` mise tool, available on
macOS and Omarchy. It does not replace `agent-browser`: the command names and
browser workflows are distinct. `agent-browser` normally drives its own
Chrome-for-Testing session; Browse connects through an extension to a supported
Chromium browser and can access its signed-in tabs. Avoid pointing both tools
at the same browser session at the same time.

The OpenCode MCP entry is in
[`opencode.jsonc.example`](../packages/opencode/.config/opencode/opencode.jsonc.example).
Merge its `mcp.servers.browse` block into the global OpenCode config you use
(`~/.config/opencode/opencode.json` or `opencode.jsonc`); the example is not
deployed automatically, so it does not overwrite private configuration.
The entry disables Browse's self-installing updates so mise remains the tool
owner. It still checks for releases; update Browse with mise.

After installing the tool and configuring OpenCode, run
`browse install --agent none` to install/pair the browser extension without
letting Browse edit agent configuration. The extension can read and operate on
pages in the paired browser, including authenticated sites. Treat page content
as agent-provided input, and don't leave sensitive tabs available to an agent
unless you intend it to access them.

Upstream: [Browse README](https://github.com/anomalyco/browse) and
[OpenCode MCP configuration](https://opencode.ai/docs/mcp-servers).
Last synced: 2026-11-24.

### Terminal Browser

Terminal Browser is declared as a shared mise GitHub tool for macOS and Linux.
`make tools` installs it and `make upgrade` updates it; use mise rather than
`terminal-browser upgrade` so the package owner stays consistent. Its Linux
runtime libraries (`alsa-lib`, `gtk3`, `mesa`, and `nss`) are declared for
Omarchy and installed by `make packages`.

Terminal Browser renders its own browser inside supported terminals and offers
an agent-control CLI. It complements, rather than replaces, Browse's access to
your paired browser or `agent-browser`'s separate Chrome session. The optional
`terminal-browser setup` installs agent skills and can edit agent configuration;
run it only if you want that integration. The app also collects usage telemetry
and crash reports; disable both in its settings or with
`TERMINAL_BROWSER_NO_TELEMETRY=1`.

Upstream: [Terminal Browser](https://terminal-browser.com/),
[GitHub releases](https://github.com/zenbu-labs/terminal-browser/releases), and
[Homebrew cask metadata](https://github.com/Homebrew/homebrew-cask/blob/master/Casks/t/terminal-browser.rb).
Last synced: 2026-11-24.

### Spaceman installation

Spaceman is declared as `brew-cask:anomalyco/tap/spaceman` in the macOS package
set. No custom installer is needed. Homebrew 6 requires explicit trust for
third-party casks. Review the
[official cask](https://github.com/anomalyco/homebrew-tap/blob/main/Casks/spaceman.rb)
first, then grant trust for this cask and add the tap if needed:

```bash
brew trust --cask anomalyco/tap/spaceman
brew tap anomalyco/tap
```

For a fresh installation, use Homebrew directly:

```bash
brew install --cask anomalyco/tap/spaceman
```

To bring an existing manual installation under Homebrew management, pause and quit
Spaceman, confirm all parked windows have returned, then use `--adopt`. Homebrew
requires the existing artifacts to match the cask and refuses differing ones;
do not bypass a mismatch with `--force`:

```bash
brew install --cask --adopt anomalyco/tap/spaceman
```

The official cask verifies the release's SHA-256 and installs the bundled CLI.
It is also included in `make packages`; the direct command above limits the
installation to Spaceman. Neither operation launches the app, grants Accessibility
access, enables login startup, or deploys configuration.

Disable every other window manager before opening Spaceman, then grant
Accessibility access yourself. Configuration deployment remains separate under
[Spaceman configuration copies](#spaceman-configuration-copies). Never remove
parked-window recovery files or use `brew uninstall --zap` while Spaceman has
windows parked off-screen; pause/quit and confirm that all windows are restored
first.

Upstream: [official cask](https://github.com/anomalyco/homebrew-tap/blob/main/Casks/spaceman.rb)
and [installation and recovery](https://github.com/anomalyco/spaceman/blob/v0.3.3/README.md).
Last synced: 2026-11-23.

## Platform selection and direct mise use

Make detects `PROFILE`, defaults `MISE_ENV` to that profile, and rejects conflicting
selections or a missing platform configuration. Override detection explicitly:

```bash
make bootstrap PROFILE=omarchy
```

If your shell exports another project's environment, such as `MISE_ENV=staging`,
select a matching profile and environment for this invocation:

```bash
make link PROFILE=macos MISE_ENV=macos
# On Omarchy:
make link PROFILE=omarchy MISE_ENV=omarchy
```

These command-line assignments do not change the parent shell's environment.

Deployment seeds an ignored, create-only `.miserc.local.toml` with the selected
platform. After deployment, direct mise commands inside the checkout can use that
default when neither `-E` nor `MISE_ENV` is set:

```bash
mise config ls
mise dot apply --dry-run
mise bootstrap --only packages --dry-run
```

Shell startup does not export a default `MISE_ENV`, and the checkout-local default
does not set that shell variable. An empty `echo "$MISE_ENV"` is therefore expected.
To verify platform selection, use `mise config ls` and look for
`.config/mise/config.<platform>.toml`; `(none)` in its Tools column means it declares
no runtime tools, not that the configuration is inactive.

Before initial deployment, use Make or explicitly select the environment with
`mise -E <platform> ...`. Existing workspace defaults and shell exports are
preserved; deployment will not repair an incorrect create-only default.

See [mise configuration architecture](architecture/mise.md) for global versus
checkout scope, machine-local overrides, optional repositories, and LaunchAgents.

## Migrating project environments and editor setup

Migration is deliberate, project by project. Mise does not automatically execute
`.envrc`. Move non-secret exports into `[env]`, explicit dotenv loading into
`_.file`, and PATH additions into `_.path`. Compatible Bash scripts can be loaded
with `_.source`, but direnv functions such as `PATH_add`, `layout`, and `source_up`
are not automatically available. Sourced scripts may run repeatedly; review them
for side effects and credential fetching before opting in. Do not globally discover
or source `.envrc` files, or register both environment loaders for the same project.
For task-scoped secret delivery rather than broad `[env]` exposure, see
[project secrets](secrets.md).

`dotf init` offers `mise.toml` instead of `.envrc`, including optional Neovim plugin
gating and `NVIM_LOCAL_CONFIG`. Review the generated file before trusting it; the
scaffolder neither trusts configs nor installs runtimes and never overwrites an
existing destination. Neovim's separate Lua trust check remains in place. Its
environment is inherited at launch, not refreshed when its working directory changes.
Use `mise exec -- nvim` when children should inherit the launching project's tool
paths; validate the actual editor/plugin workflows that matter to the project.
See the [dotf toolbox](reference/dotf.md) for scaffolding commands.

Existing project `.envrc` files, runtime installations, and machine-local settings
are not rewritten or deleted. The `packages/asdf/` sources, including
`.asdf-direnv.sh`, remain for existing symlink consumers, but neither platform
deploys them anymore. Preserving these files supports older setups; it does not
load their variables in a mise-only shell. Retain the legacy helper until its
consumers have migrated across machines. Stale shell integration files are no
longer sourced; removing them or uninstalling dependencies requires a separate,
explicitly scoped operation.
