"""Train the Phase 5 transformer heads against the frozen purchase spans."""
import hashlib
import json
import os
import platform
from pathlib import Path

import numpy as np
import torch
import transformers
from huggingface_hub import model_info
from sklearn.metrics import f1_score, recall_score
from transformers import AutoModel, AutoTokenizer

MODELS = {
    "distil": "distilbert/distilbert-base-multilingual-cased",
    "xlm": "FacebookAI/xlm-roberta-base",
}
SEED = 525
MAX_LENGTH = 64
BATCH_SIZE = 16
EPOCHS = 2


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def inputs(root):
    hashes = read(root / "sha256.json")
    for name in ("train.json", "validation.json", "pilot_predictions.json"):
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f"Checksum mismatch for {name}")
    train, validation, pilot = (
        read(root / name) for name in ("train.json", "validation.json", "pilot_predictions.json")
    )
    labels = sorted({row[1] for row in train})
    if (
        len(train) != 10000 or len(validation) != 2100 or len(labels) != 7
        or labels != pilot["labels"]
        or [(item["index"], item["row"]) for item in pilot["rows"]]
        != list(enumerate(validation))
    ):
        raise ValueError("Frozen split or pilot alignment mismatch")
    return train, validation, pilot, labels, hashes


def train_model(key, bundle, output):
    if not torch.cuda.is_available():
        raise RuntimeError("Select a CUDA GPU runtime.")
    train, validation, _, labels, hashes = bundle
    folder = output / key
    folder.mkdir(parents=True, exist_ok=True)
    config_file = folder / "config.json"
    repository = MODELS[key]
    revision = read(config_file)["revision"] if config_file.exists() else model_info(repository).sha
    tokenizer = AutoTokenizer.from_pretrained(repository, revision=revision, use_fast=True)
    config = {
        "repository": repository, "revision": revision, "seed": SEED,
        "epochs": EPOCHS, "batch_size": BATCH_SIZE, "labels": labels, "inputs": hashes,
        "block_lr": 2e-5, "head_lr": 0.001, "clip_norm": 1.0,
        "pooling": "attention-masked mean", "precision": "fp32",
        "tokenizer": {
            "class": type(tokenizer).__name__, "max_length": MAX_LENGTH,
            "padding": "longest", "truncation": True, "return_token_type_ids": False,
            "add_special_tokens": True, "padding_side": tokenizer.padding_side,
            "truncation_side": tokenizer.truncation_side,
        },
        "versions": {"python": platform.python_version(), "torch": str(torch.__version__),
                     "transformers": transformers.__version__, "cuda": torch.version.cuda},
        "gpu": torch.cuda.get_device_name(),
    }
    if config_file.exists() and read(config_file) != config:
        raise ValueError(f"Run configuration changed. Use a new output directory for {key}.")
    write(config_file, config)

    torch.manual_seed(SEED)
    backbone = AutoModel.from_pretrained(repository, revision=revision, use_safetensors=True).cuda()
    backbone.requires_grad_(False)
    layers = backbone.transformer.layer if key == "distil" else backbone.encoder.layer
    block = layers[-1].requires_grad_(True)
    head = torch.nn.Linear(backbone.config.hidden_size, len(labels)).cuda()
    parameters = list(block.parameters()) + list(head.parameters())
    optimizer = torch.optim.AdamW([
        {"params": block.parameters(), "lr": config["block_lr"]},
        {"params": head.parameters(), "lr": config["head_lr"]},
    ])
    targets = torch.tensor([labels.index(row[1]) for row in train], device="cuda")

    def logits(rows):
        batch = tokenizer([row[0] for row in rows], padding=True, truncation=True,
                          max_length=MAX_LENGTH, return_token_type_ids=False, return_tensors="pt")
        batch = batch.to("cuda")
        hidden = backbone(**batch).last_hidden_state
        mask = batch["attention_mask"].unsqueeze(-1)
        return head((hidden * mask).sum(1) / mask.sum(1))

    latest = folder / "latest.json"
    start = 0
    if latest.exists():
        state = torch.load(folder / f"epoch_{read(latest)}.pt", map_location="cpu", weights_only=True)
        block.load_state_dict(state["block"])
        head.load_state_dict(state["head"])
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["cpu_rng"])
        torch.cuda.set_rng_state(state["cuda_rng"])
        start = state["epoch"]
        del state

    for epoch in range(start + 1, EPOCHS + 1):
        backbone.eval()
        block.train()
        head.train()
        order = np.random.default_rng(SEED + epoch - 1).permutation(len(train))
        for step, offset in enumerate(range(0, len(train), BATCH_SIZE), 1):
            indices = order[offset:offset + BATCH_SIZE]
            optimizer.zero_grad(set_to_none=True)
            loss = torch.nn.functional.cross_entropy(
                logits([train[i] for i in indices]), targets[indices.tolist()]
            )
            loss.backward()
            torch.nn.utils.clip_grad_norm_(parameters, config["clip_norm"])
            optimizer.step()
            if step % 100 == 0:
                print(key, epoch, step, float(loss.detach()), flush=True)
        backbone.eval()
        head.eval()
        with torch.inference_mode():
            probabilities = torch.cat([
                logits(validation[i:i + BATCH_SIZE]).softmax(1).cpu()
                for i in range(0, len(validation), BATCH_SIZE)
            ])
        write(folder / f"epoch_{epoch}_predictions.json", {
            "labels": labels,
            "rows": [
                {"index": i, "row": row, "probabilities": probs}
                for i, (row, probs) in enumerate(zip(validation, probabilities.tolist()))
            ],
        })
        state = {
            "epoch": epoch, "block": block.state_dict(), "head": head.state_dict(),
            "optimizer": optimizer.state_dict(), "cpu_rng": torch.get_rng_state(),
            "cuda_rng": torch.cuda.get_rng_state(),
        }
        temporary = folder / "checkpoint.tmp"
        torch.save(state, temporary)
        os.replace(temporary, folder / f"epoch_{epoch}.pt")
        # The epoch file is also the resumable checkpoint. Use a small atomic pointer.
        write(folder / "latest.json", epoch)


def metrics(predictions, validation, labels):
    if predictions["labels"] != labels or [
        (item["index"], item["row"]) for item in predictions["rows"]
    ] != list(enumerate(validation)):
        raise ValueError("Prediction file does not match frozen validation rows.")
    predicted = np.asarray(labels)[np.asarray([
        item["probabilities"] for item in predictions["rows"]
    ]).argmax(axis=1)]
    truth = np.asarray([row[1] for row in validation])
    languages = np.asarray([row[2] for row in validation])
    scores = {"overall": f1_score(truth, predicted, labels=labels, average="macro", zero_division=0)}
    for language in ("arabic", "mixed", "english"):
        mask = languages == language
        scores[language] = f1_score(truth[mask], predicted[mask], labels=labels,
                                    average="macro", zero_division=0)
    scores["recall"] = dict(zip(labels, recall_score(truth, predicted, labels=labels, zero_division=0)))
    return scores, predicted


def compare(bundle, output):
    _, validation, pilot, labels, _ = bundle
    pilot_scores, pilot_labels = metrics(pilot, validation, labels)
    comparison = {"pilot": pilot_scores}
    for key in MODELS:
        folder = output / key
        if not (folder / "latest.json").exists() or read(folder / "latest.json") != EPOCHS:
            continue
        epochs = {
            epoch: metrics(read(folder / f"epoch_{epoch}_predictions.json"), validation, labels)
            for epoch in range(1, EPOCHS + 1)
        }
        selected = max(epochs, key=lambda epoch: epochs[epoch][0]["overall"])
        scores, predicted = epochs[selected]
        examples = {"fixes": [], "breaks": []}
        for i, row in enumerate(validation):
            if predicted[i] == row[1] and pilot_labels[i] != row[1]:
                examples["fixes"].append({"index": i, "row": row, "pilot": pilot_labels[i]})
            if pilot_labels[i] == row[1] and predicted[i] != row[1]:
                examples["breaks"].append({"index": i, "row": row, "model": predicted[i]})
        comparison[key] = {
            "selected_epoch": selected, "scores": scores,
            "epochs": {epoch: result[0] for epoch, result in epochs.items()},
            "examples": {name: items[:10] for name, items in examples.items()},
            "changed_counts": {name: len(items) for name, items in examples.items()},
        }
    write(output / "comparison.json", comparison)
    return comparison

