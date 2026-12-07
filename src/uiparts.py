# src/uiparts.py - Reusable Stitch HTML component builders for PulseGuard
import html
from config import vitals, windowHours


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


def buildAmberAlertBanner(linesList):
    itemsHtml = "".join(f"<li>{safeText(line)}</li>" for line in linesList)
    body = f"<ul class='bannerList'>{itemsHtml}</ul>" if len(linesList) > 1 else f"<p class='bannerSub'>{safeText(linesList[0])}</p>"
    return (
        "<div class='amberBanner' role='alert' style='align-items:flex-start;padding:16px;'>"
        + buildIcon("warning", sizePx=20)
        + f"<div class='bannerBody'>{body}</div></div>"
    )


def buildSuccessBanner(titleText, subText=""):
    subHtml = f"<p class='bannerSub'>{safeText(subText)}</p>" if subText else ""
    return (
        "<div class='successBanner' role='status'>"
        + buildIcon("check_circle", sizePx=20)
        + f"<div class='bannerBody'><p class='bannerTitle'>{safeText(titleText)}</p>{subHtml}</div></div>"
    )


def buildErrorBanner(titleText, subText="", bullets=None):
    subHtml = f"<p class='bannerSub'>{safeText(subText)}</p>" if subText else ""
    bulletHtml = ""
    if bullets:
        bulletHtml = "<ul class='bannerList'>" + "".join(f"<li>{safeText(b)}</li>" for b in bullets) + "</ul>"
    return (
        "<div class='errorBanner' role='alert'>"
        + buildIcon("error", sizePx=20)
        + f"<div class='bannerBody'><p class='bannerTitle'>{safeText(titleText)}</p>{subHtml}{bulletHtml}</div></div>"
    )


def buildRiskBadge(level, iconSize=18):
    levelIcons = {"Low": "check_circle", "Medium": "warning", "High": "error"}
    badgeClass = "riskBadge riskBadge" + safeText(level)
    return (
        f"<span class='{badgeClass}' role='status'>"
        + buildIcon(levelIcons.get(level, "info"), sizePx=iconSize)
        + f"<span>{safeText(level.upper())}</span></span>"
    )


def buildSummaryLine(peakLevel, peakHour):
    colorVars = {
        "Low": "var(--riskLowText)",
        "Medium": "var(--riskMediumText)",
        "High": "var(--riskHighText)",
    }
    levelColor = colorVars.get(peakLevel, "var(--textColor)")
    return (
        "<p class='summaryLine'>"
        f"Highest risk level reached: <span class='summaryLevel' style='color:{levelColor}'>{safeText(peakLevel)}</span> "
        f"at hour <span class='monoNum'>{int(peakHour)}</span>.</p>"
    )


# Render all three equal-height summary cards in a 3-column grid
def buildResultCards(score, level, hour, tiers, labelText, labelNote, isCustom):
    medText = format(tiers["medium"], ".2f")
    highText = format(tiers["high"], ".2f")
    if level == "High":
        scoreRange = f"Score &ge; {highText}"
    elif level == "Medium":
        scoreRange = f"Score {medText} to {highText}"
    else:
        scoreRange = f"Score &lt; {medText}"

    if isCustom or labelText == "Not available":
        labelPill = "<span class='neutralPill'>Not available</span>"
    elif labelText == "Sepsis":
        labelPill = (
            "<span class='riskBadge riskBadgeHigh' style='font-size:14px;text-transform:none;letter-spacing:0;'>"
            + buildIcon("error", sizePx=18)
            + "<span>Sepsis</span></span>"
        )
    else:
        labelPill = "<span class='neutralPill'>No sepsis</span>"

    cardOne = (
        "<article class='resultCard'>"
        "<p class='fieldLabel'>RISK SCORE (0 TO 1)</p>"
        f"<p class='bigScore'>{format(score, '.3f')}</p>"
        f"<p class='cardHelper'>Model ranking score at Hour {int(hour)} (not a probability)</p>"
        "</article>"
    )
    cardTwo = (
        "<article class='resultCard'>"
        "<p class='fieldLabel'>RISK LEVEL</p>"
        "<div class='levelStack'>"
        + buildRiskBadge(level, iconSize=18)
        + f"<p class='scoreRangeText'>{scoreRange}</p>"
        "</div>"
        f"<div class='tierLegend'><span>Low &lt; {medText}</span><span>·</span>"
        f"<span>Med {medText}–{highText}</span><span>·</span>"
        f"<span>High &ge; {highText}</span></div>"
        "</article>"
    )
    cardThree = (
        "<article class='resultCard'>"
        "<p class='fieldLabel'>DATASET LABEL AT THIS HOUR</p>"
        f"<div>{labelPill}</div>"
        f"<p class='cardHelper'>{safeText(labelNote)}</p>"
        "</article>"
    )
    return f"<section class='cardsGrid' aria-label='Risk assessment summary'>{cardOne}{cardTwo}{cardThree}</section>"


def buildTableHtml(headers, numericCols, rowsHtml):
    thHtml = ""
    for idx, label in enumerate(headers):
        clsAttr = " class='numCol'" if idx in numericCols else ""
        thHtml += f"<th scope='col'{clsAttr}>{safeText(label)}</th>"
    return (
        "<div class='dataTableWrap'><table class='dataTable'>"
        f"<thead><tr>{thHtml}</tr></thead>"
        f"<tbody>{rowsHtml}</tbody></table></div>"
    )


suffixLabels = {
    "mean": "6h mean",
    "min": "lowest in last " + str(windowHours) + " hours",
    "max": "highest in last " + str(windowHours) + " hours",
    "change": "change over " + str(windowHours) + " hours",
}


# Convert raw model feature key into a clinician-readable phrase
def friendlyFeatureName(feature):
    if feature == "ICULOS":
        return "Hours in ICU"
    for vital in vitals:
        if feature == vital:
            return vital + " (now)"
        if feature.startswith(vital) and feature[len(vital):] in suffixLabels:
            return vital + " " + suffixLabels[feature[len(vital):]]
    return feature


def formatDriverNumber(value):
    num = float(value)
    return str(int(round(num))) if abs(num - round(num)) < 0.05 else str(round(num, 1))


def formatBoldDrivers(items):
    return ", ".join(
        "<strong class='driverHighlight'>" + safeText(friendlyFeatureName(r.feature) + " = " + formatDriverNumber(r.value)) + "</strong>"
        for r in items
    )


# Full-width SHAP diverging bars and plain-language summary card
def buildShapCard(reasons):
    maxPush = float(reasons["push"].abs().max()) or 1.0
    rowsHtml = ""
    for r in reasons.itertuples():
        pushVal = float(r.push)
        widthPct = str(round(min(90.0, 90.0 * abs(pushVal) / maxPush), 1)) + "%"
        labelText = safeText(friendlyFeatureName(r.feature) + " = " + formatDriverNumber(r.value))
        if pushVal > 0:
            trackHtml = (
                "<div class='shapHalfLeft'></div>"
                "<div class='shapZeroLine'></div>"
                f"<div class='shapHalfRight'><div class='shapBarUp' style='width:{widthPct}'></div></div>"
            )
            valClass = "shapValueUp"
            sign = "+"
        else:
            trackHtml = (
                f"<div class='shapHalfLeft'><div class='shapBarDown' style='width:{widthPct}'></div></div>"
                "<div class='shapZeroLine'></div>"
                "<div class='shapHalfRight'></div>"
            )
            valClass = "shapValueDown"
            sign = "-"
        rowsHtml += (
            "<div class='shapRow'>"
            f"<span class='shapLabel'>{labelText}</span>"
            f"<div class='shapTrack'>{trackHtml}</div>"
            f"<span class='shapValue {valClass}'>{sign}{format(abs(pushVal), '.2f')}</span>"
            "</div>"
        )

    raisers = [r for r in reasons.itertuples() if r.push > 0][:4]
    lowerers = [r for r in reasons.itertuples() if r.push < 0][:3]

    bulletHtml = ""
    if len(raisers) == 1:
        bulletHtml += "<li>" + formatBoldDrivers(raisers) + " is the main signal pushing the score up.</li>"
    elif len(raisers) > 1:
        bulletHtml += "<li>" + formatBoldDrivers(raisers) + " are the main signals pushing the score up.</li>"
    else:
        bulletHtml += "<li>No top signals push the score up at this hour.</li>"

    if len(lowerers) == 1:
        bulletHtml += "<li>" + formatBoldDrivers(lowerers) + " pushes the score down.</li>"
    elif len(lowerers) > 1:
        bulletHtml += "<li>" + formatBoldDrivers(lowerers) + " push the score down.</li>"
    else:
        bulletHtml += "<li>No top signals push the score down at this hour.</li>"

    bulletHtml += (
        "<li>Hours in ICU is the strongest single signal in this model overall. "
        "It reflects that sepsis tends to appear later in a stay, and is not a bedside measurement.</li>"
    )

    return (
        "<section class='shapCard' aria-label='SHAP feature attributions'>"
        "<div class='shapHeadRow'>"
        "<h2 class='chartTitle'>Why this score?</h2>"
        "<div class='shapLegend'>"
        "<span class='shapLegendItem'><span class='shapSwatch shapSwatchUp' aria-hidden='true'></span><span>Raises risk</span></span>"
        "<span class='shapLegendItem'><span class='shapSwatch shapSwatchDown' aria-hidden='true'></span><span>Lowers risk</span></span>"
        "</div></div>"
        f"<div class='shapBarsList'>{rowsHtml}</div>"
        "<div class='shapKeyBox'>"
        "<h3 class='shapKeyTitle'>Key drivers in plain language</h3>"
        f"<ul class='shapKeyList'>{bulletHtml}</ul>"
        "</div></section>"
    )
