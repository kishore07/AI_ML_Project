#!/usr/bin/env python3
"""
Reproducibly build the 100-image classroom dataset.

Source photographs
------------------
Real photographs come from the public "ImageNet sample images" collection
(https://github.com/EliSchwartz/imagenet-sample-images), which contains one
example photograph for each of the 1,000 ImageNet-1k classes. Because every
image belongs to an ImageNet class, the pretrained ResNet-50 model *can*
recognise it - which makes the lab results meaningful.

ImageNet images are provided for non-commercial research and educational use.
This dataset is intended only for classroom demonstration.

What the script does
--------------------
1. Downloads the 100 curated source photos listed in CURATED (fixed list).
2. Shuffles their order with a fixed random seed (SEED = 42) so the
   filenames image001..image100 are always assigned the same way.
3. Resizes the shorter side to 224 px and centre-crops to 224 x 224.
4. Saves as JPEG (quality 95) into dataset/cpu-images and dataset/gpu-images
   (byte-identical copies) and writes dataset/dataset-readme.csv.
5. Verifies that both folders contain identical files (SHA-256).

Usage:  python scripts/build_dataset.py
Requires: Pillow, requests (pip install pillow requests)
"""
import csv
import hashlib
import io
import random
import shutil
import sys
import time
from pathlib import Path

import requests
from PIL import Image

SEED = 42
SIZE = 224
BASE_URL = "https://raw.githubusercontent.com/EliSchwartz/imagenet-sample-images/master/"

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "dataset"
CACHE = ROOT / ".dataset-cache"

# (source filename, everyday category, ImageNet class index, ImageNet label)
# The ImageNet class index is the position of the synset in the sorted list of
# the 1,000 ImageNet-1k synsets - the same index ResNet-50 outputs.
CURATED = [
    # ---- Dogs (12)
    ("n02085620_Chihuahua.JPEG", "Dog", 151, "Chihuahua"),
    ("n02088364_beagle.JPEG", "Dog", 162, "beagle"),
    ("n02099601_golden_retriever.JPEG", "Dog", 207, "golden retriever"),
    ("n02099712_Labrador_retriever.JPEG", "Dog", 208, "Labrador retriever"),
    ("n02106662_German_shepherd.JPEG", "Dog", 235, "German shepherd"),
    ("n02110185_Siberian_husky.JPEG", "Dog", 250, "Siberian husky"),
    ("n02110341_dalmatian.JPEG", "Dog", 251, "dalmatian"),
    ("n02110958_pug.JPEG", "Dog", 254, "pug"),
    ("n02111889_Samoyed.JPEG", "Dog", 258, "Samoyed"),
    ("n02108089_boxer.JPEG", "Dog", 242, "boxer"),
    ("n02106166_Border_collie.JPEG", "Dog", 232, "Border collie"),
    ("n02113799_standard_poodle.JPEG", "Dog", 267, "standard poodle"),
    # ---- Cats (5)
    ("n02123045_tabby.JPEG", "Cat", 281, "tabby"),
    ("n02123159_tiger_cat.JPEG", "Cat", 282, "tiger cat"),
    ("n02123394_Persian_cat.JPEG", "Cat", 283, "Persian cat"),
    ("n02123597_Siamese_cat.JPEG", "Cat", 284, "Siamese cat"),
    ("n02124075_Egyptian_cat.JPEG", "Cat", 285, "Egyptian cat"),
    # ---- Birds (12)
    ("n01518878_ostrich.JPEG", "Bird", 9, "ostrich"),
    ("n01531178_goldfinch.JPEG", "Bird", 11, "goldfinch"),
    ("n01558993_robin.JPEG", "Bird", 15, "robin"),
    ("n01580077_jay.JPEG", "Bird", 17, "jay"),
    ("n01614925_bald_eagle.JPEG", "Bird", 22, "bald eagle"),
    ("n01622779_great_grey_owl.JPEG", "Bird", 24, "great grey owl"),
    ("n01806143_peacock.JPEG", "Bird", 84, "peacock"),
    ("n01818515_macaw.JPEG", "Bird", 88, "macaw"),
    ("n01833805_hummingbird.JPEG", "Bird", 94, "hummingbird"),
    ("n01843383_toucan.JPEG", "Bird", 96, "toucan"),
    ("n02007558_flamingo.JPEG", "Bird", 130, "flamingo"),
    ("n02051845_pelican.JPEG", "Bird", 144, "pelican"),
    # ---- Cars (8)
    ("n04285008_sports_car.JPEG", "Car", 817, "sports car"),
    ("n03100240_convertible.JPEG", "Car", 511, "convertible"),
    ("n02930766_cab.JPEG", "Car", 468, "cab"),
    ("n03594945_jeep.JPEG", "Car", 609, "jeep"),
    ("n03770679_minivan.JPEG", "Car", 656, "minivan"),
    ("n03670208_limousine.JPEG", "Car", 627, "limousine"),
    ("n03930630_pickup.JPEG", "Car", 717, "pickup"),
    ("n02814533_beach_wagon.JPEG", "Car", 436, "beach wagon"),
    # ---- Motorcycles / scooters (2)
    ("n03785016_moped.JPEG", "Motorcycle", 665, "moped"),
    ("n03791053_motor_scooter.JPEG", "Motorcycle", 670, "motor scooter"),
    # ---- Bicycles (3)
    ("n03792782_mountain_bike.JPEG", "Bicycle", 671, "mountain bike"),
    ("n02835271_bicycle-built-for-two.JPEG", "Bicycle", 444, "bicycle-built-for-two"),
    ("n04482393_tricycle.JPEG", "Bicycle", 870, "tricycle"),
    # ---- Fruit (6)
    ("n07742313_Granny_Smith.JPEG", "Apple", 948, "Granny Smith"),
    ("n07753592_banana.JPEG", "Banana", 954, "banana"),
    ("n07747607_orange.JPEG", "Orange", 950, "orange"),
    ("n07749582_lemon.JPEG", "Fruit", 951, "lemon"),
    ("n07753275_pineapple.JPEG", "Fruit", 953, "pineapple"),
    ("n07745940_strawberry.JPEG", "Fruit", 949, "strawberry"),
    # ---- Bottles (5)
    ("n02823428_beer_bottle.JPEG", "Bottle", 440, "beer bottle"),
    ("n04557648_water_bottle.JPEG", "Bottle", 898, "water bottle"),
    ("n04591713_wine_bottle.JPEG", "Bottle", 907, "wine bottle"),
    ("n03983396_pop_bottle.JPEG", "Bottle", 737, "pop bottle"),
    ("n03937543_pill_bottle.JPEG", "Bottle", 720, "pill bottle"),
    # ---- Chairs (3)
    ("n03376595_folding_chair.JPEG", "Chair", 559, "folding chair"),
    ("n04099969_rocking_chair.JPEG", "Chair", 765, "rocking chair"),
    ("n02791124_barber_chair.JPEG", "Chair", 423, "barber chair"),
    # ---- Laptops / computers (4)
    ("n03642806_laptop.JPEG", "Laptop", 620, "laptop"),
    ("n03832673_notebook.JPEG", "Laptop", 681, "notebook"),
    ("n03085013_computer_keyboard.JPEG", "Computer accessory", 508, "computer keyboard"),
    ("n03793489_mouse.JPEG", "Computer accessory", 673, "mouse"),
    # ---- Mobile phone (1)
    ("n02992529_cellular_telephone.JPEG", "Mobile phone", 487, "cellular telephone"),
    # ---- Shoes (5)
    ("n04120489_running_shoe.JPEG", "Shoe", 770, "running shoe"),
    ("n03680355_Loafer.JPEG", "Shoe", 630, "Loafer"),
    ("n03047690_clog.JPEG", "Shoe", 502, "clog"),
    ("n04133789_sandal.JPEG", "Shoe", 774, "sandal"),
    ("n03124043_cowboy_boot.JPEG", "Shoe", 514, "cowboy boot"),
    # ---- Flowers (2)
    ("n11939491_daisy.JPEG", "Flower", 985, "daisy"),
    ("n12057211_yellow_lady's_slipper.JPEG", "Flower", 986, "yellow lady's slipper"),
    # ---- Wild animals and insects (13)
    ("n02129165_lion.JPEG", "Wild animal", 291, "lion"),
    ("n02129604_tiger.JPEG", "Wild animal", 292, "tiger"),
    ("n02391049_zebra.JPEG", "Wild animal", 340, "zebra"),
    ("n02504458_African_elephant.JPEG", "Wild animal", 386, "African elephant"),
    ("n02510455_giant_panda.JPEG", "Wild animal", 388, "giant panda"),
    ("n02509815_lesser_panda.JPEG", "Wild animal", 387, "lesser panda"),
    ("n02132136_brown_bear.JPEG", "Wild animal", 294, "brown bear"),
    ("n02134084_ice_bear.JPEG", "Wild animal", 296, "ice bear"),
    ("n02119022_red_fox.JPEG", "Wild animal", 277, "red fox"),
    ("n02325366_wood_rabbit.JPEG", "Wild animal", 330, "wood rabbit"),
    ("n02356798_fox_squirrel.JPEG", "Wild animal", 335, "fox squirrel"),
    ("n02165456_ladybug.JPEG", "Insect", 301, "ladybug"),
    ("n02206856_bee.JPEG", "Insect", 309, "bee"),
    # ---- Everyday objects, vehicles and food (19)
    ("n02676566_acoustic_guitar.JPEG", "Musical instrument", 402, "acoustic guitar"),
    ("n03452741_grand_piano.JPEG", "Musical instrument", 579, "grand piano"),
    ("n02690373_airliner.JPEG", "Aircraft", 404, "airliner"),
    ("n04146614_school_bus.JPEG", "Bus", 779, "school bus"),
    ("n02708093_analog_clock.JPEG", "Clock / watch", 409, "analog clock"),
    ("n03197337_digital_watch.JPEG", "Clock / watch", 531, "digital watch"),
    ("n02769748_backpack.JPEG", "Bag", 414, "backpack"),
    ("n03063599_coffee_mug.JPEG", "Kitchenware", 504, "coffee mug"),
    ("n04398044_teapot.JPEG", "Kitchenware", 849, "teapot"),
    ("n04442312_toaster.JPEG", "Appliance", 859, "toaster"),
    ("n04404412_television.JPEG", "Electronics", 851, "television"),
    ("n04074963_remote_control.JPEG", "Electronics", 761, "remote control"),
    ("n03976467_Polaroid_camera.JPEG", "Electronics", 732, "Polaroid camera"),
    ("n04507155_umbrella.JPEG", "Umbrella", 879, "umbrella"),
    ("n04380533_table_lamp.JPEG", "Furniture", 846, "table lamp"),
    ("n03891251_park_bench.JPEG", "Furniture", 703, "park bench"),
    ("n07873807_pizza.JPEG", "Food", 963, "pizza"),
    ("n07714990_broccoli.JPEG", "Vegetable", 937, "broccoli"),
    ("n07734744_mushroom.JPEG", "Vegetable", 947, "mushroom"),
]


def download(name: str) -> bytes:
    CACHE.mkdir(exist_ok=True)
    cached = CACHE / name
    if cached.exists():
        return cached.read_bytes()
    url = BASE_URL + requests.utils.quote(name)
    for attempt in range(4):
        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            cached.write_bytes(r.content)
            return r.content
        except requests.RequestException as exc:
            print(f"  retry {attempt + 1} for {name}: {exc}")
            time.sleep(2 * (attempt + 1))
    raise SystemExit(f"Could not download {url}")


def to_224(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = img.size
    scale = SIZE / min(w, h)
    img = img.resize((max(SIZE, round(w * scale)), max(SIZE, round(h * scale))), Image.BICUBIC)
    w, h = img.size
    left, top = (w - SIZE) // 2, (h - SIZE) // 2
    return img.crop((left, top, left + SIZE, top + SIZE))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    assert len(CURATED) == 100, f"expected 100 images, found {len(CURATED)}"
    assert len({c[0] for c in CURATED}) == 100, "duplicate source images"

    order = list(CURATED)
    random.Random(SEED).shuffle(order)

    cpu_dir, gpu_dir = DATASET / "cpu-images", DATASET / "gpu-images"
    for d in (cpu_dir, gpu_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    rows, hashes = [], set()
    for i, (src, category, idx, label) in enumerate(order, start=1):
        fname = f"image{i:03d}.jpg"
        print(f"[{i:3d}/100] {src} -> {fname}")
        img = to_224(download(src))
        out = cpu_dir / fname
        img.save(out, "JPEG", quality=95)
        shutil.copyfile(out, gpu_dir / fname)
        digest = sha256(out)
        if digest in hashes:
            raise SystemExit(f"duplicate image content detected: {fname}")
        hashes.add(digest)
        rows.append({
            "filename": fname,
            "expected_category": category,
            "imagenet_class_index": idx,
            "imagenet_label": label,
            "width": SIZE,
            "height": SIZE,
            "source_file": src,
            "source_url": BASE_URL + src,
            "sha256": digest,
        })

    with open(DATASET / "dataset-readme.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # Verify both folders are identical
    for r in rows:
        if sha256(gpu_dir / r["filename"]) != r["sha256"]:
            raise SystemExit(f"cpu-images and gpu-images differ for {r['filename']}")
    print(f"\nDone: 100 unique 224x224 images written to {cpu_dir} and {gpu_dir}")
    print("Both folders verified identical (SHA-256).")


if __name__ == "__main__":
    sys.exit(main())
