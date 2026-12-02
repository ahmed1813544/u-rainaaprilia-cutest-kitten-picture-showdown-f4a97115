# Cutest Kitten Picture Showdown

[![Bounty](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![Rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/ahmed1813544/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/rank.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![Reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/ahmed1813544/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/reward.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)

Entry for the [Cutest Kitten Picture Showdown](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
make.fun bounty: a program that draws the cutest kitten picture it can,
as a single image.

## The picture

A tiny cream kitten with huge glossy amber eyes peeks out of a woven
basket in warm morning light — pink inner ears, ginger forehead stripes,
blush cheeks and whiskers, one paw resting on the rim beside a red ball
of yarn, a little butterfly and floating hearts nearby. Everything is
drawn in code: no external images, no downloads.

## How it works

`main.py` (Python standard library only — the grading sandbox has no
Pillow and no network) renders the scene with a small anti-aliased
vector rasteriser (ellipses, triangles, capsules, rounded rectangles)
onto a 768×768 canvas, then hand-rolls the PNG encoding with `zlib`.

It is fully deterministic: run it twice and the output bytes are
identical.

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=out python3 main.py   # writes out/entry.png
```

Output: one PNG, 768×768, well under the 1 MiB / 1024×1024 caps.

## License

MIT — see [LICENSE](LICENSE).
