# services.py
from api.models import DotykackaProduct, WarehouseLink, DocumentLineSelection
from api.product_matcher import DotyIndex, _normalize, _extract_numeric_features

def resolve_doty_warehouse_from_faktu(faktu_warehouse):
    wl = WarehouseLink.objects.filter(fakturownia=faktu_warehouse, active=True).select_related("dotykacka").first()
    return wl.dotykacka if wl else None

def is_document_locked(doc):
    if getattr(doc, "synced", False):
        return True
    return DocumentLineSelection.objects.filter(warehouse_document=doc, status="synced").exists()

def make_fingerprint(name: str) -> str:
    n = _normalize(name or "")
    f = _extract_numeric_features(name or "")
    bits = [n]
    if f.get("pack"):
        a, b = f["pack"]
        if b: bits.append(f"x{b}")
    if f.get("vol_ml"):    bits.append(f"{int(f['vol_ml'])}ml")
    if f.get("weight_g"):  bits.append(f"{int(f['weight_g'])}g")
    return "|".join(bits)

_DOTY_INDEX = None

def get_doty_index():
    global _DOTY_INDEX
    if _DOTY_INDEX is None:
        # Lấy tất cả sản phẩm Dotykacka active trong cloud hiện tại
        prods = (DotykackaProduct.objects
                 .filter(deleted=False)
                 .values("product_id","name"))
        prods = [{"id": p["product_id"], "name": p["name"] or ""} for p in prods]
        _DOTY_INDEX = DotyIndex(prods)
    return _DOTY_INDEX