# src/uicharts.py - Stitch styled Plotly charts and legend helpers for PulseGuard
import math
import plotly.graph_objects as go

vitalUnits = {
    "HR": " bpm",
    "O2Sat": "%",
    "Temp": " °C",
    "SBP": " mmHg",
    "MAP": " mmHg",
    "DBP": " mmHg",
    "Resp": " /min",
}


def getChartConfig():
    return {"displayModeBar": False}


# Build formatted hour tick positions and bold end-hour label
def buildXAxisTicks(hours, tokens):
    if len(hours) <= 1:
        onlyHour = int(hours[0]) if len(hours) == 1 else 0
        tickVals = [onlyHour]
        tickText = [f"<b><span style='color:{tokens['textColor']}'>{onlyHour}h</span></b>"]
        return [-0.6, 0.6], tickVals, tickText

    minHour = int(hours[0])
    maxHour = int(hours[-1])
    span = maxHour - minHour
    pad = max(0.25, span * 0.04)

    if len(hours) <= 10:
        tickVals = [int(h) for h in hours]
    else:
        step = max(1, math.ceil(span / 7))
        tickVals = list(range(minHour, maxHour, step))
        if len(tickVals) > 0 and (maxHour - tickVals[-1]) < step * 0.45:
            tickVals.pop()
        tickVals.append(maxHour)

    tickText = []
    for idx, val in enumerate(tickVals):
        if idx == len(tickVals) - 1:
            tickText.append(f"<b><span style='color:{tokens['textColor']}'>{val}h</span></b>")
        else:
            tickText.append(f"<span style='color:{tokens['mutedColor']}'>{val}h</span>")

    return [minHour - pad, maxHour + pad], tickVals, tickText


# Shared hover label and base transparent layout matching Stitch chart cards
def baseChartLayout(tokens, isDark, xRange, tickVals, tickText, height, margin):
    return dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=margin,
        showlegend=False,
        hovermode="closest",
        hoverlabel=dict(
            bgcolor=tokens["tooltipBg"],
            bordercolor=tokens["tooltipBorder"],
            font=dict(
                family="JetBrains Mono, monospace",
                size=12,
                color=tokens["tooltipText"],
            ),
        ),
        font=dict(family="Inter, sans-serif", size=12, color=tokens["mutedColor"]),
        xaxis=dict(
            range=xRange,
            tickvals=tickVals,
            ticktext=tickText,
            showgrid=False,
            showline=False,
            zeroline=False,
            fixedrange=True,
            tickfont=dict(family="JetBrains Mono, monospace", size=11, color=tokens["mutedColor"]),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=tokens["borderColor"],
            gridwidth=1,
            showline=False,
            zeroline=False,
            fixedrange=True,
            tickfont=dict(family="JetBrains Mono, monospace", size=11, color=tokens["mutedColor"]),
        ),
    )


# Risk trajectory chart with horizontal tier cuts and vertical milestone markers
def buildRiskChart(hours, scores, tiers, currentLevel, firstMedHour, firstHighHour, firstLabelHour, labelVisible, isCustom, tokens, isDark):
    xRange, tickVals, tickText = buildXAxisTicks(hours, tokens)
    medText = format(tiers["medium"], ".2f")
    highText = format(tiers["high"], ".2f")

    levelColors = {
        "Low": tokens["riskLowColor"],
        "Medium": tokens["riskMediumColor"],
        "High": tokens["riskHighColor"],
    }
    finalColor = levelColors.get(currentLevel, tokens["primaryColor"])
    count = len(hours)
    pointSizes = [7] * max(0, count - 1) + [10]
    pointColors = [tokens["primaryColor"]] * max(0, count - 1) + [finalColor]
    strokeColors = [tokens["primaryColor"]] * max(0, count - 1) + [tokens["cardColor"]]
    strokeWidths = [0] * max(0, count - 1) + [2]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=list(hours),
            y=[float(s) for s in scores],
            mode="lines+markers",
            line=dict(color=tokens["primaryColor"], width=2.5),
            marker=dict(
                size=pointSizes,
                color=pointColors,
                line=dict(color=strokeColors, width=strokeWidths),
            ),
            hovertemplate="Hour %{x} · Risk %{y:.3f}<extra></extra>",
        )
    )

    # Horizontal dashed Medium and High threshold lines with right-aligned labels
    medLabelColor = tokens["riskMediumText"] if isDark else tokens["riskMediumColor"]
    highLabelColor = tokens["riskHighText"] if isDark else tokens["riskHighColor"]

    fig.add_shape(
        type="line",
        xref="paper",
        yref="y",
        x0=0,
        x1=1,
        y0=tiers["medium"],
        y1=tiers["medium"],
        line=dict(color=tokens["riskMediumColor"], width=1.5, dash="5px,4px"),
    )
    fig.add_annotation(
        xref="paper",
        yref="y",
        x=0.99,
        y=tiers["medium"],
        xanchor="right",
        yanchor="bottom",
        yshift=2,
        text=f"<b>Medium {medText}</b>",
        showarrow=False,
        font=dict(family="Inter, sans-serif", size=11, color=medLabelColor),
    )

    fig.add_shape(
        type="line",
        xref="paper",
        yref="y",
        x0=0,
        x1=1,
        y0=tiers["high"],
        y1=tiers["high"],
        line=dict(color=tokens["riskHighColor"], width=1.5, dash="5px,4px"),
    )
    fig.add_annotation(
        xref="paper",
        yref="y",
        x=0.99,
        y=tiers["high"],
        xanchor="right",
        yanchor="bottom",
        yshift=2,
        text=f"<b>High {highText}</b>",
        showarrow=False,
        font=dict(family="Inter, sans-serif", size=11, color=highLabelColor),
    )

    # Visible vertical milestone lines with collision-safe top label tiers
    events = []
    if firstMedHour is not None:
        events.append((int(firstMedHour), "First Medium", medLabelColor))
    if firstHighHour is not None:
        events.append((int(firstHighHour), "First High", highLabelColor))
    if (not isCustom) and labelVisible and firstLabelHour is not None and firstLabelHour > 0:
        events.append((int(firstLabelHour), "First positive label", tokens["textColor"]))
    events.sort(key=lambda item: item[0])

    minHour = int(hours[0]) if hours else 0
    maxHour = int(hours[-1]) if hours else 0
    span = max(1, maxHour - minHour)
    placedPositions = []

    for evHour, evLabel, evColor in events:
        fig.add_shape(
            type="line",
            xref="x",
            yref="y",
            x0=evHour,
            x1=evHour,
            y0=0,
            y1=1,
            line=dict(color=evColor, width=1.2, dash="3px,3px"),
        )
        tierIdx = 0
        for prevHour, prevTier in placedPositions:
            if abs(evHour - prevHour) <= max(1, span * 0.24) and prevTier == tierIdx:
                tierIdx += 1
        placedPositions.append((evHour, tierIdx))

        nearLeft = count > 1 and (evHour - minHour) <= span * 0.22
        anchor = "left" if nearLeft else "right"
        xShift = 4 if nearLeft else -4
        fig.add_annotation(
            xref="x",
            yref="paper",
            x=evHour,
            y=1.02 + tierIdx * 0.11,
            xanchor=anchor,
            yanchor="bottom",
            xshift=xShift,
            text=f"<b>{evLabel}</b>",
            showarrow=False,
            font=dict(family="Inter, sans-serif", size=11, color=evColor),
        )

    maxTier = max((tierVal for unusedHour, tierVal in placedPositions), default=0)
    topMargin = 32 + maxTier * 20
    layout = baseChartLayout(tokens, isDark, xRange, tickVals, tickText, 232, dict(l=42, r=12, t=topMargin, b=28))
    fig.update_layout(**layout)
    fig.update_yaxes(range=[0, 1.04], tickvals=[0.25, 0.50, 0.75, 1.00], tickformat=".2f")
    return fig


# Custom HTML legend placed cleanly above the vital chart plot area
def buildVitalLegend(vitalName):
    return (
        "<div class='vitalLegend'>"
        "<span class='legendItem'><span class='legendSolidLine'></span>"
        f"<span>{vitalName}</span></span>"
        "<span class='legendItem'><span class='legendDottedLine'></span>"
        "<span>6h avg</span></span>"
        "</div>"
    )


# Vital sign line chart vs 6-hour rolling average
def buildVitalChart(hours, vitalChoice, seriesValues, avgValues, tokens, isDark):
    xRange, tickVals, tickText = buildXAxisTicks(hours, tokens)
    ySeries = [float(v) for v in seriesValues]
    yAvg = [float(v) for v in avgValues]
    unitPart = vitalUnits.get(vitalChoice, "")
    count = len(hours)

    pointSizes = [8] * max(0, count - 1) + [10]
    strokeColors = [tokens["primaryColor"]] * max(0, count - 1) + [tokens["cardColor"]]
    strokeWidths = [0] * max(0, count - 1) + [2]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=list(hours),
            y=yAvg,
            mode="lines",
            line=dict(color=tokens["mutedColor"], width=2, dash="3px,4px"),
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=list(hours),
            y=ySeries,
            mode="lines+markers",
            line=dict(color=tokens["primaryColor"], width=2.5),
            marker=dict(
                size=pointSizes,
                color=tokens["primaryColor"],
                line=dict(color=strokeColors, width=strokeWidths),
            ),
            customdata=yAvg,
            hovertemplate=f"Hour %{{x}} · {vitalChoice} %{{y:.1f}}{unitPart} · 6h avg %{{customdata:.1f}}<extra></extra>",
        )
    )

    layout = baseChartLayout(tokens, isDark, xRange, tickVals, tickText, 206, dict(l=42, r=12, t=10, b=28))
    fig.update_layout(**layout)
    fig.update_yaxes(nticks=4)
    return fig
