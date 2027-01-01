"""Shared HTML building blocks for the LIFEQUEST AI interface."""

import html as html_lib


def esc(value):
    return html_lib.escape(str(value), quote=True)


def section(title, subtitle=""):
    sub = f"<p>{esc(subtitle)}</p>" if subtitle else ""
    return (
        f'<div class="lq-section"><h3>{esc(title)}</h3>{sub}</div>'
    )


def ring(percent, value_text, caption, size=190):
    pct = max(0.0, min(1.0, float(percent)))
    radius = 54
    circumference = 2 * 3.141592653589793 * radius
    offset = circumference * (1 - pct)
    return (
        f'<div class="lq-ring" style="width:{int(size)}px;height:{int(size)}px;">'
        '<svg viewBox="0 0 120 120" aria-hidden="true">'
        '<defs><linearGradient id="lqGrad" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#7c3aed"/>'
        '<stop offset="100%" stop-color="#f0abfc"/>'
        '</linearGradient></defs>'
        f'<circle class="lq-ring-track" cx="60" cy="60" r="{radius}"/>'
        f'<circle class="lq-ring-fill" cx="60" cy="60" r="{radius}" '
        f'style="--lq-circ:{circumference:.1f};--lq-offset:{offset:.1f};"/>'
        '</svg>'
        '<div class="lq-ring-center">'
        f'<div class="lq-ring-value">{esc(value_text)}</div>'
        f'<div class="lq-ring-caption">{esc(caption)}</div>'
        '</div></div>'
    )


def stat_card(icon, label, value, sub=""):
    sub_html = f'<div class="lq-stat-sub">{esc(sub)}</div>' if sub else ""
    return (
        '<div class="lq-card lq-stat">'
        f'<div class="lq-stat-icon">{icon}</div>'
        f'<div class="lq-stat-label">{esc(label)}</div>'
        f'<div class="lq-stat-value">{esc(value)}</div>'
        f'{sub_html}'
        '</div>'
    )


def progress_bar(fraction, green=False):
    pct = max(0.0, min(1.0, float(fraction))) * 100
    cls = "lq-bar-fill lq-bar-green" if green else "lq-bar-fill"
    return (
        f'<div class="lq-bar"><div class="{cls}" style="width:{pct:.1f}%"></div></div>'
    )


def bar_row(name, fraction, right_text, green=False):
    return (
        '<div class="lq-bar-row">'
        f'<div class="lq-bar-row-head"><span>{esc(name)}</span>'
        f'<span class="lq-muted">{esc(right_text)}</span></div>'
        f'{progress_bar(fraction, green)}'
        '</div>'
    )


def badge_grid(badges):
    tiles = []
    for badge in badges:
        cls = "lq-earned" if badge["earned"] else "lq-locked"
        lock = "" if badge["earned"] else "🔒 "
        tiles.append(
            f'<div class="lq-badge-tile {cls}">'
            f'<div class="lq-badge-icon">{badge["icon"]}</div>'
            f'<div class="lq-badge-name">{lock}{esc(badge["name"])}</div>'
            f'<div class="lq-badge-desc">{esc(badge["desc"])}</div>'
            '</div>'
        )
    return f'<div class="lq-badge-grid">{"".join(tiles)}</div>'


def empty_state(icon, text):
    return (
        f'<div class="lq-empty"><span class="lq-empty-icon">{icon}</span>'
        f'{esc(text)}</div>'
    )


def weekly_chart(week):
    """Render planned vs completed minutes for the 7 days of this week.

    ``week`` is an ordered mapping: day iso -> {"planned_minutes": int,
    "completed_minutes": int}.
    """

    days = list(week.items())
    peak = max(
        [max(v.get("planned_minutes", 0), v.get("completed_minutes", 0)) for _, v in days]
        + [1]
    )
    from datetime import date as _date

    cols = []
    for day, values in days:
        planned = int(values.get("planned_minutes", 0))
        completed = int(values.get("completed_minutes", 0))
        plan_h = max(4, int(round(planned / peak * 100))) if planned else 0
        done_h = max(4, int(round(completed / peak * 100))) if completed else 0
        label = _date.fromisoformat(day).strftime("%a")
        cols.append(
            '<div class="lq-week-day">'
            '<div class="lq-week-bars">'
            f'<div class="lq-week-bar lq-plan" style="height:{plan_h}%" title="Planned {planned} min"></div>'
            f'<div class="lq-week-bar lq-done" style="height:{done_h}%" title="Completed {completed} min"></div>'
            '</div>'
            f'<div class="lq-week-label">{label}</div>'
            '</div>'
        )
    legend = (
        '<div class="lq-legend">'
        '<span><i style="background:rgba(168,85,247,.38)"></i>Planned minutes</span>'
        '<span><i style="background:linear-gradient(180deg,#e879f9,#7c3aed)"></i>Completed minutes</span>'
        '</div>'
    )
    return f'<div class="lq-week">{"".join(cols)}</div>{legend}'
