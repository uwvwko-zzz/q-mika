"""Compile 32 transparent cels per outfit. Atlas order is documented in README."""

from build import ROOT, cv, np, matte


def extract(path):
    source = cv.imdecode(np.fromfile(path, np.uint8), cv.IMREAD_COLOR)
    for row in np.array_split(source, 4):
        for tile in np.array_split(row, 4, axis=1):
            rgba = matte(tile)
            mask = rgba[:, :, 3]
            count, labels, stats, _ = cv.connectedComponentsWithStats(
                (mask > 120).astype("uint8")
            )
            keep = np.zeros(count, bool)
            for i, (x, y, w, h, n) in enumerate(stats[1:], 1):
                if n > 50 and (
                    n > 8000
                    or (
                        x > 2
                        and y > 2
                        and x + w < tile.shape[1] - 2
                        and y + h < tile.shape[0] - 2
                    )
                ):
                    keep[i] = True
            m = keep[labels].astype("uint8")
            mask[cv.dilate(m, np.ones((5, 5), np.uint8)) == 0] = 0
            x, y, w, h, _ = max(stats[1:], key=lambda s: s[4])
            scale = min(168 / h, 188 / w)
            rgba[:, :, :3] = np.uint8(
                rgba[:, :, :3].astype(float) * mask[:, :, None] / 255
            )
            f = cv.warpAffine(
                rgba,
                np.float32(
                    [
                        [scale, 0, 128 - (x + w / 2) * scale],
                        [0, scale, 218 - (y + h) * scale],
                    ]
                ),
                (256, 256),
            )
            f[:, :, :3] = np.uint8(
                np.minimum(
                    255, f[:, :, :3].astype(float) * 255 / np.maximum(1, f[:, :, 3:4])
                )
            )
            yield f


if __name__ == "__main__":
    (ROOT / "skins").mkdir(exist_ok=True)
    for name in ["kitty", "snow"]:
        cells = [
            frame
            for suffix in ("", "props")
            for frame in extract(ROOT / "source" / (name + suffix + ".png"))
        ]
        atlas = np.vstack([np.hstack(cells[i : i + 8]) for i in range(0, 32, 8)])
        cv.imencode(".png", atlas)[1].tofile(ROOT / "skins" / (name + ".png"))
        print(name, atlas.shape)
