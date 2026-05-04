from django import template


register = template.Library()


@register.filter
def custom_value(asset, field):
    return (asset.custom_values or {}).get(str(field.pk), "")


@register.filter
def field_value(obj, name):
    value = getattr(obj, name, "")
    return value() if callable(value) else value
