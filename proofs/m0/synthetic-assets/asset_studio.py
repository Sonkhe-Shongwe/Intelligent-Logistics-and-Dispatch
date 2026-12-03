"""Bounded P0.16 offline processor. No generation, network or publication."""
import argparse
import hashlib
import io
import json
import re
import shutil
import tempfile
from pathlib import Path
from PIL import Image, __version__ as PILLOW_VERSION

VERSION = "0.1"
MAX_BYTES = 20_000_000
MAX_PIXELS = 16_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS
SLOTS = {"R01": ("portrait", 1, 4), "R02": ("portrait", 5, 8),
         "O01": ("portrait", 9, 12), "O02": ("vehicle", 1, 1),
         "O03": ("vehicle", 2, 2), "O04": ("vehicle", 3, 3),
         "O05": ("vehicle", 4, 4)}
PINNED = {"R01": "63de2b8a98cb1c30f672270eeac698f9f10382e0e38e8c77e36ca8945e3f0de6",
          "R02": "9ee94d4df6492d8915cbed6457b8ffa37f181d603a3df49100b0576555a8e322"}
EXCLUDED = "68a0e0953abb6606da292579dbc8e5821bdda3773a3e08b6ba8ea5752974fadf"
TARGETS = {"portrait": {"full": (512, 512, 80000), "thumb": (128, 128, 16000)},
           "vehicle": {"full": (960, 640, 200000), "thumb": (320, 213, 40000)}}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_child(root, name):
    require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", name), "unsafe name")
    require(name not in (".", "..") and not name.endswith("."), "unsafe name")
    p = root / name
    require(not p.is_symlink() and p.resolve() == root.resolve() / name, "unsafe link/path")
    return p


def roots(workspace):
    root = Path(workspace).resolve(strict=True)
    require(root.is_dir(), "workspace must exist")
    intake, output = safe_child(root, "intake"), safe_child(root, "private")
    require(intake.is_dir(), "intake must exist")
    output.mkdir(exist_ok=True)
    require(output.is_dir(), "private must be directory")
    return intake, output


def read_source(intake, slot, name, sha):
    require(slot in SLOTS, "unknown slot")
    require(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha), "invalid source hash")
    require(sha != EXCLUDED, "excluded output")
    require(slot not in PINNED or sha == PINNED[slot], "historical source pin mismatch")
    require(slot in PINNED or sha not in PINNED.values(), "historical source reused")
    p = safe_child(intake, name)
    require(p.is_file() and 0 < p.stat().st_size <= MAX_BYTES, "missing or oversized source")
    data = p.read_bytes()
    require(len(data) <= MAX_BYTES and digest(data) == sha, "source hash mismatch")
    with Image.open(io.BytesIO(data)) as im:
        require(im.format in ("PNG", "JPEG", "WEBP") and getattr(im, "n_frames", 1) == 1, "unsupported source")
        require(im.width * im.height <= MAX_PIXELS, "pixel limit")
        im.verify()
    with Image.open(io.BytesIO(data)) as im:
        require(im.getexif().get(274, 1) == 1, "orientation must be normal")
        im.load()
        require(im.mode == "RGB", "RGB source required")
        return im.copy(), len(data)


def expected(slot):
    kind, first, last = SLOTS[slot]
    letter, entity = ("P", "EMP") if kind == "portrait" else ("V", "FLEET")
    return [(f"P016-{letter}{i:02}", f"P016-{entity}-{i:02}") for i in range(first, last + 1)]


def boxes(slot, size):
    w, h = size
    if SLOTS[slot][0] == "portrait":
        require(w == h and w % 2 == 0, "expected even square 2x2 sheet")
        n = w // 2
        require(n - 20 >= 512, "portrait crop too small")
        return [(x + 10, y + 10, x + n - 10, y + n - 10) for y in (0, n) for x in (0, n)]
    require(w >= 960 and h >= 640 and w * 2 == h * 3, "vehicle must be native 3:2, at least 960x640")
    return [(0, 0, w, h)]


def encode(im, target):
    w, h, limit = target
    require(im.width >= w and im.height >= h, "upscaling prohibited")
    scaled = im.resize((w, h), Image.Resampling.LANCZOS)
    for q in (88, 84, 80, 76):
        buf = io.BytesIO()
        scaled.save(buf, format="WEBP", quality=q, method=6)
        data = buf.getvalue()
        if len(data) <= limit:
            check_variant(data, target)
            return data, q
    raise ValueError("byte budget not met at permitted quality")


def check_variant(data, target):
    w, h, limit = target
    require(0 < len(data) <= limit, "variant size budget")
    with Image.open(io.BytesIO(data)) as im:
        require(im.format == "WEBP" and im.size == (w, h) and getattr(im, "n_frames", 1) == 1, "invalid variant")
        im.load()


def audit_slot(intake, output, slot):
    folder = safe_child(output, slot)
    rp = safe_child(folder, "receipt.json")
    require(0 < rp.stat().st_size <= 100000, "receipt size limit")
    receipt = json.loads(rp.read_text(encoding="utf-8"))
    require(receipt["version"] == VERSION and receipt["slot"] == slot and receipt["status"] == "TECHNICAL_PASS_PRIVATE", "receipt identity")
    require(receipt["pillow"] == PILLOW_VERSION and receipt["layout_reviewed"] is True, "processing settings mismatch")
    im, count = read_source(intake, slot, receipt["source_name"], receipt["source_sha256"])
    require(receipt["source_bytes"] == count and receipt["source_size"] == list(im.size), "source metadata mismatch")
    assets, kind = receipt["assets"], SLOTS[slot][0]
    require(len(assets) == len(expected(slot)), "asset count mismatch")
    files = {"receipt.json"}
    for a, (aid, eid), box in zip(assets, expected(slot), boxes(slot, im.size)):
        require((a["asset_id"], a["entity_id"]) == (aid, eid) and a["crop_box"] == list(box) and a["type"] == kind and a["synthetic"] is True, "linkage mismatch")
        require(a["review_status"] == "PENDING_VISUAL_RIGHTS_LOADING" and a["crop_sha256"] == digest(im.crop(box).tobytes()), "crop/review mismatch")
        require(set(a["variants"]) == set(TARGETS[kind]), "variant set mismatch")
        for key, target in TARGETS[kind].items():
            v = a["variants"][key]
            name = f"{aid}-{key}.webp"
            require(v["private_file"] == name and v["mime"] == "image/webp" and v["width"] == target[0] and v["height"] == target[1] and v["quality"] in (88, 84, 80, 76), "variant metadata mismatch")
            vp = safe_child(folder, name)
            require(0 < vp.stat().st_size <= target[2], "variant size budget")
            data = vp.read_bytes()
            require(v["bytes"] == len(data) and v["sha256"] == digest(data), "variant integrity mismatch")
            check_variant(data, target)
            files.add(name)
    require({p.name for p in folder.iterdir()} == files, "unexpected output files")
    return receipt


def audit(workspace):
    intake, output = roots(workspace)
    require(all(p.name in SLOTS for p in output.iterdir()), "unknown/staged output; reconcile before continuing")
    receipts = [audit_slot(intake, output, slot) for slot in SLOTS if (output / slot).exists()]
    sources, crops, variants = set(), set(), set()
    for r in receipts:
        require(r["source_sha256"] not in sources, "duplicate source")
        sources.add(r["source_sha256"])
        for a in r["assets"]:
            require(a["crop_sha256"] not in crops, "identical crop")
            crops.add(a["crop_sha256"])
            for v in a["variants"].values():
                require(v["sha256"] not in variants, "identical variant")
                variants.add(v["sha256"])
    return {"status": "TECHNICAL_ONLY", "receipts": receipts, "asset_count": len(crops), "variant_count": len(variants)}


def process(workspace, slot, name, sha, layout_reviewed=False):
    require(layout_reviewed is True, "human layout/framing review required")
    intake, output = roots(workspace)
    prior = audit(workspace)
    im, count = read_source(intake, slot, name, sha)
    dest = safe_child(output, slot)
    if dest.exists():
        r = audit_slot(intake, output, slot)
        require(r["source_sha256"] == sha and r["source_name"] == name, "conflicting completed slot")
        return r
    require(all(r["source_sha256"] != sha for r in prior["receipts"]), "duplicate source")
    seen_crops = {a["crop_sha256"] for r in prior["receipts"] for a in r["assets"]}
    seen_variants = {v["sha256"] for r in prior["receipts"] for a in r["assets"] for v in a["variants"].values()}
    crops = boxes(slot, im.size)
    stage = Path(tempfile.mkdtemp(prefix=f".{slot}.stage-", dir=output))
    try:
        assets, kind = [], SLOTS[slot][0]
        for (aid, eid), box in zip(expected(slot), crops):
            crop = im.crop(box)
            ch = digest(crop.tobytes())
            require(ch not in seen_crops, "identical crop")
            seen_crops.add(ch)
            variants = {}
            for key, target in TARGETS[kind].items():
                data, q = encode(crop, target)
                vh = digest(data)
                require(vh not in seen_variants, "identical variant")
                seen_variants.add(vh)
                filename = f"{aid}-{key}.webp"
                (stage / filename).write_bytes(data)
                variants[key] = {"private_file": filename, "width": target[0], "height": target[1], "bytes": len(data), "sha256": vh, "mime": "image/webp", "quality": q}
            assets.append({"asset_id": aid, "entity_id": eid, "type": kind, "synthetic": True, "review_status": "PENDING_VISUAL_RIGHTS_LOADING", "crop_box": list(box), "crop_sha256": ch, "variants": variants})
        r = {"version": VERSION, "pillow": PILLOW_VERSION, "slot": slot, "status": "TECHNICAL_PASS_PRIVATE", "source_name": name, "source_sha256": sha, "source_bytes": count, "source_size": list(im.size), "layout_reviewed": True, "assets": assets}
        (stage / "receipt.json").write_text(json.dumps(r, indent=2) + "\n", encoding="utf-8")
        require(not dest.exists(), "concurrent output; stop")
        stage.rename(dest)
        return audit_slot(intake, output, slot)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace")
    parser.add_argument("--slot", choices=SLOTS)
    parser.add_argument("--source")
    parser.add_argument("--sha256")
    parser.add_argument("--layout-reviewed", action="store_true")
    args = parser.parse_args()
    try:
        result = process(args.workspace, args.slot, args.source, args.sha256, args.layout_reviewed) if args.slot else audit(args.workspace)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, KeyError, TypeError, Image.DecompressionBombError) as exc:
        parser.exit(2, f"HELD: {exc}\n")


if __name__ == "__main__":
    main()
