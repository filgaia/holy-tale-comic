---
name: lettering-and-binding
description: Use when binding finished comic pages or when fallback lettering is needed after image2 text/layout fails.
---

# Lettering And Binding

Read `storyboard.json`, `director-briefs/`, `finished-pages/`, optional fallback `page-art/`, and `config/user-preferences.json`.

Responsibilities:

- bind finished readable pages under `chapters/chNN/finished-pages/page-001.png`
- put the reviewed Spanish cover `finished-pages/page-000.png` first in all three formats and preserve the order and numbering of the interior
- add speech bubbles, captions, SFX, and chapter titles outside image generation only in fallback repair mode
- read fallback page art from `chapters/chNN/page-art/page-001.png` only when separate layers are needed
- append one white sheet matching the last finished page, with the centered footer `© <year> <author>` from `outputs.copyright`
- export PDF, CBZ, and fixed-layout EPUB under `output/` and verify the cover, interior, and copyright sheet appear in that order
- preserve A4 portrait output at 2480x3508 px or higher unless the user selects another print size

Default flow asks image2 to render the finished readable page from the director brief. If text is wrong, first try a stricter director brief/regeneration; use deterministic lettering only when regeneration is not enough or the user asks for repair.

Build the final PDF, CBZ, and EPUB from finished pages with character-appropriate dialogue, captions, and SFX.

Lettering QA must check reading order, bubble tail direction, font consistency, text size, text overflow, caption density, SFX placement, and whether text covers faces, hands, action silhouettes, or foreshadowing props.
