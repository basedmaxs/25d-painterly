"""
Pengunduh Aset 3D Otomatis dari Hugging Face Datasets (v6 — Siap `lipeize/graspnet-infinite-objects`):
- Menggunakan Hugging Face Hub REST API (tanpa pip install huggingface_hub).
- Mendukung .glb, .gltf, .obj (+ .mtl & tekstur), .ply, .fbx, .stl, dan arsip .zip/.tar.gz.
- Mendukung HF_TOKEN opsional & mode `--list` untuk inspeksi isi dataset langsung di log GitHub Actions.
"""
import os
import json
import zipfile
import tarfile
import argparse
import urllib.request
import urllib.parse

HF_API_BASE = "https://huggingface.co/api/datasets"
HF_RAW_BASE = "https://huggingface.co/datasets"
USER_AGENT = "Diorama25DUniversalEngine/6.0 (GitHubActions; HF 3D Asset Fetcher)"

MODEL_EXTS = (".glb", ".gltf", ".obj", ".ply", ".fbx", ".stl")
ARCHIVE_EXTS = (".zip", ".tar.gz", ".tgz", ".tar")
SIDECAR_EXTS = (".mtl", ".bin", ".png", ".jpg", ".jpeg", ".webp", ".tga", ".bmp")


def _hf_headers():
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    tok = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    if tok:
        h["Authorization"] = f"Bearer {tok.strip()}"
    return h


def _http_get_json(url, timeout=30):
    req = urllib.request.Request(url, headers=_hf_headers())
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_file(url, dest_path, timeout=90):
    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    tmp_path = dest_path + ".part"
    req = urllib.request.Request(url, headers=_hf_headers())
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp_path, "wb") as out:
        while True:
            chunk = resp.read(131072)
            if not chunk:
                break
            out.write(chunk)
    if os.path.getsize(tmp_path) < 32:
        os.remove(tmp_path)
        raise RuntimeError(f"Ukuran file terlalu kecil (<32B): {url}")
    os.replace(tmp_path, dest_path)


def list_dataset_files(repo_id, revision="main"):
    url = f"{HF_API_BASE}/{repo_id}/tree/{revision}?recursive=true&expand=false"
    entries = []
    try:
        data = _http_get_json(url)
        if isinstance(data, list):
            for item in data:
                if item.get("type") == "file" and item.get("path"):
                    entries.append({"path": item["path"], "size": int(item.get("size", 0) or 0)})
    except Exception as exc:
        print(f"[HF][WARN] Gagal memuat tree rekursif '{repo_id}': {exc}", flush=True)
        try:
            root_data = _http_get_json(f"{HF_API_BASE}/{repo_id}/tree/{revision}")
            if isinstance(root_data, list):
                for item in root_data:
                    if item.get("type") == "file" and item.get("path"):
                        entries.append({"path": item["path"], "size": int(item.get("size", 0) or 0)})
        except Exception as exc2:
            print(f"[HF][WARN] Fallback tree root gagal: {exc2}", flush=True)
    return entries


def _resolve_url(repo_id, file_path, revision="main"):
    encoded = "/".join(urllib.parse.quote(seg, safe="") for seg in file_path.split("/"))
    return f"{HF_RAW_BASE}/{repo_id}/resolve/{revision}/{encoded}"


def pick_best_hf_file(entries, exact_path=None, keywords=None, max_size_mb=80.0):
    if exact_path:
        for e in entries:
            if e["path"] == exact_path or e["path"].endswith("/" + exact_path):
                return e
        return {"path": exact_path, "size": 0}

    keywords = [k.lower() for k in (keywords or []) if k]
    max_bytes = int(max_size_mb * 1024 * 1024)
    ext_rank = {".glb": 60, ".gltf": 55, ".obj": 50, ".ply": 40, ".fbx": 35, ".stl": 25}

    best = None
    best_score = -1
    for e in entries:
        p = e["path"]
        low = p.lower()
        sz = e.get("size", 0)
        if sz > max_bytes > 0:
            continue
        is_model = low.endswith(MODEL_EXTS)
        is_archive = low.endswith(ARCHIVE_EXTS)
        if not (is_model or is_archive):
            continue
        hits = sum(1 for kw in keywords if kw in low)
        if keywords and hits == 0:
            continue
        base_ext = os.path.splitext(low)[1]
        score = hits * 1000 + ext_rank.get(base_ext, 10)
        if 0 < sz < 15 * 1024 * 1024:
            score += 5
        if score > best_score:
            best_score = score
            best = e
    return best


def _extract_archive_safe(archive_path, target_dir):
    low = archive_path.lower()
    if low.endswith(".zip"):
        with zipfile.ZipFile(archive_path, "r") as zf:
            for member in zf.infolist():
                if member.is_dir():
                    continue
                safe = os.path.normpath(member.filename).lstrip(os.sep)
                if safe.startswith(".."):
                    continue
                out_f = os.path.join(target_dir, safe)
                os.makedirs(os.path.dirname(out_f), exist_ok=True)
                with zf.open(member) as src, open(out_f, "wb") as dst:
                    dst.write(src.read())
    elif low.endswith((".tar.gz", ".tgz", ".tar")):
        with tarfile.open(archive_path, "r:*") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                safe = os.path.normpath(member.name).lstrip(os.sep)
                if safe.startswith(".."):
                    continue
                out_f = os.path.join(target_dir, safe)
                os.makedirs(os.path.dirname(out_f), exist_ok=True)
                src = tf.extractfile(member)
                if src:
                    with src, open(out_f, "wb") as dst:
                        dst.write(src.read())


def _dir_has_3d_model(folder):
    if not os.path.isdir(folder):
        return False
    for _, _, fns in os.walk(folder):
        for fn in fns:
            if fn.lower().endswith(MODEL_EXTS) and not fn.startswith("."):
                return True
    return False


def download_hf_model_slot(slot_name, repo_id, entries, spec, target_dir):
    rev = spec.get("hf_revision", "main")
    chosen = pick_best_hf_file(
        entries,
        exact_path=spec.get("hf_path"),
        keywords=spec.get("keywords"),
        max_size_mb=float(spec.get("max_size_mb", 80.0)),
    )
    if not chosen:
        print(f"[HF][WARN] Tidak menemukan aset 3D cocok di '{repo_id}' untuk slot '{slot_name}' (keywords={spec.get('keywords')}).", flush=True)
        return False

    fpath = chosen["path"]
    os.makedirs(target_dir, exist_ok=True)
    local_name = os.path.basename(fpath)
    local_dest = os.path.join(target_dir, local_name)
    url = _resolve_url(repo_id, fpath, revision=rev)
    print(f"[HF] Mengunduh '{slot_name}' <- {repo_id}/{fpath} ...", flush=True)
    _download_file(url, local_dest)

    if local_name.lower().endswith(ARCHIVE_EXTS):
        _extract_archive_safe(local_dest, target_dir)
        os.remove(local_dest)
        for root_d, _, fns in os.walk(target_dir):
            for fn in fns:
                if fn.lower().endswith(MODEL_EXTS) and root_d != target_dir:
                    src = os.path.join(root_d, fn)
                    dst = os.path.join(target_dir, fn)
                    if not os.path.exists(dst):
                        os.replace(src, dst)
        print(f"[HF][OK] Slot '{slot_name}' diekstrak dari arsip {local_name}.", flush=True)
        return True

    parent_dir = os.path.dirname(fpath)
    if local_name.lower().endswith((".obj", ".gltf")) and entries:
        sidecars = [
            e["path"] for e in entries
            if os.path.dirname(e["path"]) == parent_dir
            and e["path"] != fpath
            and e["path"].lower().endswith(SIDECAR_EXTS)
            and e.get("size", 0) < 25 * 1024 * 1024
        ]
        for sc in sidecars[:16]:
            sc_dest = os.path.join(target_dir, os.path.basename(sc))
            try:
                _download_file(_resolve_url(repo_id, sc, revision=rev), sc_dest)
            except Exception:
                pass

    sz_kb = os.path.getsize(local_dest) / 1024.0
    print(f"[HF][OK] Slot '{slot_name}' <- {local_name} ({sz_kb:.1f} KB)", flush=True)
    return True


def fetch_hf_for_episode(episode_dir, force=False):
    ep = os.path.abspath(episode_dir)
    cfg_path = os.path.join(ep, "assets.json")
    if not os.path.exists(cfg_path):
        return

    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    models_cfg = cfg.get("models", {})
    cache_models = os.path.join(ep, ".cache", "models")

    by_repo = {}
    for slot, spec in models_cfg.items():
        repo_id = spec.get("hf_dataset")
        if not repo_id:
            continue
        custom_dir = os.path.join(ep, "custom_models")
        has_custom = any(os.path.exists(os.path.join(custom_dir, f"{slot}{ext}")) for ext in MODEL_EXTS) or _dir_has_3d_model(os.path.join(custom_dir, slot))
        if has_custom:
            print(f"[HF] Slot '{slot}' memakai custom_models/ user, skip unduh HF.", flush=True)
            continue
        target_dir = os.path.join(cache_models, slot)
        if not force and _dir_has_3d_model(target_dir):
            print(f"[HF] Slot '{slot}' sudah ada di cache, skip.", flush=True)
            continue
        by_repo.setdefault(repo_id, []).append((slot, spec, target_dir))

    for repo_id, items in by_repo.items():
        print(f"[HF] Memindai daftar file dataset Hugging Face: {repo_id} ...", flush=True)
        entries = list_dataset_files(repo_id)
        print(f"[HF] Ditemukan {len(entries)} file di '{repo_id}'.", flush=True)
        for slot, spec, target_dir in items:
            try:
                download_hf_model_slot(slot, repo_id, entries, spec, target_dir)
            except Exception as exc:
                print(f"[HF][WARN] Gagal mengunduh slot '{slot}' dari '{repo_id}': {exc}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hugging Face 3D Dataset Fetcher (v6)")
    parser.add_argument("--episode", help="Path folder episode (berisi assets.json)")
    parser.add_argument("--list", dest="list_repo", help="Cetak isi file dataset HF")
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if args.list_repo:
        files_found = list_dataset_files(args.list_repo)
        print(f"Dataset '{args.list_repo}' — total {len(files_found)} files (menampilkan maks {args.limit}):")
        for item in files_found[:args.limit]:
            print(f"  {item['path']} ({item['size'] / 1024.0:.1f} KB)")
    elif args.episode:
        fetch_hf_for_episode(args.episode, force=args.force)
