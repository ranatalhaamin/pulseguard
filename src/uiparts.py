# src/uiparts.py - Reusable Stitch HTML component builders for PulseGuard
import html


def safeText(text):
    return html.escape(str(text))


# Render a Material Symbols Outlined icon span
def buildIcon(iconName, extraClass="", sizePx=20, colorCss=""):
    cls = "icon " + extraClass if extraClass else "icon"
    styleParts = [f"font-size:{sizePx}px"]
    if colorCss:
        styleParts.append(f"color:{colorCss}")
    styleAttr = ";".join(styleParts)
    return f"<span class='{cls}' style='{styleAttr}' aria-hidden='true'>{safeText(iconName)}</span>"


# Sidebar brand header with ECG pulse mark and version pill
def buildBrandHeader():
    return (
        "<div class='sideBrand'>"
        "<div class='sideBrandLeft'>"
        "<div class='brandBox' aria-hidden='true'></div>"
        "<div><p class='brandTitle'>PulseGuard</p><p class='brandSub'>ICU Sepsis Prototype</p></div>"
        "</div>"
        "<span class='versionPill'>v1.0</span>"
        "</div>"
    )


def buildSearchHelper():
    return "<p class='searchHelper'>Only de-identified test set patients can be searched.</p>"


def buildSliderHead(hourValue):
    return (
        "<div class='sliderHeadRow'>"
        "<span class='fieldLabel'>HOUR OF ICU STAY</span>"
        f"<span class='sliderHourText'>Hour {int(hourValue)}</span>"
        "</div>"
    )


def buildSliderRange(maxHour):
    return f"<div class='sliderRangeRow'><span>0h</span><span>{int(maxHour)}h</span></div>"


def buildSidebarInfoBox(modeChoice, hourValue):
    if modeChoice == "Test patient":
        text = (
            f"Only vital signs recorded up to Hour {int(hourValue)} are used for this prediction. "
            "The dashboard never looks ahead."
        )
    elif modeChoice == "Upload CSV":
        text = "Only vital signs recorded up to the selected hour are used for scoring. The dashboard never looks ahead."
    else:
        text = "Custom records are scored sequentially from Hour 1 to the final row. The dashboard never looks ahead."
    return f"<div class='sideInfoBox'>{safeText(text)}</div>"


def buildSidebarFooter(qualityText):
    return (
        "<div class='sideFootBlock'>"
        "<p>PhysioNet/CinC Challenge 2019</p>"
        "<p>20,336 de-identified ICU patients</p>"
        f"<p class='sideFootMetric'>Test: {safeText(qualityText)}</p>"
        "</div>"
    )


def buildStatusPill(pillText):
    return (
        "<div style='display:flex;justify-content:flex-end;'>"
        f"<span class='statusPill' role='status'>{safeText(pillText)}</span>"
        "</div>"
    )


def buildPageHero():
    return (
        "<div class='heroHeader'>"
        "<h1 class='heroTitle'>PulseGuard</h1>"
        "<p class='heroSubtitle'>Explainable early warning prototype for ICU sepsis risk using XGBoost and SHAP feature attributions.</p>"
        "</div>"
    )


def buildResearchBanner():
    return (
        "<div class='amberBanner isMediumWeight' role='alert'>"
        + buildIcon("science", sizePx=20)
        + "<span>Research use only. Not for diagnosis, triage or treatment.</span>"
        "</div>"
    )


def buildIculosBanner():
    return (
        "<div class='amberBanner' role='note'>"
        + buildIcon("schedule", sizePx=20)
        + "<span>This model relies heavily on hours since ICU admission (ICULOS). Treat early-stay alerts with extra caution.</span>"
        "</div>"
    )


def buildInfoNoteBanner(messageText):
    return (
        "<div class='infoNoteBanner'>"
        + buildIcon("info", sizePx=18)
        + f"<span>{safeText(messageText)}</span>"
        "</div>"
    )


def buildPageFooter(qualityText):
    return (
        "<footer class='pageFooter'>"
        "<p class='footerLeft'>The risk score (0 to 1) is a model ranking score, not a percent chance of sepsis.</p>"
        f"<p class='footerRight'>{safeText(qualityText)} (sealed test set)</p>"
        "</footer>"
    )
