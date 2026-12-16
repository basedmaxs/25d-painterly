"""
Pengunduh Aset CC0 Universal dari Poly Haven Public API (v5 — Multi-Episode `assets.json`):
Membaca `<episode>/assets.json` lalu otomatis mengunduh:
  1. Tekstur PBR (`textures`): Diffuse + ARM/Roughness + Normal OpenGL + Displacement -> `<ep>/.cache/textures/<slot>/`
  2. Langit HDRI (`hdri`): `.hdr` 2K/1K -> `<ep>/.cache/hdri/<filename>`
  3. Model 3D (`models`): `.gltf` + `.bin` + tekstur terkait dari Poly Haven Models API -> `<ep>/.cache/models/<slot>/`
"""
import os
import json
import argparse
import urllib.request

API_BASE = "https://api.polyhaven.com"
USER_AGENT = "Diorama25DUniversalEngine/5.0 (GitHubActions; CC0 Asset Fetcher)"
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".exr", ".hdr")
MODEL_EXTS = (".glb", ".gltf")


def _http_get_json(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_file(url, dest_path, timeout=45):
    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    tmp_path = dest_path + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp_path, "wb") as out:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            out.write(chunk)
    if os.path.getsize(tmp_path) < 128:
        os.remove(tmp_path)
        raise RuntimeError(f"File terlalu kecil (<128B): {url}")
    os.replace(tmp_path, dest_path)


def _dir_has_ext(folder_path, exts):
    if not os.path.isdir(folder_path):
        return False
    for fn in os.listdir(folder_path):
        if fn.lower().endswith(exts) and not fn.startswith("."):
            return True
    return False


def pick_best_asset_id(catalog, preferred_ids=None, keywords=None):
    preferred_ids = preferred_ids or []
    keywords = keywords or []
    for pid in preferred_ids:
        if pid in catalog:
            return pid

    best_id = None
    best_score = -1.0
    for aid, meta in catalog.items():
        haystack = " ".join([
            aid.lower(),
            str(meta.get("name", "")).lower(),
            " ".join(str(c).lower() for c in meta.get("categories", [])),
            " ".join(str(t).lower() for t in meta.get("tags", [])),
        ])
        hits = sum(1 for kw in keywords if kw.lower() in haystack)
        if hits == 0:
            continue
        dl = float(meta.get("download_count", 0))
        score = hits * 1000000.0 + dl
        if score > best_score:
            best_score = score
            best_id = aid
    return best_id


def _extract_map_url(files_json, map_keys, res="1k", preferred_exts=("jpg", "png")):
    for mkey in map_keys:
        node = files_json.get(mkey)
        if not isinstance(node, dict):
            continue
        for try_res in (res, "1k", "2k"):
            rnode = node.get(try_res)
            if not isinstance(rnode, dict):
                continue
            for ext in preferred_exts:
                enode = rnode.get(ext)
                if isinstance(enode, dict) and enode.get("url"):
                    return enode["url"], mkey, ext
    return None, None, None


def download_texture_slot(slot_name, asset_id, target_dir, res="1k"):
    files_json = _http_get_json(f"{API_BASE}/files/{asset_id}")
    os.makedirs(target_dir, exist_ok=True)

    diff_url, _, diff_ext = _extract_map_url(files_json, ("Diffuse", "diff", "albedo", "Color"), res, ("jpg", "png"))
    if not diff_url:
        raise RuntimeError(f"Tidak menemukan peta Diffuse untuk '{asset_id}'")
    _download_file(diff_url, os.path.join(target_dir, f"{asset_id}_diff_{res}.{diff_ext}"))
    downloaded = ["diff"]

    arm_url, _, arm_ext = _extract_map_url(files_json, ("arm", "ARM"), res, ("jpg", "png"))
    if arm_url:
        _download_file(arm_url, os.path.join(target_dir, f"{asset_id}_arm_{res}.{arm_ext}"))
        downloaded.append("arm")
    else:
        r_url, _, r_ext = _extract_map_url(files_json, ("Rough", "roughness"), res, ("jpg", "png"))
        if r_url:
            _download_file(r_url, os.path.join(target_dir, f"{asset_id}_rough_{res}.{r_ext}"))
            downloaded.append("rough")
        ao_url, _, ao_ext = _extract_map_url(files_json, ("AO", "ao"), res, ("jpg", "png"))
        if ao_url:
            _download_file(ao_url, os.path.join(target_dir, f"{asset_id}_ao_{res}.{ao_ext}"))
            downloaded.append("ao")

    nor_url, _, nor_ext = _extract_map_url(files_json, ("nor_gl", "Normal"), res, ("jpg", "png"))
    if nor_url:
        _download_file(nor_url, os.path.join(target_dir, f"{asset_id}_nor_gl_{res}.{nor_ext}"))
        downloaded.append("nor_gl")

    disp_url, _, disp_ext = _extract_map_url(files_json, ("Displacement", "disp"), res, ("png", "jpg"))
    if disp_url:
        _download_file(disp_url, os.path.join(target_dir, f"{asset_id}_disp_{res}.{disp_ext}"))
        downloaded.append("disp")

    print(f"[POLYHAVEN][TEX] '{slot_name}' <- '{asset_id}' ({res}) OK: {', '.join(downloaded)}", flush=True)


def download_hdri_slot(asset_id, dest_path, res="2k"):
    files_json = _http_get_json(f"{API_BASE}/files/{asset_id}")
    hdri_node = files_json.get("hdri", {})
    url = None
    used_res = res
    for try_res in (res, "2k", "1k"):
        rnode = hdri_node.get(try_res, {})
        if isinstance(rnode, dict):
            hnode = rnode.get("hdr") or rnode.get("exr")
            if isinstance(hnode, dict) and hnode.get("url"):
                url = hnode["url"]
                used_res = try_res
                break
    if not url:
        raise RuntimeError(f"URL HDRI tidak ditemukan untuk '{asset_id}'")
    _download_file(url, dest_path)
    sz_mb = os.path.getsize(dest_path) / (1024 * 1024)
    print(f"[POLYHAVEN][HDRI] <- '{asset_id}' ({used_res}, {sz_mb:.2f} MB) -> {os.path.basename(dest_path)}", flush=True)


def download_model_slot(slot_name, asset_id, target_dir, res="1k"):
    files_json = _http_get_json(f"{API_BASE}/files/{asset_id}")
    gltf_root = files_json.get("gltf", {})
    chosen = None
    used_res = res
    for try_res in (res, "1k", "2k"):
        rnode = gltf_root.get(try_res, {})
        if isinstance(rnode, dict):
            gnode = rnode.get("gltf")
            if isinstance(gnode, dict) and gnode.get("url"):
                chosen = gnode
                used_res = try_res
                break
    if not chosen:
        raise RuntimeError(f"Format gltf tidak tersedia untuk model '{asset_id}'")

    os.makedirs(target_dir, exist_ok=True)
    main_name = os.path.basename(chosen["url"].split("?")[0])
    if not main_name.endswith(".gltf"):
        main_name = f"{asset_id}.gltf"
    _download_file(chosen["url"], os.path.join(target_dir, main_name))

    inc = chosen.get("include", {})
    inc_count = 0
    if isinstance(inc, dict):
        for rel_path, meta in inc.items():
            if isinstance(meta, dict) and meta.get("url"):
                safe_rel = os.path.normpath(rel_path).lstrip(os.sep)
                if safe_rel.startswith(".."):
                    continue
                _download_file(meta["url"], os.path.join(target_dir, safe_rel))
                inc_count += 1

    print(
        f"[POLYHAVEN][MODEL] '{slot_name}' <- '{asset_id}' ({used_res}, {main_name} + {inc_count} files) OK",
        flush=True,
    )


def fetch_for_episode(episode_dir, resolution="1k", hdri_res="2k", force=False):
    ep = os.path.abspath(episode_dir)
    cfg_path = os.path.join(ep, "assets.json")
    if not os.path.exists(cfg_path):
        print(f"[POLYHAVEN] Tidak ada {cfg_path}, melewati unduhan Poly Haven.", flush=True)
        return

    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    cache_dir = os.path.join(ep, ".cache")
    tex_cfg = cfg.get("textures", {})
    hdri_cfg = cfg.get("hdri")
    models_cfg = cfg.get("models", {})

    # 1. Tekstur PBR
    need_tex = []
    for slot, spec in tex_cfg.items():
        if not spec.get("polyhaven", True):
            continue
        custom_slot = os.path.join(ep, "custom_textures", slot)
        cache_slot = os.path.join(cache_dir, "textures", slot)
        if _dir_has_ext(custom_slot, IMAGE_EXTS):
            print(f"[POLYHAVEN][TEX] '{slot}' memakai custom_textures/ user, skip unduh.", flush=True)
            continue
        if force or not _dir_has_ext(cache_slot, IMAGE_EXTS):
            need_tex.append((slot, spec, cache_slot))

    if need_tex:
        try:
            print("[POLYHAVEN] Memuat katalog tekstur CC0...", flush=True)
            tex_catalog = _http_get_json(f"{API_BASE}/assets?t=textures")
            for slot, spec, cache_slot in need_tex:
                aid = pick_best_asset_id(tex_catalog, spec.get("preferred_ids"), spec.get("keywords"))
                if not aid:
                    print(f"[POLYHAVEN][WARN] Tidak menemukan tekstur cocok untuk '{slot}'.", flush=True)
                    continue
                try:
                    download_texture_slot(slot, aid, cache_slot, res=spec.get("res", resolution))
                except Exception as exc:
                    print(f"[POLYHAVEN][WARN] Gagal unduh tekstur '{slot}' ({aid}): {exc}", flush=True)
        except Exception as exc:
            print(f"[POLYHAVEN][WARN] Gagal mengakses katalog tekstur Poly Haven: {exc}", flush=True)

    # 2. Langit HDRI
    if isinstance(hdri_cfg, dict) and hdri_cfg.get("polyhaven", True):
        custom_hdri = os.path.join(ep, "custom_hdri")
        cache_hdri = os.path.join(cache_dir, "hdri")
        if _dir_has_ext(custom_hdri, (".hdr", ".exr")):
            print("[POLYHAVEN][HDRI] Memakai custom_hdri/ user, skip unduh.", flush=True)
        elif force or not _dir_has_ext(cache_hdri, (".hdr", ".exr")):
            try:
                print("[POLYHAVEN] Memuat katalog HDRI CC0...", flush=True)
                hdri_catalog = _http_get_json(f"{API_BASE}/assets?t=hdris")
                aid = pick_best_asset_id(hdri_catalog, hdri_cfg.get("preferred_ids"), hdri_cfg.get("keywords"))
                if aid:
                    fname = hdri_cfg.get("filename", "sky.hdr")
                    download_hdri_slot(aid, os.path.join(cache_hdri, fname), res=hdri_cfg.get("res", hdri_res))
            except Exception as exc:
                print(f"[POLYHAVEN][WARN] Gagal mengunduh HDRI (fallback ke Nishita Sky): {exc}", flush=True)

    # 3. Model 3D (.gltf) dari Poly Haven Models API
    need_models = []
    for slot, spec in models_cfg.items():
        if not spec.get("polyhaven", False):
            continue
        has_custom = (
            os.path.exists(os.path.join(ep, "custom_models", f"{slot}.glb"))
            or os.path.exists(os.path.join(ep, "custom_models", f"{slot}.gltf"))
            or _dir_has_ext(os.path.join(ep, "custom_models", slot), MODEL_EXTS)
        )
        cache_slot = os.path.join(cache_dir, "models", slot)
        if has_custom:
            print(f"[POLYHAVEN][MODEL] '{slot}' memakai custom_models/ user, skip unduh.", flush=True)
            continue
        if force or not _dir_has_ext(cache_slot, MODEL_EXTS):
            need_models.append((slot, spec, cache_slot))

    if need_models:
        try:
            print("[POLYHAVEN] Memuat katalog model 3D CC0...", flush=True)
            mod_catalog = _http_get_json(f"{API_BASE}/assets?t=models")
            for slot, spec, cache_slot in need_models:
                aid = pick_best_asset_id(mod_catalog, spec.get("preferred_ids"), spec.get("keywords"))
                if not aid:
                    print(f"[POLYHAVEN][WARN] Tidak menemukan model 3D cocok untuk '{slot}'.", flush=True)
                    continue
                try:
                    download_model_slot(slot, aid, cache_slot, res=spec.get("res", resolution))
                except Exception as exc:
                    print(f"[POLYHAVEN][WARN] Gagal unduh model '{slot}' ({aid}): {exc}", flush=True)
        except Exception as exc:
            print(f"[POLYHAVEN][WARN] Gagal mengakses katalog model Poly Haven: {exc}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Universal Poly Haven CC0 Asset Fetcher (v5)")
    parser.add_argument("--episode", required=True, help="Path folder episode (berisi assets.json)")
    parser.add_argument("--res", default="1k", choices=["1k", "2k"])
    parser.add_argument("--hdri-res", default="2k", choices=["1k", "2k"])
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    fetch_for_episode(args.episode, resolution=args.res, hdri_res=args.hdri_res, force=args.force)
