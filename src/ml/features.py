"""Offline PetFinder inputs. No competition records are written to disk."""
import os
import zipfile
from pathlib import Path
from PIL import Image, ImageOps
import numpy as np
import pandas as pd

SEED = 142
FLAGS = ["Subject Focus", "Eyes", "Face", "Near", "Action", "Accessory",
         "Group", "Collage", "Human", "Occlusion", "Info", "Blur"]
A_COLS = ["PetID", "RescuerID", "Age", "Type", "Breed1", "Breed2", "Color1",
          "Color2", "Color3", "Fee", "Description", "Health", "Vaccinated",
          "PhotoAmt", "State", "AdoptionSpeed"]
TABLES = {"adoption": (A_COLS, 14993), "pawpularity": (["Id", *FLAGS, "Pawpularity"], 9912),
          "breed": (["BreedID", "BreedName"], 307), "color": (["ColorID", "ColorName"], 7),
          "state": (["StateID", "StateName"], 15)}
A_FEATURES = ["log_age", "dog", "mixed", "black", "not_vaccinated", "unknown_vaccine",
              "log_fee", "log_text", "missing_text", "log_photos", "health_flag", "older_mixed"]


def adoption_features(df):
    age = df.Age.clip(0,240)
    mixed = (df.Breed1 == 307) | (df.Breed2 == 307)
    length = df.Description.fillna("").astype(str).str.strip().str.len().clip(0,2000)
    return np.column_stack([np.log1p(age), df.Type==1, mixed, df.Color1==1, df.Vaccinated==2,
                            df.Vaccinated==3, np.log1p(df.Fee.clip(0,2000)), np.log1p(length),
                            length==0, np.log1p(df.PhotoAmt.fillna(0).clip(0,30)),
                            df.Health.isin([2,3]), mixed & (age>=12)]).astype(float)


def pixel_features(image):
    """Bounded 96 x 96 luminance features. Eye region is only a spatial proxy."""
    im = ImageOps.exif_transpose(image)
    w,h = im.size
    a = np.asarray(im.convert("RGB").resize((96,96), Image.Resampling.NEAREST), float)
    g = a @ [.299,.587,.114]
    lap = 4*g[1:-1,1:-1]-g[2:,1:-1]-g[:-2,1:-1]-g[1:-1,2:]-g[1:-1,:-2]
    edge = abs(lap)
    total = edge.sum()+1e-9
    sat = ((a.max(2)-a.min(2))/np.maximum(a.max(2),1)).mean()
    return np.clip([1-abs(g.mean()/255-.52)/.52, g.std()/70, np.log1p(lap.var())/10,
                    1.6*edge[17:77,17:77].sum()/total, 3*edge[19:48,19:75].sum()/total,
                    min(w,h)/max(w,h), sat/.65], 0, 1)


def input_root():
    local = Path("/tmp/petfinder-real-data")
    kaggle = Path("/kaggle/input")
    return Path(os.environ.get("PAWYIELD_INPUT", kaggle if kaggle.is_dir() else local))


def discover(root):
    """Require all five complete tables, even when inputs are nested or zipped."""
    found = {}

    def read(stream):
        try:
            header = set(pd.read_csv(stream, nrows=0).columns)
        except (ValueError, UnicodeError):
            return
        for name, (cols, count) in TABLES.items():
            if name not in found and set(cols) <= header:
                stream.seek(0)
                ids = {key: str for key in ["Id", "PetID", "RescuerID"] if key in cols}
                table = pd.read_csv(stream, usecols=cols, dtype=ids)
                if len(table) == count:
                    found[name] = table[cols]

    root = Path(root)
    for path in sorted(root.rglob("*.csv")):
        with path.open("rb") as stream:
            read(stream)
        if len(found) == len(TABLES):
            break
    if len(found) < len(TABLES):
        for path in sorted(root.rglob("*.zip")):
            if zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as archive:
                    for member in archive.namelist():
                        if member.lower().endswith(".csv"):
                            with archive.open(member) as stream:
                                read(stream)
            if len(found) == len(TABLES):
                break
    missing = TABLES.keys() - found.keys()
    if missing:
        raise FileNotFoundError("Attach complete PetFinder inputs for " + ", ".join(sorted(missing)))
    return found


def load_data(root=None):
    found = discover(root if root is not None else input_root())
    a, b = found["adoption"], found["pawpularity"]
    for df, key, label, low, high in [(a,"PetID","AdoptionSpeed",0,4),(b,"Id","Pawpularity",1,100)]:
        if df[key].nunique() != len(df) or not df[label].isin(range(low, high+1)).all():
            raise ValueError("Invalid IDs or target in " + label)
    if a.RescuerID.isna().any() or not b[FLAGS].isin([0,1]).all().all():
        raise ValueError("Missing rescuer or invalid photo flags")
    for name, fields in [("breed", ["Breed1","Breed2"]), ("color", ["Color1","Color2","Color3"]),
                         ("state", ["State"])]:
        key, value = TABLES[name][0]
        labels = found[name].set_index(key)[value]
        if not labels.index.is_unique or labels.isna().any():
            raise ValueError("Invalid lookup " + name)
        for field in fields:
            if (a[field].ne(0) & a[field].map(labels).isna()).any():
                raise ValueError("Unmapped " + field)
    # Validate numeric codes used in both languages against the attached dictionaries.
    breeds = found["breed"].set_index("BreedID").BreedName
    colors = found["color"].set_index("ColorID").ColorName
    if breeds.at[307] != "Mixed Breed" or colors.at[1] != "Black":
        raise ValueError("Unexpected label encoding")
    states = found["state"].set_index("StateID").StateName
    a["Region"] = a.State.map(states)
    info = dict(A="PetFinder Adoption", B="Pawpularity annotations", adoption_rows=len(a),
                photo_rows=len(b), rescuers=a.RescuerID.nunique(), images_read=0,
                breeds=len(breeds), colors=len(colors), states=len(states), represented=a.Region.nunique(),
                unrepresented=sorted(set(states)-set(a.Region)))
    print("Data provenance", info)
    return a, b, info


def showcase(a):
    """Six composites. Only modes, medians and sizes of broad cohorts are published."""
    cards = []
    for species, low, high in [(1,6,23), (2,0,5), (1,60,999), (2,6,59), (1,0,5), (2,60,999)]:
        band = a[(a.Type==species) & a.Age.between(low, high)]
        if len(band) < 100:
            raise ValueError("Too few records for a composite")
        card = {k:int(band[k].mode().iloc[0]) for k in ["Type","Breed1","Color1","Vaccinated","Health"]}
        card.update({k:int(band[k].median()) for k in ["Age","PhotoAmt","Fee"]})
        card["cohort"] = len(band)
        cards.append(card)
    return cards
