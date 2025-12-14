# api/templatetags/custom_filters.py
from django import template

register = template.Library()

@register.filter
def dict_get(d, key):
    return d.get(key)

@register.filter
def attr(obj, attr_name):
    return getattr(obj, attr_name, None)

@register.filter
def get_selected_option(mapping, selected_id):
    obj = mapping.get(str(selected_id))
    if obj:
        return {
            "id": obj.id,
            "text": f"{obj.shortcut} - {obj.name}" if hasattr(obj, "shortcut") else obj.name
        }
    return {"id": "", "text": ""}
