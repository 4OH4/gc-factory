## 2026-12-20: No tests of a document's wording

On PR #434 the owner rejected tests that check the wording of documents, briefs or skills: they pass while the text is still wrong, break on harmless rewording and add bulk. Agents wrote them because nothing said not to, and because some acceptance examples were phrased as "Given the skill text, when ..., then it says ...", which a test author turns into a string check.

The rule is now in all its homes: the "Testing" sections of this repo's and the template's `CLAUDE.md`, the method's §7, the architect brief (a change to documents, briefs or skills gets examples marked "No automated tests", checked by the reviewer) and the test-author brief (an example about wording gets no test, and the report says so). A companion task removes the existing tests of this kind.
