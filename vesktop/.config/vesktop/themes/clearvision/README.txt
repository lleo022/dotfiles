ClearVision local configuration

Entry point: ~/.config/vesktop/themes/ClearVision.theme.css
Styles: clearvision/{main,betterdiscord,vencord}.css
These are customized local snapshots of ClearVision 7.0.1, without automatic
upstream updates. Source: https://github.com/ClearVision/ClearVision-v7
The upstream Apache 2.0 license is in LICENSE. Keep its author/source notices.

Personal images and preferences are excluded from Git. To choose a wallpaper,
create clearvision/local.css beside this file:

  :root {
    --cv-local-background-image: url("vencord:///themes/clearvision/space.png");
  }

Place your own image at that relative path, or change the URL in local.css.
Without local.css, the theme uses its shading without a wallpaper image.
Keep personal paths out of the tracked entry file. local.css, bitmap images,
generated accents, bytecode, and historical backups are ignored.
The Home icon is discord.svg from https://clearvision.github.io/icons/discord.svg.
Visible upstream name/version labels were removed; CSS attribution is retained.

Noctalia accents, tests, and restore instructions: noctalia/README.txt.
To prepare the dotfiles backup, run from the themes directory:
  python clearvision/noctalia/export_dotfiles.py --apply
This copies only reviewed portable source files; it never commits or pushes.
