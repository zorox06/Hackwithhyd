---
name: GovernMind
description: A light stewardship console for prioritizing cases and reviewing evidence.
colors:
  purple: "#6146d9"
  purple-hover: "#4c31c0"
  tint: "#f0edff"
  recommendation: "#f2efff"
  ink: "#181d32"
  muted: "#606b80"
  line: "#e1e5ee"
  bg: "#f6f7fb"
  surface: "#ffffff"
  green: "#147863"
  critical: "#bd263b"
  critical-bg: "#ffeaed"
  high: "#ac4d0b"
  high-bg: "#fff0e1"
  medium: "#88630a"
  medium-bg: "#fff6d7"
  low: "#107359"
  low-bg: "#e3f7ee"
typography:
  headline:
    fontFamily: "Inter Variable, sans-serif"
    fontSize: "31px"
    fontWeight: 690
    lineHeight: 1.24
    letterSpacing: "-0.036em"
  metric:
    fontFamily: "Inter Variable, sans-serif"
    fontSize: "30px"
    fontWeight: 675
    lineHeight: 1.12
    letterSpacing: "-0.037em"
  title:
    fontFamily: "Inter Variable, sans-serif"
    fontSize: "21px"
    lineHeight: 1.32
    letterSpacing: "-0.028em"
  body:
    fontFamily: "Inter Variable, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "-0.012em"
  label:
    fontFamily: "Inter Variable, sans-serif"
    fontSize: "13px"
    fontWeight: 600
  code:
    fontFamily: "Consolas, monospace"
    fontSize: "12.5px"
rounded:
  badge: "6px"
  control: "8px"
  icon: "10px"
  inset: "12px"
  panel: "14px"
  dialog: "18px"
spacing:
  icon: "8px"
  actions: "10px"
  comparison: "12px"
  inset: "18px"
  gutter: "24px"
components:
  button-primary:
    backgroundColor: "{colors.purple}"
    textColor: "{colors.surface}"
    rounded: "{rounded.control}"
    padding: "0 16px"
  button-primary-hover:
    backgroundColor: "{colors.purple-hover}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0 16px"
  button-danger:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.critical}"
    rounded: "{rounded.control}"
    padding: "0 16px"
  button-link:
    textColor: "{colors.purple}"
  search:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0 11px"
  navigation-current:
    textColor: "{colors.purple}"
  severity-critical:
    backgroundColor: "{colors.critical-bg}"
    textColor: "{colors.critical}"
    rounded: "{rounded.badge}"
    padding: "4px 9px"
  recommendation:
    backgroundColor: "{colors.recommendation}"
    rounded: "{rounded.inset}"
    padding: "{spacing.inset}"
  panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.panel}"
---

# GovernMind design system

## Overview

**Creative North Star: "The steward’s review queue"**

The queue opens with four interactive counts and a list of cases. Dark titles and aligned columns help a steward scan for urgent work. The violet wave stays behind the summary, leaving the rows clear.

Opening a case brings the policy, recommendation and prior decisions into one dialog. The steward can compare the evidence while the decision controls stay in reach.

**Key Characteristics**

- White panels on a cool gray background
- Violet actions and explicit severity labels
- Expandable evidence and persistent decision controls

## Colors

Violet marks the primary action, active navigation and links to memory. Pale lavender highlights recommendations. Ink identifies cases, muted slate carries metadata and green checks mark conditions.

**The Severity Rule.** Pair each colored dot with its level in words. Use red for Critical, orange for High, amber for Medium and green for Low.

## Typography

Inter Variable uses tabular numerals for counts and percentages. Put the case title above a quieter Consolas asset path. Limit record paragraphs to 74ch so reasons stay readable.

## Layout

Center the header and workspace at 92% width, capped at 1240px. Use the same column grid for labels and rows. Each full-width row is a button at least 76px tall on desktop.

| Maximum width | Adaptation |
| --- | --- |
| 1120px | Hide the organization name and regulation column. |
| 900px | Wrap navigation, stack the toolbar and hide the type column. |
| 680px | Use 94% width, hide the wave and stack comparisons. Keep severity beside the subject, above memory matches or the recorded outcome. |
| 460px | Keep text labels as navigation icons disappear. Give each heading action equal width. |

## Elevation & Depth

Thin dividers separate flat white panels and rows. The filter popover casts a soft shadow. The larger review dialog adds a dim backdrop and rises 12px over 220ms. Disable animation and transitions for reduced motion.

## Shapes

Use compact rounded rectangles for badges and fields. Increase the corner radius for recommendations, panels and dialogs. Keep the avatar and severity dots circular.

## Components

- **Navigation and filters** use a violet underline for the current page or pressed queue tab. Expose these states with `aria-current` and `aria-pressed`.
- **Controls** use a 3px focus outline with 2px offset. Move it inside queue rows and outline search and sort groups on focus. Give icon-only controls accessible names.
- **Review** shows policy and precedent in native disclosures. Compare the gray “Memory off” panel with the lavender “Memory on” panel. Include confidence, rationale, conditions and source.
- **Decisions** place Reject at the left and Edit and Approve at the right. Disable approval on conflict. Show the reason field for edits and rejections.
- **Feedback** announces loading and saved decisions as status updates. Expose errors as alerts and offer a retry when loading fails.

## Do's and Don'ts

- Do keep the severity label visible on narrow screens.
- Do show the source and rationale beside a recommendation.
- Don't use a color or confidence bar as the only signal.
- Don't present a suggested outcome as a recorded decision.
