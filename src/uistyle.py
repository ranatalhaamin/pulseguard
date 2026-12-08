# src/uistyle.py - Stitch design tokens, dual theme variables, and layout CSS
import streamlit as st

# Palette tokens matching design/designsystem.md exactly
lightTokens = {
    "pageColor": "#F4F7FA",
    "cardColor": "#FFFFFF",
    "subtleColor": "#F8FAFC",
    "sidebarColor": "#FFFFFF",
    "textColor": "#0F172A",
    "secondaryTextColor": "#475569",
    "mutedColor": "#64748B",
    "borderColor": "#E2E8F0",
    "primaryColor": "#0F766E",
    "primaryDarkColor": "#0B4F4A",
    "primaryTintColor": "#D6F8F2",
    "primaryBorderColor": "rgba(15, 118, 110, 0.20)",
    "onPrimaryColor": "#FFFFFF",
    "infoBoxTextColor": "#0B4F4A",
    "cardShadow": "0 1px 3px rgba(15, 23, 42, 0.04), 0 1px 2px rgba(15, 23, 42, 0.02)",
    "riskLowColor": "#16A34A",
    "riskLowText": "#005320",
    "riskLowTint": "#DCFCE7",
    "riskLowBorder": "rgba(22, 163, 74, 0.30)",
    "riskMediumColor": "#D97706",
    "riskMediumText": "#6E3900",
    "riskMediumTint": "#FFEDE3",
    "riskMediumBorder": "rgba(217, 119, 6, 0.30)",
    "riskHighColor": "#DC2626",
    "riskHighText": "#93000B",
    "riskHighTint": "#FFEDEA",
    "riskHighBorder": "rgba(220, 38, 38, 0.30)",
    "infoTint": "#EFF6FF",
    "infoText": "#1D4ED8",
    "shapRaises": "#DC2626",
    "shapRaisesText": "#93000B",
    "shapLowers": "#2563EB",
    "shapLowersText": "#2563EB",
    "tooltipBg": "#0F172A",
    "tooltipText": "#FFFFFF",
    "tooltipBorder": "#0F172A",
}

darkTokens = {
    "pageColor": "#0A1018",
    "cardColor": "#121B27",
    "subtleColor": "#172231",
    "sidebarColor": "#0E1621",
    "textColor": "#E6EDF5",
    "secondaryTextColor": "#94A3B8",
    "mutedColor": "#94A3B8",
    "borderColor": "#223044",
    "primaryColor": "#2DD4BF",
    "primaryDarkColor": "#14B8A6",
    "primaryTintColor": "#003733",
    "primaryBorderColor": "rgba(45, 212, 191, 0.30)",
    "onPrimaryColor": "#00201D",
    "infoBoxTextColor": "#E6EDF5",
    "cardShadow": "none",
    "riskLowColor": "#16A34A",
    "riskLowText": "#62DF7D",
    "riskLowTint": "#003914",
    "riskLowBorder": "rgba(22, 163, 74, 0.30)",
    "riskMediumColor": "#D97706",
    "riskMediumText": "#FFB77D",
    "riskMediumTint": "#4D2600",
    "riskMediumBorder": "rgba(217, 119, 6, 0.30)",
    "riskHighColor": "#DC2626",
    "riskHighText": "#FFB4AB",
    "riskHighTint": "#690005",
    "riskHighBorder": "rgba(220, 38, 38, 0.30)",
    "infoTint": "#0F2942",
    "infoText": "#93C5FD",
    "shapRaises": "#DC2626",
    "shapRaisesText": "#FFB4AB",
    "shapLowers": "#2563EB",
    "shapLowersText": "#93C5FD",
    "tooltipBg": "#0A1018",
    "tooltipText": "#E6EDF5",
    "tooltipBorder": "#223044",
}


# Detect active Streamlit theme type (light or dark)
def detectTheme():
    try:
        themeType = st.context.theme.type
        if themeType in ("light", "dark"):
            return themeType
    except Exception:
        pass
    optionBase = st.get_option("theme.base")
    if optionBase == "dark":
        return "dark"
    return "light"


def getThemeTokens(themeMode):
    return darkTokens if themeMode == "dark" else lightTokens


def formatCssBlock(selector, tokens):
    lines = [f"  --{key}: {value};" for key, value in tokens.items()]
    return selector + " {\n" + "\n".join(lines) + "\n}"


# Build CSS custom property declarations and live theme sync stylesheet for PulseGuard
def buildStylesheet(themeMode):
    lightVars = formatCssBlock(":root", lightTokens)
    darkMediaVars = "@media (prefers-color-scheme: dark) {\n" + formatCssBlock(":root", darkTokens) + "\n}"
    explicitVars = formatCssBlock(":root", darkTokens if themeMode == "dark" else lightTokens)
    attrLightVars = formatCssBlock(":root[data-pgtheme='light']", lightTokens)
    attrDarkVars = formatCssBlock(":root[data-pgtheme='dark']", darkTokens)

    css = f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block');

{lightVars}
{darkMediaVars}
{explicitVars}
{attrLightVars}
{attrDarkVars}

/* Base typography and app surfaces */
html, body, .stApp, [data-testid="stAppViewContainer"] {{
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  background-color: var(--pageColor) !important;
  color: var(--textColor) !important;
  -webkit-font-smoothing: antialiased;
}}

[data-testid="stMain"] {{
  background-color: var(--pageColor) !important;
}}

/* Hide deploy button and decoration while keeping main menu clickable without blocking mode buttons */
.stAppDeployButton,
[data-testid="stAppDeployButton"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"] {{
  display: none !important;
}}

[data-testid="stHeader"],
[data-testid="stToolbar"] {{
  background: transparent !important;
  height: 36px !important;
  pointer-events: none !important;
}}

[data-testid="stHeader"] [data-testid="stMainMenu"],
[data-testid="stHeader"] [data-testid="stMainMenu"] *,
[data-testid="stHeader"] [data-testid="stExpandSidebarButton"],
[data-testid="stHeader"] [data-testid="stSidebarCollapseButton"],
[data-testid="stHeader"] [data-testid="stToolbarActions"] button {{
  pointer-events: auto !important;
}}

/* Centered 1100px main column with 32px side padding and 24px vertical gaps */
[data-testid="stMainBlockContainer"],
.block-container {{
  max-width: 1164px !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding: 28px 32px 32px 32px !important;
}}

[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"],
.block-container > div > [data-testid="stVerticalBlock"] {{
  gap: 24px !important;
}}

/* Material Symbols icons */
.icon {{
  font-family: 'Material Symbols Outlined';
  font-weight: normal;
  font-style: normal;
  font-size: 20px;
  line-height: 1 !important;
  display: inline-block;
  width: 1em;
  height: 1em;
  overflow: hidden;
  white-space: nowrap;
  direction: ltr;
  vertical-align: middle;
  font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
  flex-shrink: 0;
}}

.monoNum {{
  font-family: 'JetBrains Mono', monospace !important;
  font-variant-numeric: tabular-nums !important;
}}

.fieldLabel {{
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 16px;
  font-weight: 600;
  letter-spacing: 0.7px;
  text-transform: uppercase;
  color: var(--mutedColor);
  margin: 0;
}}

/* Sidebar exact 300px layout, 24px padding, pinned bottom attribution */
[data-testid="stSidebar"] {{
  width: 300px !important;
  min-width: 300px !important;
  max-width: 300px !important;
  background-color: var(--sidebarColor) !important;
  border-right: 1px solid var(--borderColor) !important;
}}

[data-testid="stSidebarContent"] {{
  display: flex !important;
  flex-direction: column !important;
  height: 100vh !important;
  overflow-x: hidden !important;
}}

[data-testid="stSidebarHeader"] {{
  display: none !important;
}}

[data-testid="stSidebarUserContent"] {{
  padding: 24px !important;
  box-sizing: border-box !important;
  min-height: 100vh !important;
  flex: 1 1 auto !important;
  display: flex !important;
  flex-direction: column !important;
}}

[data-testid="stSidebarUserContent"] > div {{
  flex: 1 1 auto !important;
  display: flex !important;
  flex-direction: column !important;
  min-height: calc(100vh - 48px) !important;
}}

[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {{
  min-height: calc(100vh - 48px) !important;
  display: flex !important;
  flex-direction: column !important;
  gap: 18px !important;
}}

[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] > *:has(.sideFootBlock),
[data-testid="stSidebarUserContent"] .st-key-sidebarFooter {{
  margin-top: auto !important;
}}

[data-testid="stSidebarUserContent"] .st-key-sidebarSlider,
[data-testid="stSidebarUserContent"] .st-key-sidebarFooter,
[data-testid="stSidebarUserContent"] .st-key-sidebarSlider[data-testid="stVerticalBlock"],
[data-testid="stSidebarUserContent"] .st-key-sidebarFooter[data-testid="stVerticalBlock"] {{
  min-height: 0px !important;
  height: auto !important;
  flex: 0 0 auto !important;
  gap: 0px !important;
}}

[data-testid="stSidebarUserContent"] .st-key-sidebarFooter {{
  margin-top: auto !important;
}}

/* Sidebar brand block */
.sideBrand {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}}

.sideBrandLeft {{
  display: flex;
  align-items: center;
  gap: 8px;
}}

.brandBox {{
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background-color: var(--primaryColor);
  color: var(--onPrimaryColor);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}}

.brandBox::before {{
  content: "";
  width: 24px;
  height: 24px;
  background-color: var(--onPrimaryColor);
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='2 12 6 12 9 5 13 19 16 10 18 12 22 12'/%3E%3C/svg%3E");
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='2 12 6 12 9 5 13 19 16 10 18 12 22 12'/%3E%3C/svg%3E");
  -webkit-mask-size: contain;
  mask-size: contain;
  -webkit-mask-repeat: no-repeat;
  mask-repeat: no-repeat;
  display: block;
}}

.brandTitle {{
  font-family: 'Inter', sans-serif;
  font-size: 16px;
  line-height: 24px;
  font-weight: 600;
  color: var(--textColor);
  margin: 0;
}}

.brandSub {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--mutedColor);
  margin: 0;
  white-space: nowrap;
}}

.versionPill {{
  padding: 4px 8px;
  border-radius: 9999px;
  background-color: var(--subtleColor);
  border: 1px solid var(--borderColor);
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  line-height: 16px;
  font-weight: 500;
  color: var(--mutedColor);
}}

/* Sidebar widget typography and tighter helper attachment */
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{
  font-family: 'Inter', sans-serif !important;
  font-size: 12px !important;
  line-height: 16px !important;
  font-weight: 600 !important;
  letter-spacing: 0.7px !important;
  text-transform: uppercase !important;
  color: var(--mutedColor) !important;
}}

.st-key-searchPatientId {{
  margin-bottom: -16px !important;
}}

.searchHelper {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  color: var(--mutedColor);
  margin: 0;
}}

.st-key-searchPatientId input {{
  font-family: 'JetBrains Mono', monospace !important;
  font-size: 14px !important;
  line-height: 20px !important;
  font-weight: 500 !important;
  background-color: var(--subtleColor) !important;
  border: 1px solid var(--borderColor) !important;
  border-radius: 8px !important;
  color: var(--textColor) !important;
  padding: 8px 16px !important;
}}

.st-key-searchPatientId input::placeholder {{
  color: var(--mutedColor) !important;
}}

.st-key-searchPatientId [data-baseweb="input"],
.st-key-searchPatientId [data-baseweb="base-input"] {{
  background-color: var(--subtleColor) !important;
  border-color: var(--borderColor) !important;
  border-radius: 8px !important;
}}

.st-key-patientGroup [data-testid="stRadioGroup"] {{
  gap: 8px !important;
}}

.st-key-patientGroup label p {{
  font-family: 'Inter', sans-serif !important;
  font-size: 14px !important;
  line-height: 22px !important;
  font-weight: 400 !important;
  color: var(--textColor) !important;
}}

.st-key-selectedPatient [data-baseweb="select"] > div {{
  background-color: var(--subtleColor) !important;
  border: 1px solid var(--borderColor) !important;
  border-radius: 8px !important;
  font-family: 'JetBrains Mono', monospace !important;
  font-size: 14px !important;
  line-height: 20px !important;
  font-weight: 500 !important;
  color: var(--textColor) !important;
}}

/* Sidebar hour slider row */
.sliderHeadRow {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: -16px;
}}

.sliderHourText {{
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 14px;
  line-height: 20px;
  font-weight: 500;
  color: var(--primaryColor);
}}

[data-testid="stSidebar"] [data-testid="stSlider"] {{
  margin-bottom: -8px !important;
}}

[data-testid="stSidebar"] [data-testid="stSliderThumbValue"],
[data-testid="stSidebar"] [data-testid="stSliderTickBar"] {{
  display: none !important;
}}

.sliderRangeRow {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 12px;
  line-height: 16px;
  font-weight: 500;
  color: var(--mutedColor);
}}

/* Sidebar soft info box */
.sideInfoBox {{
  border-radius: 12px;
  padding: 16px;
  background-color: var(--primaryTintColor);
  border: 1px solid var(--primaryBorderColor);
  color: var(--infoBoxTextColor);
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
}}

/* Sidebar footer attribution */
.sideFootBlock {{
  border-top: 1px solid var(--borderColor);
  padding-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}}

.sideFootBlock p {{
  margin: 0;
  font-family: 'Inter', sans-serif;
  font-size: 13.5px;
  line-height: 22px;
  color: var(--mutedColor);
  white-space: nowrap;
}}

.sideFootBlock .sideFootMetric {{
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 11.5px;
  line-height: 16px;
  font-weight: 500;
  color: var(--mutedColor);
  white-space: nowrap;
}}

/* Top mode row and segmented control */
.modeLabelInline {{
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 16px;
  font-weight: 600;
  letter-spacing: 0.7px;
  text-transform: uppercase;
  color: var(--secondaryTextColor);
  white-space: nowrap;
  margin-right: 4px;
}}

.st-key-modePicker [data-testid="stButtonGroup"] {{
  display: inline-flex !important;
  align-items: center !important;
  gap: 0 !important;
  padding: 4px !important;
  border-radius: 8px !important;
  background-color: var(--cardColor) !important;
  border: 1px solid var(--borderColor) !important;
  width: fit-content !important;
}}

.st-key-modePicker [data-testid="stButtonGroup"] button {{
  border: none !important;
  border-radius: 8px !important;
  padding: 4px 16px !important;
  min-height: 30px !important;
  height: auto !important;
  font-family: 'Inter', sans-serif !important;
  font-size: 14px !important;
  line-height: 22px !important;
  font-weight: 500 !important;
  color: var(--mutedColor) !important;
  background-color: transparent !important;
  transition: color 120ms ease-out, background-color 120ms ease-out !important;
}}

.st-key-modePicker [data-testid="stButtonGroup"] button:hover {{
  color: var(--textColor) !important;
  background-color: transparent !important;
}}

.st-key-modePicker [data-testid="stButtonGroup"] button[aria-checked="true"],
.st-key-modePicker [data-testid="stButtonGroup"] button[data-selected="true"] {{
  background-color: var(--primaryColor) !important;
  color: var(--onPrimaryColor) !important;
}}

.statusPill {{
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 16px;
  border-radius: 9999px;
  background-color: var(--cardColor);
  border: 1px solid var(--borderColor);
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 12px;
  line-height: 16px;
  font-weight: 500;
  color: var(--mutedColor);
  white-space: nowrap;
}}

/* Title and subtitle */
.heroHeader {{
  display: flex;
  flex-direction: column;
  gap: 4px;
}}

.heroTitle {{
  font-family: 'Inter', sans-serif;
  font-size: 32px;
  line-height: 40px;
  font-weight: 600;
  letter-spacing: -0.5px;
  color: var(--textColor);
  margin: 0;
}}

.heroSubtitle {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--secondaryTextColor);
  margin: 0;
}}

/* Custom alert banners */
.amberBanner {{
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 12px;
  background-color: var(--riskMediumTint);
  border: 1px solid var(--riskMediumBorder);
  color: var(--riskMediumText);
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
}}

.amberBanner.isMediumWeight {{
  font-weight: 500;
}}

.amberBanner .icon {{
  color: var(--riskMediumColor);
  font-size: 20px;
}}

.infoNoteBanner {{
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 8px;
  background-color: var(--infoTint);
  color: var(--infoText);
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
}}

.infoNoteBanner .icon {{
  color: var(--infoText);
  font-size: 18px;
}}

/* Page footer */
.pageFooter {{
  border-top: 1px solid var(--borderColor);
  padding-top: 16px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}}

.footerLeft {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--secondaryTextColor);
  margin: 0;
}}

.footerRight {{
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 12px;
  line-height: 16px;
  font-weight: 500;
  color: var(--secondaryTextColor);
  margin: 0;
}}

/* Top accordions group (tight 8px gap) and global expander skin */
.st-key-topAccordions[data-testid="stVerticalBlock"],
.st-key-topAccordions [data-testid="stVerticalBlock"] {{
  gap: 8px !important;
}}

[data-testid="stExpander"] {{
  background-color: var(--cardColor) !important;
  border: 1px solid var(--borderColor) !important;
  border-radius: 12px !important;
  box-shadow: var(--cardShadow) !important;
  overflow: hidden !important;
}}

[data-testid="stExpander"] details {{
  border: none !important;
  background-color: var(--cardColor) !important;
}}

[data-testid="stExpander"] summary {{
  padding: 16px 24px !important;
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  transition: background-color 120ms ease-out !important;
  list-style: none !important;
}}

[data-testid="stExpander"] summary:hover {{
  background-color: var(--subtleColor) !important;
}}

[data-testid="stExpander"] summary > span:first-child {{
  display: flex !important;
  align-items: center !important;
  flex: 1 1 auto !important;
  gap: 0 !important;
}}

[data-testid="stExpander"] summary > span > span:first-child {{
  display: none !important;
}}

[data-testid="stExpander"] summary::after {{
  content: "expand_more";
  font-family: 'Material Symbols Outlined';
  font-size: 20px;
  line-height: 1;
  color: var(--mutedColor);
  transition: transform 120ms ease-out;
  margin-left: auto;
  flex-shrink: 0;
}}

[data-testid="stExpander"] details[open] > summary::after {{
  transform: rotate(180deg);
}}

[data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] p {{
  font-family: 'Inter', sans-serif !important;
  font-size: 14px !important;
  line-height: 22px !important;
  font-weight: 500 !important;
  color: var(--textColor) !important;
  margin: 0 !important;
}}

[data-testid="stExpanderDetails"] {{
  padding: 8px 24px 24px 24px !important;
  border-top: 1px solid var(--borderColor) !important;
}}

[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] p,
[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] li {{
  font-size: 14px !important;
  line-height: 22px !important;
  color: var(--mutedColor) !important;
}}

[data-testid="stExpanderDetails"] [data-testid="stWidgetLabel"] p {{
  font-size: 12px !important;
  font-weight: 600 !important;
  color: var(--mutedColor) !important;
}}

[data-testid="stNumberInput"] input {{
  font-family: 'JetBrains Mono', monospace !important;
  font-variant-numeric: tabular-nums !important;
}}

/* Custom banner alerts (success, error, sidebar alert) */
.successBanner {{
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 16px;
  border-radius: 12px;
  background-color: var(--riskLowTint);
  border: 1px solid var(--riskLowBorder);
  color: var(--riskLowText);
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
}}

.successBanner .icon {{
  color: var(--riskLowColor);
  font-size: 20px;
}}

.errorBanner {{
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 16px;
  border-radius: 12px;
  background-color: var(--riskHighTint);
  border: 1px solid var(--riskHighBorder);
  color: var(--riskHighText);
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
}}

.errorBanner .icon {{
  color: var(--riskHighColor);
  font-size: 20px;
}}

.bannerBody {{
  display: flex;
  flex-direction: column;
  gap: 4px;
}}

.bannerTitle {{
  font-weight: 500;
  margin: 0;
}}

.bannerSub {{
  font-weight: 400;
  margin: 0;
}}

.bannerList {{
  margin: 4px 0 0 0;
  padding-left: 18px;
}}

/* Summary line */
.summaryLine {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 500;
  color: var(--textColor);
  margin: 0;
}}

.summaryLevel {{
  font-weight: 600;
}}

/* Three equal-height result cards in a single row */
.cardsGrid {{
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  align-items: stretch;
}}

.resultCard {{
  height: 100%;
  background-color: var(--cardColor);
  border: 1px solid var(--borderColor);
  border-radius: 12px;
  padding: 24px;
  box-shadow: var(--cardShadow);
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
}}

.bigScore {{
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 44px;
  line-height: 48px;
  font-weight: 700;
  letter-spacing: -1px;
  color: var(--textColor);
  margin: 0;
}}

.cardHelper {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--mutedColor);
  margin: 0;
}}

.levelStack {{
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
}}

.scoreRangeText {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 500;
  color: var(--textColor);
  margin: 0;
}}

.tierLegend {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 12px;
  line-height: 16px;
  font-weight: 500;
  color: var(--mutedColor);
}}

/* Risk and neutral pills */
.riskBadge {{
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 16px;
  border-radius: 9999px;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 16px;
  font-weight: 600;
  letter-spacing: 0.7px;
  text-transform: uppercase;
}}

.riskBadgeLow {{
  background-color: var(--riskLowTint);
  color: var(--riskLowText);
  border: 1px solid var(--riskLowBorder);
}}

.riskBadgeLow .icon {{
  color: var(--riskLowColor);
}}

.riskBadgeMedium {{
  background-color: var(--riskMediumTint);
  color: var(--riskMediumText);
  border: 1px solid var(--riskMediumBorder);
}}

.riskBadgeMedium .icon {{
  color: var(--riskMediumColor);
}}

.riskBadgeHigh {{
  background-color: var(--riskHighTint);
  color: var(--riskHighText);
  border: 1px solid var(--riskHighBorder);
}}

.riskBadgeHigh .icon {{
  color: var(--riskHighColor);
}}

.neutralPill {{
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 16px;
  border-radius: 9999px;
  background-color: var(--subtleColor);
  color: var(--mutedColor);
  border: 1px solid var(--borderColor);
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 500;
}}

/* Reusable Stitch Table Component */
.tableSectionHead {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 600;
  color: var(--textColor);
  margin: 12px 0 2px 0;
}}

.tableSectionNote {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--mutedColor);
  margin: 0 0 8px 0;
}}

.dataTableWrap {{
  width: 100%;
  background-color: var(--cardColor);
  border: 1px solid var(--borderColor);
  border-radius: 12px;
  overflow-x: auto;
  overflow-y: hidden;
}}

.dataTable {{
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}}

.dataTable thead {{
  background-color: var(--subtleColor);
  border-bottom: 1px solid var(--borderColor);
}}

.dataTable th {{
  padding: 8px 16px;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 16px;
  font-weight: 600;
  letter-spacing: 0.7px;
  text-transform: uppercase;
  color: var(--mutedColor);
  white-space: nowrap;
}}

.dataTable th.numCol {{
  text-align: right;
}}

.dataTable tbody tr + tr {{
  border-top: 1px solid var(--borderColor);
}}

.dataTable td {{
  padding: 8px 16px;
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--textColor);
}}

.dataTable td.modelName {{
  font-weight: 500;
}}

.dataTable td.numCol {{
  text-align: right;
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-weight: 500;
  white-space: nowrap;
}}

.tableNote {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  color: var(--mutedColor);
  margin: 12px 0 0 0;
}}

/* Equal-height chart cards grid and card styling */
[data-testid="stHorizontalBlock"]:has(.st-key-riskChartCard) {{
  align-items: stretch !important;
  gap: 16px !important;
}}

[data-testid="stHorizontalBlock"]:has(.st-key-riskChartCard) > [data-testid="stColumn"] {{
  display: flex !important;
  flex-direction: column !important;
}}

[data-testid="stHorizontalBlock"]:has(.st-key-riskChartCard) > [data-testid="stColumn"] > [data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"]:has(.st-key-riskChartCard) > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] {{
  flex: 1 1 auto !important;
  display: flex !important;
  flex-direction: column !important;
  height: 100% !important;
}}

.st-key-riskChartCard[data-testid="stVerticalBlock"],
.st-key-vitalChartCard[data-testid="stVerticalBlock"] {{
  flex: 1 1 auto !important;
  height: 100% !important;
  background-color: var(--cardColor) !important;
  border: 1px solid var(--borderColor) !important;
  border-radius: 12px !important;
  padding: 24px !important;
  box-shadow: var(--cardShadow) !important;
  box-sizing: border-box !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: space-between !important;
  gap: 16px !important;
}}

.st-key-riskChartCard .stPlotlyChart,
.st-key-vitalChartCard .stPlotlyChart {{
  margin: 0 !important;
}}

.chartTitle {{
  font-family: 'Inter', sans-serif;
  font-size: 18px;
  line-height: 26px;
  font-weight: 600;
  letter-spacing: -0.2px;
  color: var(--textColor);
  margin: 0;
}}

/* Compact vital selectbox aligned flush right inside chart header */
.st-key-vitalChartCard > [data-testid="stLayoutWrapper"] {{
  width: 100% !important;
}}

.st-key-vitalChartCard [data-testid="stHorizontalBlock"] {{
  display: flex !important;
  flex-wrap: nowrap !important;
  justify-content: space-between !important;
  align-items: center !important;
  width: 100% !important;
}}

.st-key-vitalChartCard [data-testid="stHorizontalBlock"] > [data-testid="stLayoutWrapper"]:first-child {{
  flex: 1 1 auto !important;
}}

.st-key-vitalChartCard [data-testid="stHorizontalBlock"] > [data-testid="stLayoutWrapper"]:last-child {{
  width: auto !important;
  flex: 0 0 auto !important;
  margin-left: auto !important;
}}

.st-key-vitalChartCard [data-testid="stSelectbox"] {{
  width: 96px !important;
  min-width: 96px !important;
  max-width: 96px !important;
}}

.st-key-vitalChartCard [data-baseweb="select"] > div {{
  background-color: var(--subtleColor) !important;
  border: 1px solid var(--borderColor) !important;
  border-radius: 8px !important;
  min-height: 32px !important;
  padding: 2px 10px !important;
  font-family: 'Inter', sans-serif !important;
  font-size: 14px !important;
  line-height: 22px !important;
  font-weight: 500 !important;
  color: var(--textColor) !important;
}}

.vitalLegend {{
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: -8px;
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  color: var(--mutedColor);
}}

.legendItem {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
}}

.legendSolidLine {{
  width: 16px;
  height: 2px;
  background-color: var(--primaryColor);
  display: inline-block;
}}

.legendDottedLine {{
  width: 16px;
  height: 0;
  border-top: 2px dotted var(--mutedColor);
  display: inline-block;
}}

.chartFootNote {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--mutedColor);
  margin: 0;
}}

/* Full-width SHAP attribution card */
.shapCard {{
  background-color: var(--cardColor);
  border: 1px solid var(--borderColor);
  border-radius: 12px;
  padding: 24px;
  box-shadow: var(--cardShadow);
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 16px;
}}

.shapHeadRow {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}}

.shapLegend {{
  display: flex;
  align-items: center;
  gap: 16px;
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  color: var(--textColor);
}}

.shapLegendItem {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
}}

.shapSwatch {{
  width: 12px;
  height: 12px;
  border-radius: 4px;
  display: inline-block;
}}

.shapSwatchUp {{
  background-color: var(--shapRaises);
}}

.shapSwatchDown {{
  background-color: var(--shapLowers);
}}

.shapBarsList {{
  display: flex;
  flex-direction: column;
  gap: 8px;
}}

.shapRow {{
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr) 72px;
  align-items: center;
  gap: 16px;
}}

.shapLabel {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--textColor);
  text-align: right;
}}

.shapTrack {{
  position: relative;
  height: 24px;
  display: flex;
  align-items: center;
}}

.shapHalfLeft {{
  width: 50%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: flex-end;
}}

.shapZeroLine {{
  width: 1px;
  height: 100%;
  background-color: var(--borderColor);
  flex-shrink: 0;
}}

.shapHalfRight {{
  width: 50%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: flex-start;
}}

.shapBarUp {{
  height: 16px;
  border-radius: 0 4px 4px 0;
  background-color: var(--shapRaises);
}}

.shapBarDown {{
  height: 16px;
  border-radius: 4px 0 0 4px;
  background-color: var(--shapLowers);
}}

.shapValue {{
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 14px;
  line-height: 20px;
  font-weight: 500;
  text-align: right;
}}

.shapValueUp {{
  color: var(--shapRaisesText);
}}

.shapValueDown {{
  color: var(--shapLowersText);
}}

.shapKeyBox {{
  padding-top: 16px;
  border-top: 1px solid var(--borderColor);
  display: flex;
  flex-direction: column;
  gap: 4px;
}}

.shapKeyTitle {{
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 500;
  color: var(--textColor);
  margin: 0;
}}

.shapKeyList {{
  margin: 0;
  padding-left: 24px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  color: var(--mutedColor);
}}

.driverHighlight {{
  font-weight: 600;
  color: var(--textColor);
}}

/* Stage D: Upload CSV and Manual entry cards */
.st-key-uploadCsvCard[data-testid="stVerticalBlock"],
.st-key-manualEntryCard[data-testid="stVerticalBlock"] {{
  background-color: var(--cardColor) !important;
  border: 1px solid var(--borderColor) !important;
  border-radius: 12px !important;
  padding: 24px !important;
  box-shadow: var(--cardShadow) !important;
  box-sizing: border-box !important;
  gap: 16px !important;
}}

.st-key-uploadCsvCard > [data-testid="stLayoutWrapper"],
.st-key-manualEntryCard > [data-testid="stLayoutWrapper"] {{
  width: 100% !important;
}}

.st-key-uploadCsvCard [data-testid="stHorizontalBlock"],
.st-key-manualEntryCard [data-testid="stHorizontalBlock"] {{
  display: flex !important;
  flex-wrap: nowrap !important;
  justify-content: space-between !important;
  align-items: center !important;
  gap: 16px !important;
  width: 100% !important;
}}

.st-key-uploadCsvCard [data-testid="stHorizontalBlock"] > [data-testid="stLayoutWrapper"]:first-child,
.st-key-manualEntryCard [data-testid="stHorizontalBlock"] > [data-testid="stLayoutWrapper"]:first-child {{
  flex: 1 1 0% !important;
  min-width: 0 !important;
}}

.st-key-uploadCsvCard [data-testid="stHorizontalBlock"] > [data-testid="stLayoutWrapper"]:last-child,
.st-key-manualEntryCard [data-testid="stHorizontalBlock"] > [data-testid="stLayoutWrapper"]:last-child {{
  width: auto !important;
  flex: 0 0 auto !important;
  margin-left: auto !important;
}}

.cardHeaderCopy {{
  display: flex;
  flex-direction: column;
  gap: 4px;
}}

.monoColsList {{
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  line-height: 16px;
  font-weight: 500;
  color: var(--textColor);
}}

/* Download template secondary button */
.st-key-downloadTemplate button {{
  background-color: var(--cardColor) !important;
  color: var(--textColor) !important;
  border: 1px solid var(--borderColor) !important;
  border-radius: 8px !important;
  padding: 8px 16px !important;
  min-height: 38px !important;
  height: auto !important;
  box-shadow: none !important;
  transition: background-color 120ms ease-out !important;
}}

.st-key-downloadTemplate button:hover {{
  background-color: var(--subtleColor) !important;
  border-color: var(--borderColor) !important;
  color: var(--textColor) !important;
}}

.st-key-downloadTemplate button p {{
  font-family: 'Inter', sans-serif !important;
  font-size: 14px !important;
  line-height: 22px !important;
  font-weight: 500 !important;
  color: var(--textColor) !important;
}}

/* Upload CSV dashed dropzone */
.st-key-csvUpload [data-testid="stFileUploaderDropzone"] {{
  position: relative !important;
  background-color: var(--subtleColor) !important;
  border: 2px dashed var(--borderColor) !important;
  border-radius: 12px !important;
  padding: 32px !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 8px !important;
  text-align: center !important;
  cursor: pointer !important;
  transition: border-color 120ms ease-out !important;
}}

.st-key-csvUpload [data-testid="stFileUploaderDropzone"]:hover {{
  border-color: var(--primaryColor) !important;
}}

.st-key-csvUpload [data-testid="stFileUploaderDropzone"] > span {{
  display: none !important;
}}

.st-key-csvUpload [data-testid="stFileUploaderDropzone"]::before {{
  content: "upload_file";
  font-family: 'Material Symbols Outlined';
  font-size: 32px;
  line-height: 1;
  color: var(--primaryColor);
  display: block;
}}

.st-key-csvUpload [data-testid="stFileUploaderDropzoneInstructions"] {{
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  margin: 0 !important;
  padding: 0 !important;
}}

.st-key-csvUpload [data-testid="stFileUploaderDropzoneInstructions"] > div {{
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  gap: 4px !important;
}}

.st-key-csvUpload [data-testid="stFileUploaderDropzoneInstructions"] > div > span {{
  display: none !important;
}}

.st-key-csvUpload [data-testid="stFileUploaderDropzoneInstructions"] > div::before {{
  content: "Drag and drop file here, or click to browse";
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 500;
  color: var(--textColor);
}}

.st-key-csvUpload [data-testid="stFileUploaderDropzoneInstructions"] > div::after {{
  content: "Max 2 MB, CSV only";
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  line-height: 22px;
  font-weight: 400;
  color: var(--mutedColor);
}}

/* Manual entry Score primary button and editor frame */
.st-key-scoreButton button {{
  background-color: var(--primaryColor) !important;
  color: var(--onPrimaryColor) !important;
  border: 1px solid var(--primaryColor) !important;
  border-radius: 8px !important;
  padding: 8px 24px !important;
  min-height: 38px !important;
  height: auto !important;
  box-shadow: none !important;
  transition: background-color 120ms ease-out !important;
}}

.st-key-scoreButton button:hover {{
  background-color: var(--primaryDarkColor) !important;
  border-color: var(--primaryDarkColor) !important;
  color: var(--onPrimaryColor) !important;
}}

.st-key-scoreButton button p {{
  font-family: 'Inter', sans-serif !important;
  font-size: 14px !important;
  line-height: 22px !important;
  font-weight: 500 !important;
  color: var(--onPrimaryColor) !important;
}}

.st-key-manualEditor [data-testid="stDataFrame"] {{
  border: 1px solid var(--borderColor) !important;
  border-radius: 12px !important;
  overflow: hidden !important;
  background-color: var(--cardColor) !important;
}}
</style>"""
    return css


# Keep CSS variables, data-pgtheme attribute, and Plotly charts synced with live theme menu toggles
def buildThemeSyncScript():
    palettesJson = (
        '{"light":{'
        '"primary":"#0F766E","muted":"#64748B","text":"#0F172A","border":"#E2E8F0",'
        '"card":"#FFFFFF","tipBg":"#0F172A","tipBorder":"#0F172A","tipText":"#FFFFFF",'
        '"medText":"#D97706","highText":"#DC2626"'
        '},"dark":{'
        '"primary":"#2DD4BF","muted":"#94A3B8","text":"#E6EDF5","border":"#223044",'
        '"card":"#121B27","tipBg":"#0A1018","tipBorder":"#223044","tipText":"#E6EDF5",'
        '"medText":"#FFB77D","highText":"#FFB4AB"'
        "}}"
    )
    return (
        "<script>(function(){"
        f"const P={palettesJson};"
        "function resolveMode(){"
        "const qs=new URLSearchParams(window.location.search).get('embed_options')||'';"
        "if(qs.includes('dark_theme'))return 'dark';"
        "if(qs.includes('light_theme'))return 'light';"
        "let raw='';"
        "try{raw=(window.localStorage.getItem('stActiveTheme-'+window.location.pathname+'-v2')||'').toLowerCase();}catch(e){}"
        "if(raw.includes('dark'))return 'dark';"
        "if(raw.includes('light'))return 'light';"
        "return window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';"
        "}"
        "function swapColor(val,from,to){"
        "if(typeof val!=='string')return val;"
        "let out=val;"
        "const pairs=[[from.primary,to.primary],[from.muted,to.muted],[from.text,to.text],"
        "[from.card,to.card],[from.medText,to.medText],[from.highText,to.highText]];"
        "for(const [a,b] of pairs){if(a&&b&&out.toLowerCase()===a.toLowerCase())return b;if(a&&b)out=out.replaceAll(a,b);}"
        "return out;"
        "}"
        "function syncCharts(mode){"
        "if(!window.Plotly)return;"
        "const to=P[mode],from=P[mode==='dark'?'light':'dark'];"
        "document.querySelectorAll('.js-plotly-plot').forEach(function(gd){"
        "if(!gd||!gd.layout||!gd.data)return;"
        "try{"
        "const update={"
        "'yaxis.gridcolor':to.border,"
        "'xaxis.tickfont.color':to.muted,"
        "'yaxis.tickfont.color':to.muted,"
        "'font.color':to.muted,"
        "'hoverlabel.bgcolor':to.tipBg,"
        "'hoverlabel.bordercolor':to.tipBorder,"
        "'hoverlabel.font.color':to.tipText"
        "};"
        "if(Array.isArray(gd.layout.xaxis&&gd.layout.xaxis.ticktext)){"
        "update['xaxis.ticktext']=gd.layout.xaxis.ticktext.map(function(t){return swapColor(t,from,to);});"
        "}"
        "if(Array.isArray(gd.layout.annotations)){"
        "gd.layout.annotations.forEach(function(ann,idx){"
        "if(ann&&ann.font&&ann.font.color){update['annotations['+idx+'].font.color']=swapColor(ann.font.color,from,to);}"
        "});"
        "}"
        "if(Array.isArray(gd.layout.shapes)){"
        "gd.layout.shapes.forEach(function(sh,idx){"
        "if(sh&&sh.line&&sh.line.color){update['shapes['+idx+'].line.color']=swapColor(sh.line.color,from,to);}"
        "});"
        "}"
        "window.Plotly.relayout(gd,update);"
        "gd.data.forEach(function(tr,idx){"
        "const tu={};let changed=false;"
        "if(tr.line&&tr.line.color){const c=swapColor(tr.line.color,from,to);if(c!==tr.line.color){tu['line.color']=[c];changed=true;}}"
        "if(tr.marker&&tr.marker.color){"
        "if(Array.isArray(tr.marker.color)){tu['marker.color']=[tr.marker.color.map(function(c){return swapColor(c,from,to);})];changed=true;}"
        "else{tu['marker.color']=[swapColor(tr.marker.color,from,to)];changed=true;}"
        "}"
        "if(tr.marker&&tr.marker.line&&tr.marker.line.color){"
        "if(Array.isArray(tr.marker.line.color)){tu['marker.line.color']=[tr.marker.line.color.map(function(c){return swapColor(c,from,to);})];changed=true;}"
        "else{tu['marker.line.color']=[swapColor(tr.marker.line.color,from,to)];changed=true;}"
        "}"
        "if(changed)window.Plotly.restyle(gd,tu,[idx]);"
        "});"
        "}catch(e){}"
        "});"
        "}"
        "let timer=null;"
        "function applyTheme(){"
        "const m=resolveMode();"
        "if(document.documentElement.getAttribute('data-pgtheme')!==m){"
        "document.documentElement.setAttribute('data-pgtheme',m);"
        "document.documentElement.style.colorScheme=m;"
        "}"
        "syncCharts(m);"
        "}"
        "function schedule(){if(timer)clearTimeout(timer);timer=setTimeout(applyTheme,40);}"
        "applyTheme();"
        "if(!window.pgThemeInit){"
        "window.pgThemeInit=true;"
        "window.addEventListener('storage',applyTheme);"
        "if(window.matchMedia){window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change',applyTheme);}"
        "document.addEventListener('click',function(){setTimeout(applyTheme,30);setTimeout(applyTheme,180);},true);"
        "const obs=new MutationObserver(schedule);"
        "obs.observe(document.documentElement,{childList:true,subtree:true,attributes:true,attributeFilter:['class']});"
        "}"
        "})();</script>"
    )


def injectStyles():
    themeMode = detectTheme()
    st.html(buildStylesheet(themeMode))
    st.html(buildThemeSyncScript(), unsafe_allow_javascript=True)
    return themeMode
