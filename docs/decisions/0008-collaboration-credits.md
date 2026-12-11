# 0008 · Split collaborations by Wikipedia's links, not by "and" or "&"

**Date:** 2026-12-11

**Status:** Accepted. Story: US6 AC 4. Builds on 0005.

**Context:** A collaboration such as "Future and Metro Boomin" was one artist, with one description looked up for the combined name. Wikipedia rarely has a page for that name, so listeners saw the fallback instead of learning about either artist.

**Decision:** The import reads the separately linked names in the artist column of Wikipedia's list (`[[Future (rapper)|Future]] and [[Metro Boomin]]`). Two or more different links make a collaboration. Each artist is saved on the release as a credit, gets a profile looked up from the page its link points to, and gets their own "About" block on the project page. The release keeps its combined name and id, so lists and links don't change.

**Why not the alternative:** Splitting the name on "and", "&", "x" or commas breaks single acts such as Simon & Garfunkel, Earth, Wind & Fire and Tyler, the Creator. Deezer's contributors weren't used, because many releases aren't on Deezer before release day. The link also names the exact page, so "Future" gets "Future (rapper)" rather than a disambiguation page.

**What would change my mind:** If many collaborations on the list name an artist without linking them, those stay unsplit; a second source for credits would then be worth adding.
