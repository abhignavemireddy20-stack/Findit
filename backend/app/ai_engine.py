import base64
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import httpx
from PIL import Image

from .config import UPLOAD_DIR, get_settings

settings = get_settings()

# Semantic synonym groups so local simulation understands different phrasing
SYNONYM_MAP = {
    "macbook": "laptop",
    "notebook": "laptop",
    "ultrabook": "laptop",
    "chromebook": "laptop",
    "thinkpad": "laptop",
    "pc": "laptop",
    "backpack": "bag",
    "rucksack": "bag",
    "satchel": "bag",
    "briefcase": "bag",
    "sleeve": "bag",
    "tote": "bag",
    "messenger": "bag",
    "handbag": "bag",
    "purse": "bag",
    "duffel": "bag",
    "charcoal": "black",
    "ebony": "black",
    "obsidian": "black",
    "onyx": "black",
    "dark": "black",
    "matte": "matte",
    "navy": "blue",
    "cobalt": "blue",
    "azure": "blue",
    "indigo": "blue",
    "crimson": "red",
    "scarlet": "red",
    "maroon": "red",
    "emerald": "green",
    "olive": "green",
    "tan": "brown",
    "camel": "brown",
    "cognac": "brown",
    "chestnut": "brown",
    "crimson": "red",
    "silver": "gray",
    "grey": "gray",
    "slate": "gray",
    "spacegray": "gray",
    "titanium": "gray",
    "ivory": "white",
    "cream": "white",
    "airpods": "earbuds",
    "earphones": "earbuds",
    "headphones": "earbuds",
    "buds": "earbuds",
    "billfold": "wallet",
    "cardholder": "wallet",
    "leather": "leather",
    "nylon": "nylon",
    "canvas": "canvas",
    "aluminium": "metal",
    "aluminum": "metal",
    "steel": "metal",
    "scuff": "scratch",
    "scuffed": "scratch",
    "scratched": "scratch",
    "ding": "dent",
    "dented": "dent",
    "zip": "zipper",
    "zipped": "zipper",
    "zippers": "zipper",
    "buckle": "clasp",
    "strap": "strap",
    "straps": "strap",
    "keychain": "key",
    "keyring": "key",
    "fob": "key",
    "keys": "key",
    "passport": "document",
    "id": "document",
    "license": "document",
    "card": "document",
    "watch": "watch",
    "smartwatch": "watch",
    "timepiece": "watch",
    "ring": "ring",
    "band": "ring",
    "necklace": "jewelry",
    "bracelet": "jewelry",
    "eyeglasses": "glasses",
    "sunglasses": "glasses",
    "spectacles": "glasses",
    "frames": "glasses",
    "charger": "cable",
    "adapter": "cable",
    "usbc": "usb-c",
    "usb": "usb-c",
}

COLOR_KEYWORDS = {
    "black", "white", "gray", "blue", "red", "green", "brown", "gold", "silver", "pink", "purple", "orange", "yellow", "beige"
}
BRAND_KEYWORDS = {
    "apple", "dell", "lenovo", "hp", "asus", "sony", "samsung", "bose", "samsonite", "targus", "herschel",
    "north face", "fjallraven", "coach", "fossil", "ray-ban", "oakley", "seiko", "casio", "garmin", "nike",
    "logitech", "anker", "tumi", "bellroy", "hydroflask", "yeti"
}
MATERIAL_KEYWORDS = {"leather", "nylon", "canvas", "metal", "plastic", "fabric", "polyester", "silicone", "gold", "silver", "titanium"}

RELATED_CATEGORIES = {
    ("Bags", "Accessories"): 45.0,
    ("Electronics", "Accessories"): 40.0,
    ("Documents", "Accessories"): 35.0,
    ("Jewellery", "Accessories"): 50.0,
    ("Clothing", "Bags"): 30.0,
}

STOPWORDS = {
    "the", "a", "an", "and", "or", "with", "in", "on", "at", "near", "by", "for", "of", "to", "is", "was",
    "my", "i", "it", "this", "that", "has", "have", "had", "very", "some", "there", "inside", "outside",
    "item", "lost", "found", "left", "around", "about", "approx", "approximately"
}


def resolve_image_path(image_url: Optional[str]) -> Optional[Path]:
    if not image_url:
        return None
    if image_url.startswith("/uploads/"):
        rel = image_url[len("/uploads/"):]
        p = UPLOAD_DIR / rel
        if p.exists():
            return p
    return None


def normalize_tokens(text: str) -> list[str]:
    cleaned = re.sub(r"[^a-z0-9\s-]", " ", text.lower())
    raw_tokens = cleaned.split()
    tokens = []
    for tok in raw_tokens:
        if tok in STOPWORDS or len(tok) <= 1:
            continue
        mapped = SYNONYM_MAP.get(tok, tok)
        tokens.append(mapped)
    return tokens


def compute_local_embedding(text: str, dim: int = 128) -> list[float]:
    """Deterministic semantic vector using normalized tokens + character bigrams."""
    vec = [0.0] * dim
    tokens = normalize_tokens(text)
    if not tokens:
        return vec
    for tok in tokens:
        h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[idx] += sign * 1.5
        # Character trigrams for morphological similarity
        for i in range(max(0, len(tok) - 2)):
            tri = tok[i : i + 3]
            th = int(hashlib.md5(tri.encode("utf-8")).hexdigest(), 16)
            vec[th % dim] += (1.0 if ((th >> 4) & 1) == 0 else -1.0) * 0.4
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 5) for v in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return max(-1.0, min(1.0, dot / (na * nb)))


def extract_image_features(image_url: Optional[str], fallback_text: str = "") -> dict[str, Any]:
    path = resolve_image_path(image_url)
    if not path:
        # Infer basic visual signature from text when no image uploaded
        tokens = set(normalize_tokens(fallback_text))
        colors = [c for c in COLOR_KEYWORDS if c in tokens] or ["unknown"]
        return {
            "has_image": False,
            "dominant_colors": colors,
            "histogram": [],
            "ahash": "",
            "brightness": 0.5,
            "aspect_ratio": 1.0,
        }

    try:
        with Image.open(path) as img:
            rgb = img.convert("RGB")
            w, h = rgb.size
            aspect_ratio = round(w / max(1, h), 3)

            # 8x8 perceptual average hash
            small_gray = rgb.resize((8, 8)).convert("L")
            pixels = list(small_gray.getdata())
            avg_px = sum(pixels) / len(pixels)
            ahash = "".join("1" if p >= avg_px else "0" for p in pixels)
            brightness = round(avg_px / 255.0, 3)

            # Quantized 24-bin color histogram (8 bins per RGB channel)
            resized = rgb.resize((64, 64))
            hist = [0.0] * 24
            r_sum = g_sum = b_sum = 0
            px_data = list(resized.getdata())
            n = len(px_data)
            for r, g, b in px_data:
                r_sum += r
                g_sum += g
                b_sum += b
                hist[r // 32] += 1.0
                hist[8 + (g // 32)] += 1.0
                hist[16 + (b // 32)] += 1.0
            norm = math.sqrt(sum(x * x for x in hist)) or 1.0
            hist = [round(x / norm, 4) for x in hist]

            avg_r, avg_g, avg_b = r_sum / n, g_sum / n, b_sum / n
            dom_colors = _classify_rgb_colors(avg_r, avg_g, avg_b, px_data)

            return {
                "has_image": True,
                "dominant_colors": dom_colors,
                "histogram": hist,
                "ahash": ahash,
                "brightness": brightness,
                "aspect_ratio": aspect_ratio,
            }
    except Exception:
        return {
            "has_image": False,
            "dominant_colors": ["unknown"],
            "histogram": [],
            "ahash": "",
            "brightness": 0.5,
            "aspect_ratio": 1.0,
        }


def _classify_rgb_colors(avg_r: float, avg_g: float, avg_b: float, px_data: list[tuple[int, int, int]]) -> list[str]:
    colors = []
    # Check non-background center pixels (skip near-pure white/light studio borders)
    fg = [(r, g, b) for (r, g, b) in px_data if not (r > 235 and g > 235 and b > 235)]
    if fg:
        r = sum(p[0] for p in fg) / len(fg)
        g = sum(p[1] for p in fg) / len(fg)
        b = sum(p[2] for p in fg) / len(fg)
    else:
        r, g, b = avg_r, avg_g, avg_b

    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if lum < 68:
        colors.append("black")
    elif lum > 205 and max(r, g, b) - min(r, g, b) < 25:
        colors.append("white")
    elif max(r, g, b) - min(r, g, b) < 25:
        colors.append("gray")

    if r > g + 35 and r > b + 35:
        colors.append("brown" if lum < 130 and g > 50 else "red")
    elif b > r + 25 and b > g + 15:
        colors.append("blue")
    elif g > r + 20 and g > b + 20:
        colors.append("green")
    elif r > 170 and g > 140 and b < 110:
        colors.append("gold")
    return colors or ["gray"]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


async def _call_gemini_json(prompt: str, image_path: Optional[Path] = None) -> Optional[dict[str, Any]]:
    if not settings.is_gemini_configured:
        return None
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    parts: list[dict[str, Any]] = [{"text": prompt}]
    if image_path and image_path.exists():
        mime = "image/png" if image_path.suffix.lower() == ".png" else "image/jpeg"
        b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
        parts.append({"inline_data": {"mime_type": mime, "data": b64}})

    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    try:
        async with httpx.AsyncClient(timeout=18.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
    except Exception:
        return None


async def _call_gemini_embedding(text: str) -> Optional[list[float]]:
    if not settings.is_gemini_configured:
        return None
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_EMBEDDING_MODEL}:embedContent?key={settings.GEMINI_API_KEY}"
    )
    payload = {
        "model": f"models/{settings.GEMINI_EMBEDDING_MODEL}",
        "content": {"parts": [{"text": text[:2000]}]},
    }
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code != 200:
                return None
            return resp.json()["embedding"]["values"]
    except Exception:
        return None


async def analyze_item_report(
    item_type: str,
    item_name: str,
    category: str,
    description: str,
    extra_features: str,
    image_url: Optional[str],
) -> dict[str, Any]:
    """
    Agent 1 AI capability: Extracts structured attributes, visual features,
    and semantic embedding using Gemini API when configured, or clearly-labelled
    Local Simulation Mode otherwise.
    """
    full_public_text = f"{item_name}. Category: {category}. {description}"
    if item_type == "found":
        full_public_text += f" Visible features: {extra_features}"

    image_features = extract_image_features(image_url, full_public_text)
    image_path = resolve_image_path(image_url)

    ai_mode = "simulation"
    extracted: dict[str, Any] = {}
    summary = ""
    embedding: Optional[list[float]] = None

    if settings.is_gemini_configured:
        prompt = (
            "You are an AI Lost & Found report analyzer. Analyze the item title, category, description, "
            "and attached image (if any). Return JSON with keys: "
            "object_type (string), colors (list of strings), brand (string or null), "
            "material (string or null), shape_size (string), visible_features (list of strings), "
            "summary (1 concise sentence). Do not invent facts.\n\n"
            f"Title: {item_name}\nCategory: {category}\nDescription: {description}\n"
            f"Additional Info: {extra_features if item_type == 'found' else '[PROTECTED - DO NOT ECHO]'}"
        )
        gem_res = await _call_gemini_json(prompt, image_path=image_path)
        gem_emb = await _call_gemini_embedding(full_public_text)
        if gem_res and gem_emb:
            ai_mode = "gemini"
            extracted = gem_res
            summary = gem_res.get("summary") or f"Gemini analyzed {item_name} ({category})."
            embedding = gem_emb

    if ai_mode != "gemini":
        combined_for_attrs = f"{item_name} {description} {extra_features if item_type == 'found' else ''}"
        norm_toks = normalize_tokens(combined_for_attrs)
        tok_set = set(norm_toks)

        text_colors = [c for c in COLOR_KEYWORDS if c in tok_set]
        img_colors = [c for c in image_features.get("dominant_colors", []) if c != "unknown"]
        colors = list(dict.fromkeys(text_colors + img_colors)) or ["unspecified"]

        brands = [b.title() for b in BRAND_KEYWORDS if b in combined_for_attrs.lower()]
        materials = [m for m in MATERIAL_KEYWORDS if m in tok_set]

        # Extract key object nouns
        object_type = item_name.strip()
        for candidate in ["laptop", "bag", "wallet", "earbuds", "watch", "document", "key", "glasses", "ring", "phone"]:
            if candidate in tok_set:
                object_type = candidate.title()
                break

        visible_feats = []
        if item_type == "found" and extra_features:
            visible_feats = [s.strip() for s in re.split(r"[.;,]", extra_features) if len(s.strip()) > 3][:4]
        else:
            visible_feats = [s.strip() for s in re.split(r"[.;,]", description) if len(s.strip()) > 6][:3]

        extracted = {
            "object_type": object_type,
            "colors": colors,
            "brand": brands[0] if brands else None,
            "material": materials[0] if materials else None,
            "shape_size": "Standard portable item",
            "visible_features": visible_feats,
            "keywords": list(dict.fromkeys(norm_toks))[:12],
        }
        brand_str = f"{extracted['brand']} " if extracted["brand"] else ""
        color_str = ", ".join(colors[:2])
        summary = (
            f"[Local Simulation] Detected {color_str} {brand_str}{object_type} "
            f"in {category} with {len(visible_feats)} visual/textual markers."
        )
        embedding = compute_local_embedding(full_public_text)

    return {
        "extracted_attributes": extracted,
        "image_features": image_features,
        "text_embedding": embedding or compute_local_embedding(full_public_text),
        "summary": summary,
        "ai_mode": ai_mode,
    }


def compute_image_similarity(
    lost_img: dict[str, Any],
    found_img: dict[str, Any],
    lost_attrs: dict[str, Any],
    found_attrs: dict[str, Any],
) -> float:
    has_both_images = lost_img.get("has_image") and found_img.get("has_image")
    lost_colors = set(lost_attrs.get("colors", []) + lost_img.get("dominant_colors", [])) - {"unknown", "unspecified"}
    found_colors = set(found_attrs.get("colors", []) + found_img.get("dominant_colors", [])) - {"unknown", "unspecified"}

    color_overlap = 0.5
    if lost_colors and found_colors:
        color_overlap = len(lost_colors & found_colors) / len(lost_colors | found_colors)

    if has_both_images and lost_img.get("histogram") and found_img.get("histogram"):
        hist_sim = max(0.0, cosine_similarity(lost_img["histogram"], found_img["histogram"]))
        h1, h2 = lost_img.get("ahash", ""), found_img.get("ahash", "")
        hash_sim = 0.5
        if len(h1) == 64 and len(h2) == 64:
            matches = sum(1 for c1, c2 in zip(h1, h2) if c1 == c2)
            hash_sim = matches / 64.0
        # Weighted visual similarity
        score = (0.50 * hist_sim + 0.30 * hash_sim + 0.20 * color_overlap) * 100.0
        return round(min(99.0, max(5.0, score)), 1)

    # Fallback when one or both lack uploaded images: color + visual attribute overlap
    obj1 = (lost_attrs.get("object_type") or "").lower()
    obj2 = (found_attrs.get("object_type") or "").lower()
    obj_bonus = 25.0 if obj1 and obj2 and (obj1 == obj2 or obj1 in obj2 or obj2 in obj1) else 0.0
    score = 25.0 + (color_overlap * 45.0) + obj_bonus
    return round(min(92.0, max(10.0, score)), 1)


def compute_description_similarity(
    lost_text: str,
    found_text: str,
    lost_emb: list[float],
    found_emb: list[float],
    lost_attrs: dict[str, Any],
    found_attrs: dict[str, Any],
) -> float:
    emb_cos = max(0.0, cosine_similarity(lost_emb, found_emb))
    t1 = set(normalize_tokens(lost_text))
    t2 = set(normalize_tokens(found_text))
    jaccard = len(t1 & t2) / max(1, len(t1 | t2))

    # Attribute alignment bonus (brand, material, object_type)
    attr_bonus = 0.0
    if lost_attrs.get("brand") and found_attrs.get("brand"):
        if lost_attrs["brand"].lower() == found_attrs["brand"].lower():
            attr_bonus += 0.14
        else:
            attr_bonus -= 0.12
    if lost_attrs.get("material") and found_attrs.get("material"):
        if lost_attrs["material"] == found_attrs["material"]:
            attr_bonus += 0.08
    if (lost_attrs.get("object_type") or "").lower() == (found_attrs.get("object_type") or "").lower():
        attr_bonus += 0.12

    raw = (0.58 * emb_cos + 0.42 * min(1.0, jaccard * 1.7) + attr_bonus) * 100.0
    return round(min(99.0, max(5.0, raw)), 1)


def compute_location_similarity(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[float, float]:
    dist = haversine_km(lat1, lon1, lat2, lon2)
    # Smooth exponential decay: 0 km -> 100, 0.5 km -> ~92, 1.5 km -> ~78, 5 km -> ~43, 15 km -> ~10
    score = 100.0 * math.exp(-0.165 * dist)
    return round(max(2.0, min(100.0, score)), 1), dist


def compute_timestamp_similarity(lost_at: datetime, found_at: datetime) -> float:
    if lost_at.tzinfo is None:
        lost_at = lost_at.replace(tzinfo=timezone.utc)
    if found_at.tzinfo is None:
        found_at = found_at.replace(tzinfo=timezone.utc)

    diff_hours = (found_at - lost_at).total_seconds() / 3600.0
    if diff_hours < -12.0:
        # Found significantly before it was lost -> unlikely match
        return 12.0
    if -12.0 <= diff_hours < 0:
        # Minor reporting clock discrepancy
        return round(max(65.0, 92.0 + diff_hours * 2.0), 1)
    if diff_hours <= 6:
        return 98.0
    if diff_hours <= 24:
        return round(95.0 - (diff_hours - 6) * 0.6, 1)
    if diff_hours <= 168:  # 7 days
        return round(max(45.0, 84.0 - ((diff_hours - 24) / 144.0) * 35.0), 1)
    return round(max(15.0, 45.0 - ((diff_hours - 168) / 336.0) * 25.0), 1)


def compute_category_similarity(cat1: str, cat2: str) -> float:
    if cat1 == cat2:
        return 100.0
    pair = (cat1, cat2)
    rev = (cat2, cat1)
    if pair in RELATED_CATEGORIES:
        return RELATED_CATEGORIES[pair]
    if rev in RELATED_CATEGORIES:
        return RELATED_CATEGORIES[rev]
    return 10.0


def classify_confidence(score: float) -> str:
    if score >= 85.0:
        return "Strong Match"
    if score >= 65.0:
        return "Possible Match"
    return "Low Confidence"


def compute_weighted_match(
    lost_item: Any,
    found_item: Any,
    lost_analysis: dict[str, Any],
    found_analysis: dict[str, Any],
) -> dict[str, Any]:
    img_sim = compute_image_similarity(
        lost_analysis.get("image_features", {}),
        found_analysis.get("image_features", {}),
        lost_analysis.get("extracted_attributes", {}),
        found_analysis.get("extracted_attributes", {}),
    )
    desc_sim = compute_description_similarity(
        f"{lost_item.item_name} {lost_item.description}",
        f"{found_item.item_name} {found_item.description} {found_item.distinctive_features}",
        lost_analysis.get("text_embedding", []),
        found_analysis.get("text_embedding", []),
        lost_analysis.get("extracted_attributes", {}),
        found_analysis.get("extracted_attributes", {}),
    )
    loc_sim, dist_km = compute_location_similarity(
        lost_item.latitude, lost_item.longitude, found_item.latitude, found_item.longitude
    )
    time_sim = compute_timestamp_similarity(lost_item.lost_at, found_item.found_at)
    cat_sim = compute_category_similarity(lost_item.category, found_item.category)

    overall = round(
        0.30 * img_sim
        + 0.30 * desc_sim
        + 0.20 * loc_sim
        + 0.10 * time_sim
        + 0.10 * cat_sim,
        1,
    )
    classification = classify_confidence(overall)

    mode = "gemini" if (
        lost_analysis.get("ai_mode") == "gemini" and found_analysis.get("ai_mode") == "gemini"
    ) else "simulation"

    reasons = []
    if cat_sim == 100:
        reasons.append(f"exact category match ({lost_item.category})")
    if desc_sim >= 70:
        reasons.append(f"strong semantic text alignment ({desc_sim}%)")
    if img_sim >= 70:
        reasons.append(f"visual color/shape similarity ({img_sim}%)")
    if dist_km <= 2.0:
        reasons.append(f"close proximity ({dist_km} km apart)")
    if time_sim >= 80:
        reasons.append("compatible lost-to-found timeline")
    if not reasons:
        reasons.append("partial multi-signal overlap across metadata")

    prefix = "Gemini AI" if mode == "gemini" else "Local Simulation"
    ai_reasoning = (
        f"[{prefix}] Ranked {classification} ({overall}%): "
        + ", ".join(reasons)
        + ". Note: Similarity score indicates candidate likelihood only — ownership verification is mandatory."
    )

    return {
        "overall_confidence": overall,
        "classification": classification,
        "image_similarity": img_sim,
        "description_similarity": desc_sim,
        "location_similarity": loc_sim,
        "timestamp_similarity": time_sim,
        "category_similarity": cat_sim,
        "distance_km": dist_km,
        "ai_reasoning": ai_reasoning,
        "ai_mode": mode,
    }


async def generate_verification_questions(
    item_name: str,
    category: str,
    lost_description: str,
    protected_characteristics: str,
    found_public_description: str,
    found_distinctive_features: str,
) -> tuple[list[dict[str, str]], str]:
    """
    Agent 3 Question Generator:
    Generates 3-5 ownership questions strictly from the owner's protected
    `identifying_characteristics` and never from details visible in the public found listing.
    Returns (questions_list, ai_mode). Each dict has: question_text, expected_answer_ref, attribute_key.
    """
    public_blob = f"{found_public_description} {found_distinctive_features}".lower()

    if settings.is_gemini_configured:
        prompt = (
            "You are an Ownership Verification Agent. Generate 4 non-leading verification questions "
            "to prove whether a claimant genuinely owns the item.\n"
            "STRICT RULES:\n"
            "1. Base questions ONLY on the owner's PRIVATE identifying characteristics.\n"
            "2. NEVER ask about details already visible in the PUBLIC found-item listing.\n"
            "3. NEVER reveal hints or expected answers in the question text.\n"
            "Return JSON: {\"questions\": [{\"question_text\": str, \"expected_answer_ref\": str, \"attribute_key\": str}]}\n\n"
            f"Item: {item_name} ({category})\n"
            f"Owner Private Attributes: {protected_characteristics}\n"
            f"Public Found Listing (DO NOT USE): {found_public_description} | {found_distinctive_features}"
        )
        res = await _call_gemini_json(prompt)
        if res and isinstance(res.get("questions"), list) and len(res["questions"]) >= 3:
            cleaned = []
            for q in res["questions"][:5]:
                if q.get("question_text") and q.get("expected_answer_ref"):
                    cleaned.append({
                        "question_text": str(q["question_text"]),
                        "expected_answer_ref": str(q["expected_answer_ref"]),
                        "attribute_key": str(q.get("attribute_key", "protected_detail")),
                    })
            if len(cleaned) >= 3:
                return cleaned, "gemini"

    # Deterministic Local Simulation Mode
    clauses = [c.strip() for c in re.split(r"[;\n.]+", protected_characteristics) if len(c.strip()) > 3]
    questions: list[dict[str, str]] = []

    for clause in clauses:
        low = clause.lower()
        # Skip clause if a major specific token is already exposed verbatim in public found description
        clause_tokens = [t for t in normalize_tokens(clause) if len(t) > 3]
        exposed_count = sum(1 for t in clause_tokens if t in public_blob)
        if clause_tokens and exposed_count / len(clause_tokens) > 0.75:
            continue

        if any(k in low for k in ["pocket", "inside", "compartment", "contains", "contents", "wallet", "notebook", "cable", "badge"]):
            q_text = f"What specific personal items or contents were kept inside the {item_name.lower()}?"
            attr_key = "internal_contents"
        elif any(k in low for k in ["sticker", "decal", "patch", "pin", "badge", "charm", "keychain", "tag"]):
            q_text = "Describe any hidden sticker, tag, charm, or inner label (its placement, text, or design) not shown in the public listing."
            attr_key = "hidden_marker"
        elif any(k in low for k in ["serial", "digit", "code", "engraving", "initial", "monogram", "name", "number", "last 4"]):
            q_text = "Provide any engraving, monogram initials, name tag text, or serial/ID digits associated with the item."
            attr_key = "identifier_code"
        elif any(k in low for k in ["wallpaper", "lock", "case", "screen", "scratch", "lining", "zipper", "clasp", "stitch"]):
            q_text = "Describe a specific internal detail, lock/clasp quirk, wallpaper, or hidden wear mark on the item."
            attr_key = "distinctive_detail"
        else:
            q_text = f"Share a private identifying detail about your {item_name.lower()} that only the true owner would know."
            attr_key = "owner_secret"

        # Avoid duplicate attribute questions if possible
        if any(existing["question_text"] == q_text for existing in questions):
            q_text = f"What additional distinguishing feature or accessory belongs with this {item_name.lower()} ({len(questions) + 1})?"
        questions.append({
            "question_text": q_text,
            "expected_answer_ref": clause,
            "attribute_key": attr_key,
        })
        if len(questions) >= 4:
            break

    # Ensure at least 3 questions
    fallback_pool = [
        {
            "question_text": f"Approximately what date/time and specific landmark did you last have the {item_name.lower()}?",
            "expected_answer_ref": lost_description,
            "attribute_key": "context_timeline",
        },
        {
            "question_text": "Describe any accessory, sleeve, or secondary object bundled with or inside the item.",
            "expected_answer_ref": protected_characteristics,
            "attribute_key": "bundled_accessory",
        },
        {
            "question_text": "Is there any custom marking, wear, or label on the underside or interior?",
            "expected_answer_ref": protected_characteristics,
            "attribute_key": "interior_marking",
        },
    ]
    for fb in fallback_pool:
        if len(questions) >= 3:
            break
        if not any(q["attribute_key"] == fb["attribute_key"] for q in questions):
            questions.append(fb)

    return questions[:4], "simulation"


async def evaluate_verification_answers(
    item_name: str,
    qa_pairs: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Agent 3 Evaluator:
    Compares claimant answers against protected ground-truth references.
    Detects suspicious/contradictory claims and decides whether to approve
    for handover coordination or escalate to administrator review.
    """
    if settings.is_gemini_configured:
        prompt = (
            "You are an Ownership Verification Evaluator. Evaluate the claimant's answers against the "
            "protected ground-truth answers. Score each answer 0-100, compute overall_verification_score (0-100), "
            "set ai_verdict to one of ['Approved', 'Manual Review Required', 'Suspicious'], "
            "list suspicious_flags (strings), and write a brief evaluator_reasoning.\n"
            "Be strict against vague guesses or contradictions.\n"
            "Return JSON: {\"overall_verification_score\": float, \"ai_verdict\": str, "
            "\"suspicious_flags\": [str], \"evaluator_reasoning\": str, "
            "\"per_question\": [{\"question_id\": int, \"score\": float, \"assessment\": str}]}\n\n"
            f"Item: {item_name}\nPairs: {json.dumps(qa_pairs)}"
        )
        res = await _call_gemini_json(prompt)
        if res and "overall_verification_score" in res:
            return {
                "overall_verification_score": round(float(res["overall_verification_score"]), 1),
                "ai_verdict": res.get("ai_verdict", "Manual Review Required"),
                "suspicious_flags": res.get("suspicious_flags", []),
                "evaluator_reasoning": res.get("evaluator_reasoning", "Evaluated by Gemini AI."),
                "per_question": res.get("per_question", []),
                "ai_mode": "gemini",
            }

    # Local Simulation Deterministic Evaluator
    per_question = []
    suspicious_flags: list[str] = []
    scores: list[float] = []

    vague_phrases = {"i don't know", "idk", "not sure", "maybe", "forgot", "none", "nothing", "na", "n/a", "yes", "no"}

    for item in qa_pairs:
        qid = item["question_id"]
        ans = (item.get("claimant_answer") or "").strip()
        ref = (item.get("expected_answer_ref") or "").strip()

        ans_low = ans.lower()
        if len(ans) < 3 or ans_low in vague_phrases:
            q_score = 10.0
            assessment = "Vague or non-substantive response."
            suspicious_flags.append(f"Question #{qid}: vague or empty response")
        else:
            ans_tokens = set(normalize_tokens(ans))
            ref_tokens = set(normalize_tokens(ref))
            # Check exact number/code matches
            ans_nums = set(re.findall(r"\d{2,}", ans))
            ref_nums = set(re.findall(r"\d{2,}", ref))

            overlap = len(ans_tokens & ref_tokens)
            # Also check substring containment for compound words
            sub_hits = sum(1 for rt in ref_tokens if any(rt in at or at in rt for at in ans_tokens))
            effective_hits = max(overlap, sub_hits)

            recall = effective_hits / max(1, min(len(ref_tokens), 6))
            emb_sim = max(0.0, cosine_similarity(compute_local_embedding(ans), compute_local_embedding(ref)))

            q_score = (0.65 * min(1.0, recall) + 0.35 * emb_sim) * 100.0

            if ref_nums:
                if ans_nums & ref_nums:
                    q_score = min(98.0, q_score + 25.0)
                elif ans_nums and not (ans_nums & ref_nums):
                    q_score = max(12.0, q_score - 35.0)
                    suspicious_flags.append(f"Question #{qid}: numeric identifier mismatch")

            q_score = round(min(98.0, max(8.0, q_score)), 1)
            if q_score >= 75:
                assessment = "Consistent with protected owner record."
            elif q_score >= 45:
                assessment = "Partially consistent; requires closer review."
            else:
                assessment = "Does not match protected owner attributes."
                suspicious_flags.append(f"Question #{qid}: mismatch with owner's protected record")

        scores.append(q_score)
        per_question.append({"question_id": qid, "score": q_score, "assessment": assessment})

    overall = round(sum(scores) / max(1, len(scores)), 1)
    if overall >= 75.0 and len(suspicious_flags) == 0:
        verdict = "Approved"
        reasoning = (
            f"[Local Simulation] Claimant scored {overall}% across {len(scores)} protected verification checks "
            "with zero contradictions. Approved to proceed to safe handover coordination."
        )
    elif overall < 45.0 or len(suspicious_flags) >= 2:
        verdict = "Suspicious"
        reasoning = (
            f"[Local Simulation] Claimant scored {overall}% with {len(suspicious_flags)} suspicious flag(s). "
            "Blocked from automatic handover and escalated for mandatory administrator investigation."
        )
    else:
        verdict = "Manual Review Required"
        reasoning = (
            f"[Local Simulation] Claimant scored {overall}% (borderline/uncertain). "
            "Escalated to human administrator review before any handover is permitted."
        )

    return {
        "overall_verification_score": overall,
        "ai_verdict": verdict,
        "suspicious_flags": suspicious_flags,
        "evaluator_reasoning": reasoning,
        "per_question": per_question,
        "ai_mode": "simulation",
    }
