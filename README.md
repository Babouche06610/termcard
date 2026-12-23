<div align="center">

<img src="examples/hello.svg" alt="A terminal that types: pip install your-project" width="600" />

# termcard

**This terminal is a text file. Write yours, and get an animated SVG for your README.**

</div>

No recording to start over because of a typo, no 5 MB GIF, no server. One Python file, nothing to install, and the text stays sharp at any size. The card above weighs 4 KB.

## Use it

1. Get the file (Python 3.8 or newer):

```
curl -O https://raw.githubusercontent.com/Babouche06610/termcard/main/termcard.py
```

2. Write what should happen in `demo.txt`:

```text
title: your-project
$ pip install your-project
+ installed in 2 seconds
$ your-project --fix src/
src/app.py      3 problems fixed
! src/old.py    can't be read
# that's all: no settings, no account
```

3. Make the card, and put it in your README:

```
python termcard.py demo.txt
```

```markdown
<img src="demo.svg" alt="What it shows, in words" width="600">
```

| A line that starts with | Is shown |
| :-- | :-- |
| `$ ` | Typed, letter by letter |
| `+ ` | In green |
| `! ` | In red |
| `#` | In gray |
| Anything else | As it is, at once |

## Show what really happens

A demo that lies is worse than no demo. With `--run`, termcard runs the commands and shows **their real output**, with its colors:

<img src="examples/real.svg" alt="Python and sort commands with their real output" width="560" />

```
python termcard.py demo.txt --run
```

Add `--check` in your tests: it fails when the card no longer matches, so your README never goes out of date.

⚠️ `--run` really runs the commands on your computer. Only use it with files that you trust.

## Settings

At the top of the file, all optional:

| | |
| :-- | :-- |
| `title: my-tool` | In the title bar |
| `theme: dark` | `dark`, `light`, or `auto` (the default: follows the reader's) |
| `speed: 1.5` | Faster or slower |
| `width: 80` | Minimum number of columns |
| `loop: yes` | Starts again. By default it plays once, so that people can read the rest |

## Good to know

- **It works on GitHub**, because it only uses CSS. There is no JavaScript in the SVG.
- **People who turned off animations** see the final result directly.
- **It does not record.** For a full-screen program, use a recorder like [asciinema](https://asciinema.org) or [VHS](https://github.com/charmbracelet/vhs).

## Contribute

Something looks wrong? [Send us your text file](https://github.com/Babouche06610/termcard/issues/new). The tests run with `python -m unittest discover tests`.

You used it in a project? Tell us, we would love to see it. And a star helps others find it.

---

**The BOX² Studio team:** Babouche (founder, lead developer) · killian.maro (co-lead developer) · slimecarlate (CMO) · SirMacFrog (designer) · lilayo (administrator)

Made by [BOX² Studio](https://github.com/Babouche06610). Also: [offline-devtools](https://github.com/Babouche06610/offline-devtools) · [Discord](https://discord.gg/krqDb83zG6) · [Support us](https://buymeacoffee.com/box2studio) · MIT license
