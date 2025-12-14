# product_matcher.py
import re
import unicodedata
from functools import lru_cache
from collections import defaultdict

try:
    # pip install rapidfuzz
    from rapidfuzz import fuzz
    _rf_available = True
except Exception:
    from difflib import SequenceMatcher
    _rf_available = False

# ====== DOMAIN LEXICON ======
STOPWORDS = {
    "rgb","gaz","ngaz","skrzy","skrzynka","but","butelka","butelkami","karton","opak","pack",
    "btl","bt","pcs","szt","szt.","nr","no","x","x.","co.","co","zero","light","regular"
}
# chuẩn hoá synonym/brand/token (tự thêm dần)
CANON = {
    r"\bcoca[\s\-]?cola\b": "coca_cola",
    r"\bcocacola\b": "coca_cola",
    r"\bkinley\b": "kinley",
    r"\bsprite\b": "sprite",
    r"\bfuzetea\b": "fuzetea",
}

# ====== REGEX ======
RE_NUMxPACK = re.compile(r"(\d+)\s*[x×]\s*(\d+)", re.I)         # 24x250, 6x1
RE_PACKXNUM = re.compile(r"[x×]\s*(\d+)", re.I)                  # x24
RE_NUM = re.compile(r"\d+(?:[\.,]\d+)?")
RE_ML = re.compile(r"(\d+)\s*ml\b", re.I)
RE_L  = re.compile(r"(\d+(?:[\.,]\d+)?)\s*l\b", re.I)
RE_GR = re.compile(r"(\d+)\s*g\b", re.I)
RE_KG = re.compile(r"(\d+(?:[\.,]\d+)?)\s*kg\b", re.I)

def _normalize(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode("ascii")
    s = s.lower().strip()
    s = re.sub(r"[^\w\s]+", " ", s)          # bỏ ký tự đặc biệt
    for pat, rep in CANON.items():
        s = re.sub(pat, rep, s)
    s = re.sub(r"\s+", " ", s)
    return s

def _tokens(s: str):
    s = _normalize(s)
    toks = [t for t in s.split() if t and t not in STOPWORDS]
    return toks

def _extract_numeric_features(s: str):
    """Lấy các đặc trưng số: packsize, thể tích, trọng lượng, …"""
    s0 = _normalize(s)
    pack = None
    # 24x250
    m = RE_NUMxPACK.search(s0)
    if m:
        pack = (int(m.group(1)), int(m.group(2)))
    else:
        # … x24
        m2 = RE_PACKXNUM.search(s0)
        if m2:
            pack = (None, int(m2.group(1)))

    vol_ml = None
    m = RE_ML.search(s0)
    if m:
        vol_ml = int(m.group(1))
    else:
        m = RE_L.search(s0)
        if m:
            vol_ml = int(float(m.group(1)) * 1000)

    weight_g = None
    m = RE_GR.search(s0)
    if m:
        weight_g = int(m.group(1))
    else:
        m = RE_KG.search(s0)
        if m:
            weight_g = int(float(m.group(1)) * 1000)

    # các số rời (giúp Jaccard numeric)
    nums = set(RE_NUM.findall(s0))
    return {"pack": pack, "vol_ml": vol_ml, "weight_g": weight_g, "nums": nums}

def _name_similarity(a: str, b: str) -> float:
    a_n, b_n = _normalize(a), _normalize(b)
    if _rf_available:
        # token_set_ratio bền với thứ tự từ
        score = fuzz.token_set_ratio(a_n, b_n) / 100.0
    else:
        score = SequenceMatcher(None, a_n, b_n).ratio()
    return score

def _jaccard(a_tokens, b_tokens) -> float:
    A, B = set(a_tokens), set(b_tokens)
    if not A or not B: return 0.0
    return len(A & B) / len(A | B)

def _numeric_match_score(af, bf) -> float:
    score = 0.0
    # pack
    pa, pb = af["pack"], bf["pack"]
    if pa and pb:
        # so khớp kích thước pack (tolerant)
        if pa == pb:
            score += 0.5
        else:
            # chỉ so phần “x24” nếu bên kia không có vế đầu
            if pa[1] and pb[1] and pa[1] == pb[1]:
                score += 0.35
    # volume
    if af["vol_ml"] and bf["vol_ml"]:
        if abs(af["vol_ml"] - bf["vol_ml"]) <= 5:   # cho phép lệch nhỏ
            score += 0.35
    # weight
    if af["weight_g"] and bf["weight_g"]:
        if abs(af["weight_g"] - bf["weight_g"]) <= 5:
            score += 0.3
    # fallback: giao cắt số rời
    inter = len(af["nums"] & bf["nums"])
    if inter:
        score += min(0.2, 0.05 * inter)
    return min(score, 1.0)

# ====== CHẤM ĐIỂM CUỐI ======
def score_pair(f_name: str, d_name: str) -> float:
    a_toks = _tokens(f_name); b_toks = _tokens(d_name)
    name_s = _name_similarity(f_name, d_name)       # 0..1
    jac_s  = _jaccard(a_toks, b_toks)               # 0..1
    num_s  = _numeric_match_score(
        _extract_numeric_features(f_name),
        _extract_numeric_features(d_name)
    )                                               # 0..1
    # tổ hợp: ưu tiên fuzzy + numeric; jaccard hỗ trợ
    final = 0.55*name_s + 0.25*num_s + 0.20*jac_s
    return final

# ====== CHỈ MỤC DOTY ======
class DotyIndex:
    def __init__(self, products):
        """
        products: iterable of dicts or models có:
          - 'id'  (product_id Dotykacka)
          - 'name'
        """
        self.items = []
        self.inv = defaultdict(set)  # token -> set(idx)
        for i, p in enumerate(products):
            name = getattr(p, "name", None) or p.get("name") or ""
            pid  = getattr(p, "product_id", None) or p.get("id")
            toks = _tokens(name)
            feats = _extract_numeric_features(name)
            rec = {"id": pid, "name": name, "toks": set(toks), "feats": feats}
            self.items.append(rec)
            # index bằng token chữ + số
            for t in rec["toks"]:
                if len(t) >= 2:
                    self.inv[t].add(i)
            for n in feats["nums"]:
                self.inv[n].add(i)

    @lru_cache(maxsize=8192)
    def suggest(self, faktu_name: str, topk: int = 5):
        toks = _tokens(faktu_name)
        feats = _extract_numeric_features(faktu_name)
        # ứng viên: hợp các bucket theo token và số
        cand_idx = set()
        for t in toks:
            if t in self.inv: cand_idx |= self.inv[t]
        for n in feats["nums"]:
            if n in self.inv: cand_idx |= self.inv[n]
        # nếu quá ít ứng viên, nới lỏng: lấy tất cả (nhưng giới hạn)
        if not cand_idx:
            cand_idx = set(range(min(200, len(self.items))))  # cap 200

        scored = []
        for i in cand_idx:
            it = self.items[i]
            s = score_pair(faktu_name, it["name"])
            scored.append((s, it["id"], it["name"]))
        scored.sort(reverse=True, key=lambda x: x[0])
        return scored[:topk]
