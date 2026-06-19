"""成绩显示过滤器：整数不显示小数点，小数保留一位"""
from django import template

register = template.Library()


@register.filter
def score_display(value):
    """成绩显示：整数显示为 85，小数显示为 85.5"""
    if value is None:
        return ''
    try:
        v = float(value)
        if v == int(v):
            return str(int(v))
        return f'{v:.1f}'
    except (TypeError, ValueError):
        return str(value)
