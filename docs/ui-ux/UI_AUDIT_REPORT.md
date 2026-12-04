# Baseline findings

The route inventory is in [the architecture audit](../architecture/UI_MODERNIZATION.md). Chrome baseline captures use synthetic API fixtures at 390, 768 and 1440 pixels.

| Priority | Screen | Finding and impact | Implementation |
| --- | --- | --- | --- |
| High | Authenticated mobile routes | The business selector and header actions exceed the available width at 390px. Content requires horizontal scrolling. | Bound the selector and simplify the header. |
| High | Sidebar | One long list makes destinations difficult to find. | Group by task and add keyboard search. |
| High | Dashboard | API health and raw permissions compete with operational decisions. | Prioritize current metrics and actions. |
| Medium | Employees | Table actions require horizontal travel on phones. | Put the identity link first and adapt secondary columns. |
| Medium | Rota | Chronological rows hide how shifts fall across the week. | Add a weekly employee grid alongside the actionable agenda. |
| Medium | Authentication | Identical floating cards give little workspace context. | Introduce a branded desktop panel and focused mobile form. |
