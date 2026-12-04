"""Train the AgroMind leaf-disease classifier on a CPU (no GPU needed).

Same data, split, transforms, model and export as notebooks/01_disease_detection.ipynb, made practical on a
laptop: the frozen early layers of MobileNetV3-Large run once per image (two augmented views for training) and
their outputs are cached on disk; the last three blocks and the classifier are then fine-tuned on that cache.

    python tools/train_disease_cpu.py --data datasets/PlantVillage-Dataset/raw/color --out ../backend/model_artifacts/disease

Writes disease_model.onnx, class_names.json, metadata.json and evaluation.json to --out, and prints the SHA-256
to add to backend/model_artifacts/trusted_models.json after reviewing the metrics.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import re
import time

import numpy as np
import torch
from PIL import Image
from sklearn.metrics import classification_report, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

SEED = 42
SIZE = 224
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]
CROPS = ("Corn_(maize)", "Potato", "Tomato")
SPLIT_AT = 14  # features[:14] frozen and cached; features[14:] + classifier trained

TRAIN_TF = transforms.Compose([
    transforms.RandomResizedCrop(SIZE, scale=(0.6, 1)), transforms.RandomHorizontalFlip(),
    transforms.ColorJitter(0.3, 0.3, 0.3, 0.05), transforms.RandomRotation(20),
    transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
# Inference must match backend/app/services/disease.py: PIL bilinear resize to 224x224 (no crop), ImageNet normalisation.
EVAL_TF = transforms.Compose([transforms.Resize((SIZE, SIZE), interpolation=transforms.InterpolationMode.BILINEAR),
                              transforms.ToTensor(), transforms.Normalize(MEAN, STD)])


def leaf_group(cls: str, path: pathlib.Path) -> str:
    """PlantVillage files are '<uuid>___<source image id>.JPG'; the uuid is unique per file, so photos derived from
    the same source image are grouped by the part after '___' (copies such as ' (1)' or '_new30degFlipLR' removed)."""
    stem = path.stem
    src = stem.split("___", 1)[1] if "___" in stem else stem
    src = re.sub(r"(\s*\(\d+\))|(_new\d+deg\w*)|(_final_masked)|(\s*copy)", "", src, flags=re.I).strip().lower()
    return f"{cls}/{src}"


class Files(Dataset):
    def __init__(self, paths, labels, tf):
        self.paths, self.labels, self.tf = paths, labels, tf

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        return self.tf(Image.open(self.paths[i]).convert("RGB")), int(self.labels[i])


def build_model(n_classes: int) -> nn.Module:
    m = models.mobilenet_v3_large(weights=models.MobileNet_V3_Large_Weights.IMAGENET1K_V2)
    m.classifier[3] = nn.Linear(m.classifier[3].in_features, n_classes)
    return m


class Tail(nn.Module):
    """features[SPLIT_AT:] + pooling + classifier of a MobileNetV3."""

    def __init__(self, m: nn.Module):
        super().__init__()
        self.blocks, self.pool, self.classifier = m.features[SPLIT_AT:], m.avgpool, m.classifier

    def forward(self, x):
        return self.classifier(torch.flatten(self.pool(self.blocks(x)), 1))


@torch.no_grad()
def cache(stem: nn.Module, paths, labels, tf, file: pathlib.Path, views: int = 1, batch: int = 64, workers: int = 3):
    """Run the frozen stem over every image (and `views` augmented copies) into an on-disk float16 memmap."""
    stem.eval()
    probe = stem(torch.zeros(1, 3, SIZE, SIZE))
    shape = (len(paths) * views, *probe.shape[1:])
    if file.exists() and file.stat().st_size == int(np.prod(shape)) * 2:
        print(f"  reusing {file.name} {shape}")
        return np.memmap(file, np.float16, "r", shape=shape), np.tile(np.asarray(labels), views)
    mm = np.memmap(file, np.float16, "w+", shape=shape)
    t0, done = time.time(), 0
    for v in range(views):
        dl = DataLoader(Files(paths, labels, tf), batch_size=batch, shuffle=False, num_workers=workers,
                        persistent_workers=False)
        off = v * len(paths)
        for x, _ in dl:
            out = stem(x).numpy().astype(np.float16)
            mm[off:off + len(out)] = out
            off += len(out)
            done += len(out)
            if done % (batch * 20) < batch:
                rate = done / (time.time() - t0)
                print(f"  {file.name}: {done}/{shape[0]} images, {rate:.0f}/s, ~{(shape[0] - done) / rate / 60:.1f} min left", flush=True)
    mm.flush()
    return np.memmap(file, np.float16, "r", shape=shape), np.tile(np.asarray(labels), views)


def batches(x, y, size, shuffle, rng=None):
    idx = rng.permutation(len(x)) if shuffle else np.arange(len(x))
    for i in range(0, len(idx), size):
        j = np.sort(idx[i:i + size])
        yield torch.from_numpy(np.asarray(x[j], dtype=np.float32)), torch.from_numpy(np.asarray(y[j], dtype=np.int64))


@torch.no_grad()
def predict(tail, x):
    tail.eval()
    return torch.cat([tail(xb).softmax(1) for xb, _ in batches(x, np.zeros(len(x)), 256, False)]).numpy()


def train(tail, params, xtr, ytr, xva, yva, epochs, lr, label, frozen_bn=False):
    opt = torch.optim.AdamW(params, lr=lr, weight_decay=1e-4)
    steps = epochs * int(np.ceil(len(xtr) / 128))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps, pct_start=0.15)
    rng = np.random.default_rng(SEED)
    best, state = -1.0, None
    for ep in range(epochs):
        tail.eval() if frozen_bn else tail.train()  # frozen layers keep their ImageNet BatchNorm statistics
        t0 = time.time()
        for xb, yb in batches(xtr, ytr, 128, True, rng):
            opt.zero_grad()
            nn.functional.cross_entropy(tail(xb), yb, label_smoothing=0.05).backward()
            opt.step()
            sched.step()
        acc = float((predict(tail, xva).argmax(1) == yva).mean())
        print(f"  {label} epoch {ep + 1}/{epochs}: val accuracy {acc:.4f} ({time.time() - t0:.0f}s)", flush=True)
        if acc > best:
            best, state = acc, {k: v.clone() for k, v in tail.state_dict().items()}
    tail.load_state_dict(state)
    return best


def metrics(y, p):
    yh = p.argmax(1)
    return {"accuracy": float((yh == y).mean()), "macro_f1": f1_score(y, yh, average="macro"),
            "weighted_f1": f1_score(y, yh, average="weighted"),
            "macro_precision": precision_score(y, yh, average="macro"), "macro_recall": recall_score(y, yh, average="macro")}


def sha256(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--work", default="datasets/disease_cache")
    ap.add_argument("--views", type=int, default=2)
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    torch.manual_seed(SEED)
    np.random.seed(SEED)
    torch.set_num_threads(a.threads)
    root, out, work = pathlib.Path(a.data), pathlib.Path(a.out), pathlib.Path(a.work)
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)

    classes = [d.name for d in sorted(root.iterdir()) if d.is_dir() and d.name.split("___")[0] in CROPS]
    files, labels, groups = [], [], []
    for ci, k in enumerate(classes):
        for p in sorted((root / k).iterdir()):
            if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
                files.append(str(p)); labels.append(ci); groups.append(leaf_group(k, p))
    files, labels, groups = np.array(files), np.array(labels), np.array(groups)
    print(f"{len(classes)} classes, {len(files)} images, {len(set(groups))} source-image groups")
    for ci, k in enumerate(classes):
        print(f"  {k}: {(labels == ci).sum()}")

    gss = GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=SEED)
    trval, te = next(gss.split(files, labels, groups))
    tr, va = next(GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=SEED).split(files[trval], labels[trval], groups[trval]))
    tr, va = trval[tr], trval[va]
    assert not set(groups[tr]) & set(groups[te]) and not set(groups[va]) & set(groups[te])
    print(f"split: train {len(tr)}, validation {len(va)}, test {len(te)} (grouped by source image)")

    model = build_model(len(classes))
    stem = model.features[:SPLIT_AT]
    for p in stem.parameters():
        p.requires_grad = False
    print("caching frozen-stem outputs ...")
    xtr, ytr = cache(stem, files[tr], labels[tr], TRAIN_TF, work / f"train_v{a.views}.f16", views=a.views)
    xva, yva = cache(stem, files[va], labels[va], EVAL_TF, work / "val.f16")
    xte, yte = cache(stem, files[te], labels[te], EVAL_TF, work / "test.f16")

    # Baseline: everything frozen except the final linear layer.
    base = Tail(build_model(len(classes)))
    for p in base.parameters():
        p.requires_grad = False
    for p in base.classifier[3].parameters():
        p.requires_grad = True
    print("baseline (linear head on frozen features):")
    train(base, list(base.classifier[3].parameters()), xtr, ytr, xva, yva, max(3, a.epochs // 3), 2e-3, "baseline", frozen_bn=True)
    base_metrics = metrics(yte, predict(base, xte))

    # Candidate: last blocks + classifier fine-tuned.
    tail = Tail(model)
    print("candidate (last blocks + classifier fine-tuned):")
    train(tail, [p for p in tail.parameters() if p.requires_grad], xtr, ytr, xva, yva, a.epochs, 1e-3, "candidate")
    pte = predict(tail, xte)
    cand_metrics = metrics(yte, pte)
    report = classification_report(yte, pte.argmax(1), target_names=classes, digits=3, output_dict=True)
    print(classification_report(yte, pte.argmax(1), target_names=classes, digits=3))
    print("baseline test:", {k: round(v, 4) for k, v in base_metrics.items()})
    print("candidate test:", {k: round(v, 4) for k, v in cand_metrics.items()})

    # Export the whole network (stem + trained tail) to ONNX.
    model.eval()
    onnx_path = out / "disease_model.onnx"
    torch.onnx.export(model, torch.randn(1, 3, SIZE, SIZE), onnx_path, input_names=["input"], output_names=["logits"],
                      dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}}, opset_version=17, dynamo=False)

    # Parity check: onnxruntime on the exported file versus the PyTorch model, on test images.
    import onnxruntime as ort
    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    with torch.no_grad():
        xb = torch.stack([EVAL_TF(Image.open(f).convert("RGB")) for f in files[te[:32]]])
        diff = float(np.abs(sess.run(None, {"input": xb.numpy()})[0] - model(xb).numpy()).max())
    print(f"ONNX vs PyTorch max logit difference: {diff:.2e}")
    assert diff < 1e-2, "exported model does not match PyTorch"

    created = datetime.datetime.now(datetime.UTC)
    meta = {
        "model_name": "AgroMind leaf disease classifier (MobileNetV3-Large)",
        "version": "disease-mnv3-" + created.strftime("%Y%m%d"),
        "framework": "onnx", "artifact": "disease_model.onnx", "sha256": sha256(onnx_path),
        "classes": classes, "input_size": SIZE, "normalization": "imagenet", "layout": "NCHW", "outputs_logits": True,
        "training_dataset": "PlantVillage (spMohanty/PlantVillage-Dataset raw/color), maize/potato/tomato classes; "
                            "train/validation/test split grouped by source image",
        "training": {"script": "ml-training/tools/train_disease_cpu.py", "frozen_layers": f"features[:{SPLIT_AT}]",
                     "augmented_views": a.views, "epochs": a.epochs, "seed": SEED,
                     "split_sizes": {"train": int(len(tr)), "validation": int(len(va)), "test": int(len(te))}},
        "metrics": {k: round(v, 4) for k, v in cand_metrics.items()},
        "baseline_metrics": {k: round(v, 4) for k, v in base_metrics.items()},
        "limitations": "Trained and tested on PlantVillage lab photos (single leaves, plain backgrounds). Accuracy on "
                       "field photos is not established and will be lower. Beans are not supported.",
        "created_at": created.isoformat(),
    }
    (out / "metadata.json").write_text(json.dumps(meta, indent=2))
    (out / "class_names.json").write_text(json.dumps(classes, indent=1))
    (work / "test_files.json").write_text(json.dumps([[files[i], int(labels[i])] for i in te]))
    (out / "evaluation.json").write_text(json.dumps({"test_report": report, "baseline": base_metrics,
                                                     "candidate": cand_metrics}, indent=2, default=float))
    print(f"\nwrote {onnx_path} ({onnx_path.stat().st_size / 1e6:.1f} MB)\nsha256 {meta['sha256']}")


if __name__ == "__main__":
    main()
