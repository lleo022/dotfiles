ClearVision + Noctalia accents
============================

The companion theme starts with the original blue and is not enabled by the
installer. Existing ClearVision stays enabled throughout.

INSTALL (as leo22; no sudo)
  python ~/.config/vesktop/themes/clearvision/noctalia/install.py --install

Then enable "ClearVision (noctalia)" alongside ClearVision in Vencord's
Themes settings, and run:
  noctalia msg templates-apply

Noctalia watches its config directory. If it has not picked up the new template
yet, wait for reload before applying templates. No shell restart is required.
Do not enable the cached Midnight/Material/System24 Discord templates for this.

The installer creates ~/.config/noctalia/clearvision-template.toml and copies
palette.json.template to ~/.config/noctalia/templates/clearvision-palette.json.
It refuses to overwrite different contents. Existing template selections and
Vencord settings are not rewritten. Custom NOCTALIA_CONFIG_HOME,
NOCTALIA_STATE_HOME, and XDG base directories are supported; run the installer
with the same environment as your shell session.

HOW IT WORKS
  Noctalia's synchronous pre-hook publishes the original blue pair and deletes
  old staging data. Noctalia renders primary/mode/image metadata into a staging
  JSON file under ~/.local/state/noctalia/clearvision/. Only a successful render
  invokes the synchronous post-hook to validate and publish colors.

  publish.py extracts the primary hue, retains each original accent's HSL
  saturation, and solves for its original relative luminance. RGB rounding is
  bounded to an absolute luminance error of 0.003. This preserves contrast on
  opaque backgrounds within that tolerance, not an absolute accessibility
  guarantee over wallpaper/translucency. Primary saturation below 5% falls back
  to blue; no hue is invented for gray/black/white palettes.

  Only --cv-noctalia-main and --cv-noctalia-hover are generated. The entry file
  uses typed CSS color properties with #2780e6 and #1e63b3 as initial values and
  var() fallbacks. The normal ClearVision variable relationships remain intact.
  Root-level output makes Vencord's nonrecursive directory watcher reload it.
  Unchanged output is not rewritten; publication is atomic and locked.

FALLBACKS AND LIMITS
  Missing/disabled companion, invalid CSS colors, bad JSON, unresolved tokens,
  stale output, missing template inputs, and failed renders leave original blue.
  Staging must follow a successful begin operation and be at most 120 seconds
  old. A publish consumes its pending marker so staging cannot be replayed.
  A brief blue interval during successful generation is expected.

  Noctalia serializes synchronous hooks and discards superseded applications;
  do not run overlapping independent CLI template-generation jobs against the
  live staging directory. Standalone tests should use isolated state directories.

  Palette extraction failure before hooks run, a stopped Noctalia process, or
  a filesystem failure preventing fallback publication may retain the previous
  valid color. These cannot be recovered by template hooks alone. Warnings are
  sent to stderr and captured by Noctalia's hook logging. No polling daemon or
  forced application restart is installed.

VERIFY
  python ~/.config/vesktop/themes/clearvision/noctalia/test_publish.py

  Change wallpapers and confirm main/hover accents update without restarting
  Vesktop. Inspect buttons, links, channel/DM selections, mentions, unread states,
  keyboard focus, disabled controls, popout windows, reduced motion, forced
  colors, and Discord's saturation setting. Check translucent elements visually.
  Disable the companion and confirm the exact original blue pair returns.

  Automated tests cover all 360 hues in both modes, malformed/neutral input,
  stale/missing/replayed staging, atomic output, deduplication, and symlink refusal.
  The installed Noctalia engine and synchronous hooks were tested with isolated
  config/state directories. Browser rendering and live Discord reloads could
  not be tested in the agent sandbox; Chromium startup was blocked.

UNDO
  Disable the companion in Vencord, then remove
  ~/.config/noctalia/clearvision-template.toml. The original blue is restored.
  The copied template and generated state files may be removed afterward.
  ClearVision.before-noctalia.css is the original entry-file backup, and
  enabled-themes.before.json records the original enabled-theme list. Restore
  the entry backup only if no later edits need preserving. Vendored main.css
  and vencord.css were not changed by this integration.

DOTFILES BACKUP AND RESTORE
  Run from the installed themes directory:
    python clearvision/noctalia/export_dotfiles.py --apply
  This creates a vesktop GNU Stow package in ~/dotfiles and adds root ignore
  rules for the installed Noctalia registration and copied template. The export
  uses an explicit source allowlist and stops on conflicting destination files.
  The package's .gitignore excludes all bitmap images, local.css, generated
  accent CSS, bytecode, and old backups. No image or personal absolute path is
  included in this package. Generic relative resource paths remain necessary.
  Before committing, review git status and the staged diff; do not use git add -f.
  The export itself does not stage, commit, push, or move live files.

  On a fresh device, install Vesktop, Python 3.11+, GNU Stow, and Noctalia v5
  with the user-template/hook support documented above. Clone the dotfiles repo.
  Create a REAL themes directory, then link individual source files:
    mkdir -p ~/.config/vesktop/themes
    cd ~/dotfiles
    stow --no-folding vesktop
    python ~/.config/vesktop/themes/clearvision/noctalia/install.py --install
  Enable ClearVision V7 and ClearVision (noctalia) in Vencord, then run:
    noctalia msg templates-apply

  --no-folding is required: a whole-directory symlink would put ignored runtime
  files and personal images inside the repo. The publisher resolves its output
  from XDG_CONFIG_HOME, independently of the script's source location.
  Existing files on this device may cause Stow conflicts; preserve them and
  review individually. The export leaves the current install running as-is.

  Wallpaper files are deliberately not backed up. The entry falls back to no
  image until you create clearvision/local.css and add your own image. See the
  parent README.txt for the example. Keep the two original blue fallback values.
  Do not commit the installed Noctalia registration: install.py regenerates its
  absolute paths for each machine. No application session/settings are backed up.
